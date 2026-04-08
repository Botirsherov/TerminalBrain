import sys
import os
import platform
import subprocess
import threading
import queue
import time
import re
import argparse

IS_WINDOWS = platform.system() == "Windows"
HAS_PTY = False
if not IS_WINDOWS:
    try:
        import pty
        HAS_PTY = True
    except ImportError:
        HAS_PTY = False

class Color:
    RESET = "\033[0m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"

def color_text(text, color):
    return f"{color}{text}{Color.RESET}"

MODEL = "qwen2.5:3b"

def check_ollama():
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=5)
        if result.returncode != 0: return False, "ollama not running."
        return True, "ok"
    except Exception as e:
        return False, str(e)

def ask_llm_for_fix(error_text):
    prompt = build_llm_prompt(error_text)
    try:
        result = subprocess.run(
            ["ollama", "run", MODEL, prompt],
            capture_output=True, text=True, timeout=30
        )
        return result.stdout.strip()
    except Exception as e:
        return f"[LLM error: {e}]"

def build_llm_prompt(error_text):
    return f"""ERROR: {error_text}
You are a Windows Python expert. 
Provide a 1-sentence fix for the error above. 
Focus on the specific Python code or command typo. 
Do not suggest Linux-specific paths like /dev/null."""

ERROR_PATTERNS = [
    r"Traceback", r"Error:", r"Exception:", r"ModuleNotFoundError",
    r"ImportError", r"NameError", r"SyntaxError", r"TypeError",
    r"FileNotFoundError", r"command not found", r"No such file",
    r"permission denied", r"FAILED", r"FATAL", r"is not recognized",
    r"denied", r"invalid syntax", r"terminated"
]
ERROR_REGEX = re.compile("|".join(ERROR_PATTERNS), re.IGNORECASE)

def is_error_line(line):
    if not line or not line.strip(): return False
    return bool(ERROR_REGEX.search(line))

fix_cache = {}

def get_cached_fix(error_text):
    key = error_text.strip()[:100]
    return fix_cache.get(key)

def cache_fix(error_text, fix):
    key = error_text.strip()[:100]
    fix_cache[key] = fix

def reader_thread(stream, output_queue, stream_name):
    """Read raw bytes to bypass the buggy Windows CP1252 decoder."""
    try:
        for line in iter(stream.readline, b''): 
            if not line:
                break
            decoded_line = line.decode('utf-8', errors='ignore')
            output_queue.put((stream_name, decoded_line))
    except Exception:
        pass 
    finally:
        stream.close()

def run_with_brain(command):
    print(color_text(f"\n┌─ TerminalBrain wrapping: ", Color.YELLOW), end="")
    print(color_text(" ".join(command), Color.BOLD))
    print(color_text("└─" + "─" * 50, Color.CYAN))

    process = subprocess.Popen(
        command, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.PIPE,
        text=False,         
        bufsize=0,           
        shell=True
    )

    output_queue = queue.Queue()
    t1 = threading.Thread(target=reader_thread, args=(process.stdout, output_queue, "stdout"), daemon=True)
    t2 = threading.Thread(target=reader_thread, args=(process.stderr, output_queue, "stderr"), daemon=True)
    t1.start()
    t2.start()


    error_buffer = []
    
    while True:
        try:
            stream_name, line = output_queue.get(timeout=0.1)
        except queue.Empty:
            if process.poll() is not None and output_queue.empty():
                break
            continue

        if stream_name == "stdout":
            print(color_text(line.rstrip(), Color.WHITE))
        elif stream_name == "stderr":
            print(color_text(line.rstrip(), Color.RED))
            if is_error_line(line) and "Traceback" not in line:
                handle_error_block([line])

    process.wait()

def handle_error_block(lines):
    error_text = "".join(lines).strip()
    cached = get_cached_fix(error_text)
    if cached:
        print(color_text(f"🧠 Brain (cached): {cached}", Color.YELLOW))
        return

    print(color_text("🧠 Brain analyzing...", Color.YELLOW), end="\r")
    fix = ask_llm_for_fix(error_text)
    print(" " * 40, end="\r") 
    print(color_text(f"🧠 Brain Suggestion: {fix}", Color.CYAN))
    cache_fix(error_text, fix)

def main():
    ok, msg = check_ollama()
    if not ok:
        print(color_text(f"ERROR: {msg}", Color.RED)); sys.exit(1)
    
    if len(sys.argv) < 2:
        print("Usage: python main.py <command>"); sys.exit(0)
        
    run_with_brain(sys.argv[1:])

if __name__ == "__main__":
    main()


# Test cases to trigger the LLM:
# See if it is working: python main.py echo "Terminal Brain Active"
# Error case: python main.py python -u -c 1/0
# Error case: python main.py python -u -c "print(my_missing_variable)"

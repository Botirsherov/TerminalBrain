# 🧠 TerminalBrain: The AI-Powered CLI Watchdog

TerminalBrain is a wrapper tool that monitors your terminal commands in real-time. If a command crashes or throws an error, TerminalBrain captures the output and uses a local LLM (via Ollama) to suggest an immediate fix.

## 🚀 Features
- **Real-time Monitoring:** Intercepts STDOUT and STDERR using multi-threading.
- **Local AI Analysis:** Uses `qwen2.5:3b` (via Ollama) for ultra-fast, offline error diagnosis.
- **Windows Optimized:** Includes a custom binary-stream decoder to bypass common Windows `UnicodeDecodeError` and `cp1252` crashes.
- **Smart Caching:** Identical errors are cached to save LLM processing time.

## 🛠️ Technical Hurdles Overcome
- **The Windows Encoding War:** Solved the notorious `0x8f` character map crash by switching to raw binary pipes and manual UTF-8 decoding with error ignoring.
- **Thread Safety:** Implemented thread-safe queues to ensure terminal output is printed in the correct order without blocking the main process.

## 📋 Prerequisites
1. [Python 3.11+](https://www.python.org/downloads/)
2. [Ollama](https://ollama.com/)
3. Pull the model:
   ```bash
   ollama pull qwen2.5:3b
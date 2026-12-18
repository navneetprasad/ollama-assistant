# Ollama Assistant

A Windows desktop assistant that uses a local Ollama vision model to answer
questions from the screen, Live Captions, or typed prompts. It also supports
uploading a PDF CV/resume so voice and text answers can use your experience and
skills.

## Features

- Fast screen capture and answering (downscaled JPEG compression + model pre-warming)
- Read the latest interviewer's question from the top Live Captions area
- Continuously watch the screen in live mode
- Ask questions through the desktop input box
- Upload a text-based PDF CV/resume and reuse it in voice and text answers
- Compact, always-on-top Tkinter interface with **No-Focus Mode** (`WS_EX_NOACTIVATE`) so showing, hiding, or moving the window never steals focus from active browser tabs
- Move the overlay using keyboard shortcuts without clicking
- Exclude the interface from Windows screen capture

## Requirements

- Windows
- Python 3.10 or newer
- [Ollama](https://ollama.com/) installed and available on `PATH`
- The `qwen3.5:4b` Ollama model

## Installation

1. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1

Install the Python dependencies:PowerShellpython -m pip install keyboard mss ollama pypdf pillow
Pull the Ollama model:PowerShellollama pull qwen3.5:4b
RunPowerShellpython app.py
The app checks for an Ollama server on 127.0.0.1:11434, startsollama serve if necessary, and pre-warms qwen3.5:4b in the background soresponses are fast from the first query.ControlsShortcutActionCtrl+Shift+SFast scan the current screenCtrl+Shift+LToggle live screen watchingCtrl+Shift+ARead the latest question from Live CaptionsCtrl+Shift+Arrow KeysMove the overlay (Up/Down/Left/Right) without stealing focusCtrl+Shift+HHide or show the assistant without stealing focusCtrl+Shift+QQuit

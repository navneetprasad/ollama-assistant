# Ollama Assistant

A Windows desktop assistant that uses a local Ollama vision model to answer
questions from the screen, Live Captions, or typed prompts. It also supports
uploading a PDF CV/resume so answers can use your experience and skills.

## Features

- Capture and answer a question from the current screen
- Read the latest interviewer's question from the top Live Captions area
- Continuously watch the screen in live mode
- Ask questions through the desktop input box
- Upload a text-based PDF CV/resume and reuse it in answers
- Use a compact, always-on-top Tkinter interface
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
   ```

2. Install the Python dependencies:

   ```powershell
   python -m pip install keyboard mss ollama pypdf
   ```

3. Pull the Ollama model:

   ```powershell
   ollama pull qwen3.5:4b
   ```

## Run

```powershell
python app.py
```

The app checks for an Ollama server on `127.0.0.1:11434` and starts
`ollama serve` if necessary.

## Controls

| Shortcut | Action |
| --- | --- |
| `Ctrl+Shift+A` | Read the latest question from Live Captions |
| `Ctrl+Shift+S` | Scan the current screen |
| `Ctrl+Shift+L` | Toggle live screen watching |
| `Ctrl+Shift+H` | Hide or show the assistant |
| `Ctrl+Shift+Q` | Quit |

You can also type a prompt directly into the input box and press `Enter`.

## CV/Resume

Use **Upload CV (PDF)** to select a PDF. The PDF must contain selectable text;
scanned image-only PDFs are not supported. The extracted text is saved to
`saved_cv.txt` and is loaded automatically on future launches. Use **Clear** to
remove it.

## Notes

- Screen capture uses the primary monitor.
- Live mode checks for screen changes approximately every 2.5 seconds.
- The application is Windows-specific because it uses Windows APIs and
  `subprocess.CREATE_NO_WINDOW`.
- Use the assistant responsibly and in accordance with the policies of any
  interview, assessment, or platform where it is used.

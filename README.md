# Ollama Assistant

A Windows desktop assistant that uses a local Ollama vision/text model to answer questions visible on screen, process Windows Live Captions, and answer text prompts. It includes a Tkinter overlay, global shortcuts, optional PDF CV context, live screen-change detection, and Windows capture-exclusion/focus-management behavior.

> Use this software only where you have permission and in compliance with applicable rules. Do not use it to evade proctoring, academic integrity, employment, licensing, or other assessment controls.

## Features

- Capture the primary monitor and ask the configured Ollama model for a concise answer.
- Automatically monitor the primary monitor and answer when screen content changes.
- Capture the top portion of the screen for interview questions displayed as Live Captions.
- Upload a text-based PDF CV/resume and use it to ground text and interview answers.
- Enter questions directly in the overlay.
- Move or hide the overlay with global shortcuts.
- Persist uploaded CV text locally in `saved_cv.txt`.
- Attempt to start a local Ollama server when the application is launched.

## Requirements

- Windows
- Python 3.10 or newer
- [Ollama for Windows](https://ollama.com/download)
- An Ollama vision-capable model compatible with the configured model name

The application is configured to use:

```text
qwen3.5:4b
```

Python packages used by `app.py`:

- `keyboard`
- `mss`
- `ollama`
- `Pillow` (optional; JPEG compression is used when available)
- `pypdf` (required for PDF CV uploads)

## Installation

1. Install Ollama for Windows and make sure `ollama` is available in `PATH`.

2. Open PowerShell in the project directory and create a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   If script execution is disabled, activate it with:

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\venv\Scripts\Activate.ps1
   ```

3. Install the Python dependencies:

   ```powershell
   python -m pip install keyboard mss ollama pillow pypdf
   ```

4. Pull the configured model:

   ```powershell
   ollama pull qwen3.5:4b
   ```

## Running

With the virtual environment activated:

```powershell
python app.py
```

The app checks `127.0.0.1:11434` for a running Ollama server and runs `ollama serve` if it cannot connect.

## Controls

| Shortcut | Action |
| --- | --- |
| `Ctrl+Shift+S` | Capture the primary monitor and answer the visible question |
| `Ctrl+Shift+L` | Toggle live screen-change monitoring |
| `Ctrl+Shift+A` | Capture the top 180 pixels and answer the latest Live Captions question using CV context |
| `Ctrl+Shift+Left/Right/Up/Down` | Move the overlay 50 pixels |
| `Ctrl+Shift+H` | Hide or show the overlay |
| `Ctrl+Shift+Q` | Quit |

You can also type a question directly into the bottom input box and press Enter. Text prompts use uploaded CV context when available.

## CV/Resume

Use **Upload CV (PDF)** to select a text-based PDF. Extracted text is limited to 12,000 characters and saved in `saved_cv.txt` beside `app.py`. The model prompt uses up to 4,000 characters of CV text.

Scanned/image-only PDFs generally cannot be extracted. Export or scan to text using an OCR/PDF tool first.

Use **Clear** to remove the loaded CV and delete `saved_cv.txt`.

## Configuration

The main settings are constants near the top of `app.py`:

- `MODEL`: Ollama model name.
- `LIVE_CHECK_INTERVAL`: Live-monitor polling interval in seconds.
- `CHANGE_THRESHOLD`: Approximate screen-change sensitivity.
- `MOVE_STEP`: Overlay movement distance.

Screenshot captures are limited to the primary monitor (`mss.monitors[1]`). Live Captions mode captures the top 180 pixels of that monitor.

If Pillow is unavailable, the app falls back to PNG screenshots; JPEG compression is otherwise used to reduce screenshot payload size.

## Privacy and Security

- Ollama may run locally, but ensure the chosen model/server configuration is local and secure.
- Screen captures and CV text are sent to the configured Ollama model request.
- Uploaded CV text is stored unencrypted in `saved_cv.txt`.
- The overlay attempts to exclude itself from capture and avoid activating or stealing focus.
- Global keyboard hooks and Windows APIs require the appropriate Windows permissions; run only in an environment where the application is authorised.

## Troubleshooting

### Ollama is not found

Confirm `ollama --version` works in the same PowerShell session used to run the app.

### Model missing

Pull it explicitly:

```powershell
ollama pull qwen3.5:4b
```

If you change `MODEL`, make sure the replacement supports image input if screen features will be used.

### Global hotkeys do not work

Run the app from an account/session with permission to register global keyboard hooks. Check for conflicts with applications that reserve the same shortcuts.

### PDF text cannot be found

The PDF must contain selectable text or have text OCR'd into it.

### The overlay is not capture-excluded

Capture exclusion can depend on Windows/session/display configuration. The status bar reports `ON` or `FAILED` for the Windows capture-affinity operation.

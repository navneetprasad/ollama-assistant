import ctypes
import os
import queue
import socket
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog
from tkinter.scrolledtext import ScrolledText
import keyboard
import mss
import mss.tools
import ollama

MODEL = "qwen3.5:4b"
WDA_EXCLUDEFROMCAPTURE = 0x00000011
LIVE_CHECK_INTERVAL = 2.5
CHANGE_THRESHOLD = 6.0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_CV_PATH = os.path.join(BASE_DIR, "saved_cv.txt")


def ensure_ollama_running():
    """Starts Ollama silently in the background if it is not already running."""
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=1):
            return
    except OSError:
        pass

    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    for _ in range(16):
        try:
            with socket.create_connection(("127.0.0.1", 11434), timeout=0.5):
                return
        except OSError:
            time.sleep(0.5)


def extract_pdf_text(pdf_path: str) -> str:
    """Extracts text from a digitally generated PDF using pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()[:12000]


class StealthOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.ui_queue = queue.Queue()
        self.is_busy = False
        self.visible = True
        self.live_mode = False
        self.stealth_status = "Initializing..."
        self.resume_text = ""
        self.cv_name = "None"
        self._last_sample = None
        self._drag_x = 0
        self._drag_y = 0

        self._load_saved_cv()
        self._init_ui()
        self._init_hotkeys()

        self.root.after(100, self.apply_stealth)
        self.root.after(30, self._poll_queue)
        threading.Thread(target=self._live_watch_loop, daemon=True).start()

    def _load_saved_cv(self):
        if os.path.exists(SAVED_CV_PATH):
            try:
                with open(SAVED_CV_PATH, "r", encoding="utf-8") as f:
                    content = f.read().strip()
            except (OSError, UnicodeDecodeError):
                return
            if content:
                first_line, _, rest = content.partition("\n")
                if first_line.startswith("FILENAME:"):
                    self.cv_name = first_line.replace("FILENAME:", "", 1).strip()
                    self.resume_text = rest.strip()
                else:
                    self.cv_name = "Saved CV"
                    self.resume_text = content

    def _init_ui(self):
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry("500x430+100+100")
        self.root.configure(bg="#16161a", highlightbackground="#333344", highlightthickness=1)

        # 1. Top drag bar / status
        self.status_label = tk.Label(
            self.root,
            text="",
            bg="#16161a",
            fg="#9aa0b4",
            font=("Segoe UI", 9),
            anchor="w",
            padx=8,
            pady=6,
        )
        self.status_label.pack(side="top", fill="x")
        self.status_label.bind("<Button-1>", self._start_drag)
        self.status_label.bind("<B1-Motion>", self._on_drag)

        # 2. CV Upload toolbar
        cv_bar = tk.Frame(self.root, bg="#16161a")
        cv_bar.pack(side="top", fill="x", padx=6, pady=(0, 6))

        self.upload_btn = tk.Button(
            cv_bar,
            text="Upload CV (PDF)",
            command=self.upload_cv,
            bg="#2b2b3b",
            fg="#f0f0f5",
            activebackground="#3a3a50",
            activeforeground="#ffffff",
            font=("Segoe UI", 9),
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
        )
        self.upload_btn.pack(side="left")

        self.clear_cv_btn = tk.Button(
            cv_bar,
            text="Clear",
            command=self.clear_cv,
            bg="#252530",
            fg="#9aa0b4",
            activebackground="#3a2a2e",
            activeforeground="#ffffff",
            font=("Segoe UI", 9),
            relief="flat",
            padx=6,
            pady=3,
            cursor="hand2",
        )
        self.clear_cv_btn.pack(side="left", padx=(6, 0))

        self.cv_label = tk.Label(
            cv_bar,
            text="",
            bg="#16161a",
            fg="#9aa0b4",
            font=("Segoe UI", 9),
            anchor="w",
            padx=8,
        )
        self.cv_label.pack(side="left", fill="x", expand=True)

        # 3. Input box pinned to bottom
        self.input_box = tk.Entry(
            self.root,
            bg="#252530",
            fg="#f0f0f5",
            insertbackground="#f0f0f5",
            font=("Segoe UI", 10),
            relief="flat",
        )
        self.input_box.pack(side="bottom", fill="x", padx=6, pady=(0, 6), ipady=6)
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Button-1>", lambda _e: self.input_box.focus_force())

        # 3.5 Permanent Shortcut Cheat-Sheet (never clears during tasks)
        shortcut_bar = tk.Label(
            self.root,
            text=(
                "Ctrl+Shift+A: Voice  |  Ctrl+Shift+S: Scan  |  Ctrl+Shift+L: Live\n"
                "Ctrl+Shift+H: Hide/Show  |  Ctrl+Shift+Q: Quit"
            ),
            bg="#121217",
            fg="#7c8299",
            font=("Segoe UI", 8),
            justify="center",
            pady=4,
            highlightbackground="#2a2a38",
            highlightthickness=1,
        )
        shortcut_bar.pack(side="bottom", fill="x", padx=6, pady=(0, 6))

        # 4. Output area in the middle
        self.output = ScrolledText(
            self.root,
            height=10,
            bg="#1e1e26",
            fg="#f0f0f5",
            insertbackground="#f0f0f5",
            font=("Segoe UI", 10),
            relief="flat",
            wrap="word",
            padx=8,
            pady=8,
        )
        self.output.pack(side="top", fill="both", expand=True, padx=6, pady=(0, 6))
        self.output.insert(
            "end",
            "Hotkeys:\n"
            "• Ctrl+Shift+A : Answer interviewer from Live Captions (Win+Ctrl+L)\n"
            "• Ctrl+Shift+L : Toggle LIVE Auto-Answer Mode\n"
            "• Ctrl+Shift+S : Scan full screen once\n"
            "• Ctrl+Shift+H : Hide / Show overlay\n"
            "• Ctrl+Shift+Q : Quit assistant\n",
        )
        self.output.configure(state="disabled")
        self._update_status_bar()

    def _init_hotkeys(self):
        keyboard.add_hotkey("ctrl+shift+a", lambda: self.ui_queue.put(("voice_caption", None)))
        keyboard.add_hotkey("ctrl+shift+s", lambda: self.ui_queue.put(("screen", None)))
        keyboard.add_hotkey("ctrl+shift+l", lambda: self.ui_queue.put(("live", None)))
        keyboard.add_hotkey("ctrl+shift+h", lambda: self.ui_queue.put(("toggle", None)))
        keyboard.add_hotkey("ctrl+shift+q", lambda: self.ui_queue.put(("quit", None)))

    def _update_status_bar(self):
        live_tag = "LIVE: ON" if self.live_mode else "LIVE: OFF"
        color = "#4ade80" if self.live_mode else "#9aa0b4"
        self.status_label.config(
            text=f"Stealth: {self.stealth_status} | {live_tag} | Voice (Ctrl+Shift+A) | Scan (Ctrl+Shift+S)",
            fg=color,
        )
        if self.resume_text:
            self.cv_label.config(text=f"CV: {self.cv_name}", fg="#4ade80")
        else:
            self.cv_label.config(text="CV: Not loaded", fg="#9aa0b4")

    def upload_cv(self):
        self.root.attributes("-topmost", False)
        pdf_path = filedialog.askopenfilename(
            title="Select your CV or Resume (PDF)",
            filetypes=[("PDF Files", "*.pdf")],
        )
        self.root.attributes("-topmost", True)
        self.apply_stealth()

        if not pdf_path:
            return

        try:
            extracted = extract_pdf_text(pdf_path)
            if not extracted:
                self._set_text(
                    "Could not find selectable text in this PDF.\n"
                    "Export a text-based PDF from Word, Google Docs, or LaTeX."
                )
                return

            self.resume_text = extracted
            self.cv_name = os.path.basename(pdf_path)

            with open(SAVED_CV_PATH, "w", encoding="utf-8") as f:
                f.write(f"FILENAME:{self.cv_name}\n{self.resume_text}")

            self._update_status_bar()
            self._set_text(
                f"Loaded '{self.cv_name}' ({len(self.resume_text)} characters).\n"
                "Answers will now use your CV automatically."
            )
        except ModuleNotFoundError:
            self._set_text("pypdf is not installed. Run: python -m pip install pypdf")
        except Exception as e:
            self._set_text(f"Error reading PDF: {e}")

    def clear_cv(self):
        self.resume_text = ""
        self.cv_name = "None"
        if os.path.exists(SAVED_CV_PATH):
            os.remove(SAVED_CV_PATH)
        self._update_status_bar()
        self._set_text("CV cleared.")

    def apply_stealth(self):
        self.root.update_idletasks()
        hwnd = self.root.winfo_id()
        parent = ctypes.windll.user32.GetParent(hwnd)
        target_hwnd = parent if parent else hwnd
        ok = ctypes.windll.user32.SetWindowDisplayAffinity(target_hwnd, WDA_EXCLUDEFROMCAPTURE)
        self.stealth_status = "ON" if ok else "FAILED"
        self._update_status_bar()

    def _poll_queue(self):
        try:
            while True:
                event, data = self.ui_queue.get_nowait()
                if event == "token":
                    self._append_text(data)
                elif event == "clear":
                    self._set_text(data)
                elif event == "done":
                    self.is_busy = False
                elif event == "voice_caption":
                    self.answer_from_captions()
                elif event == "screen":
                    self.analyze_screen()
                elif event == "live":
                    self.toggle_live_mode()
                elif event == "toggle":
                    self.toggle_visibility()
                elif event == "quit":
                    keyboard.unhook_all()
                    self.root.quit()
                    return
        except queue.Empty:
            pass
        self.root.after(30, self._poll_queue)

    def toggle_live_mode(self):
        self.live_mode = not self.live_mode
        self._last_sample = None
        self._update_status_bar()
        if self.live_mode:
            if not self.visible:
                self.toggle_visibility()
            self._set_text("LIVE Mode ON — watching screen for questions...\n")
        else:
            self._append_text("\n[LIVE Mode paused]\n")

    def toggle_visibility(self):
        if self.visible:
            self.root.withdraw()
            self.visible = False
        else:
            self.root.deiconify()
            self.visible = True
            self.root.after(50, self.apply_stealth)

    def _live_watch_loop(self):
        try:
            with mss.MSS() as sct:
                while True:
                    time.sleep(LIVE_CHECK_INTERVAL)
                    if not self.live_mode or self.is_busy:
                        continue

                    monitor = sct.monitors[1]
                    sct_img = sct.grab(monitor)
                    sample = sct_img.rgb[::5003]

                    if self._last_sample is not None:
                        diff = sum(abs(a - b) for a, b in zip(self._last_sample, sample)) / len(sample)
                        if diff < CHANGE_THRESHOLD:
                            continue

                    self._last_sample = sample
                    png_bytes = mss.tools.to_png(sct_img.rgb, sct_img.size)
                    self.ui_queue.put(("clear", "New screen detected — answering...\n\n"))
                    prompt = (
                        "Look at the screen. If there is a question, interview prompt, quiz, "
                        "or coding problem visible, give ONLY the direct, correct answer concisely. "
                        "If there is no question on screen, reply with just: 'Waiting for a question...'"
                    )
                    self._start_worker(prompt, png_bytes)
        except Exception as e:
            self.live_mode = False
            self.ui_queue.put(("clear", f"Live screen watch stopped: {e}"))

    def analyze_screen(self):
        if self.is_busy:
            return
        if not self.visible:
            self.toggle_visibility()

        self._set_text("Scanning screen...\n\n")
        try:
            with mss.MSS() as sct:
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                png_bytes = mss.tools.to_png(sct_img.rgb, sct_img.size)
        except Exception as e:
            self._set_text(f"Error capturing screen: {e}")
            return

        prompt = (
            "Read the question, code, or problem shown on this screen and provide "
            "the direct, correct answer concisely."
        )
        self._start_worker(prompt, png_bytes)

    def answer_from_captions(self):
        if self.is_busy:
            return
        if not self.visible:
            self.toggle_visibility()

        self._set_text("Reading interviewer's question from Live Captions...\n\n")
        try:
            with mss.MSS() as sct:
                mon = sct.monitors[1]
                caption_region = {
                    "top": mon["top"],
                    "left": mon["left"],
                    "width": mon["width"],
                    "height": min(180, mon["height"]),
                }
                sct_img = sct.grab(caption_region)
                png_bytes = mss.tools.to_png(sct_img.rgb, sct_img.size)
        except Exception as e:
            self._set_text(f"Error capturing Live Captions: {e}")
            return

        prompt = (
            "Read the interviewer's latest spoken question from the Live Captions bar at the top. "
            "Write a natural, confident, ready-to-speak first-person answer I can say out loud right now. "
            "Keep it concise (3-5 sentences) and grounded in my CV."
        )
        self._start_worker(prompt, png_bytes)

    def _on_enter(self, _event):
        text = self.input_box.get().strip()
        if not text or self.is_busy:
            return
        self.input_box.delete(0, "end")
        self._set_text("")
        self._start_worker(text)

    def _start_worker(self, prompt: str, image_bytes: bytes | None = None):
        if self.is_busy:
            return
        self.is_busy = True
        threading.Thread(
            target=self._run_ollama, args=(prompt, image_bytes), daemon=True
        ).start()

    def _run_ollama(self, prompt: str, image_bytes: bytes | None):
        try:
            system_prompt = (
                "You are a concise, real-time interview and quiz assistant. "
                "Give direct, accurate answers with no filler. "
                "Always answer in the first person ('I') when the question is about the candidate."
            )
            full_prompt = prompt
            if self.resume_text:
                full_prompt = (
                    f"--- MY CV / RESUME ---\n{self.resume_text[:6000]}\n--- END CV ---\n\n"
                    f"TASK: {prompt}\n"
                    "IMPORTANT: Use the details, projects, skills, and experience from MY CV above "
                    "to answer the question shown on the screen in the first person ('I')."
                )

            message = {"role": "user", "content": full_prompt}
            if image_bytes:
                message["images"] = [image_bytes]

            stream = ollama.chat(
                model=MODEL,
                think=False,
                messages=[
                    {"role": "system", "content": system_prompt},
                    message,
                ],
                options={"num_ctx": 8192},
                stream=True,
                keep_alive="30m",
            )
            for chunk in stream:
                token = chunk.message.content
                if token:
                    self.ui_queue.put(("token", token))
        except Exception as e:
            self.ui_queue.put(("token", f"\n[Error: {e}]"))
        finally:
            self.ui_queue.put(("done", None))

    def _set_text(self, text: str):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        if text:
            self.output.insert("end", text)
        self.output.configure(state="disabled")

    def _append_text(self, text: str):
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + (event.x - self._drag_x)
        y = self.root.winfo_y() + (event.y - self._drag_y)
        self.root.geometry(f"+{x}+{y}")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    ensure_ollama_running()
    StealthOverlay().run()
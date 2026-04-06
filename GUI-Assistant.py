## “””
Local AI Assistant - GUI Version with Model Switcher

Prerequisites:
pip install requests

Usage:
python assistant_gui.py

Features:

- Streams responses token by token
- Persistent chat history across sessions
- Live model switcher — fetches whatever you have pulled in Ollama
- Ollama connection status indicator
  “””

import tkinter as tk
from tkinter import scrolledtext, ttk
import threading
import requests
import json
import os

# ── Config ────────────────────────────────────────────────────────────────────

OLLAMA_URL    = “http://localhost:11434”
HISTORY_FILE  = “chat_history.json”
MAX_HISTORY   = 20
DEFAULT_MODEL = “qwen2.5:3b”   # fallback if Ollama isn’t reachable at launch

SYSTEM_PROMPT = “”“You are a helpful local AI assistant running on the user’s machine.
You help with tasks, answer questions, and can run local commands when asked.
Be concise and practical.”””

# ── Theme ─────────────────────────────────────────────────────────────────────

THEME = {
“bg”:          “#0d0f14”,
“surface”:     “#161b22”,
“border”:      “#21262d”,
“text”:        “#e6edf3”,
“text_dim”:    “#6e7681”,
“accent”:      “#58a6ff”,
“accent_dim”:  “#1f3d5c”,
“user_bubble”: “#1c2128”,
“green”:       “#3fb950”,
“yellow”:      “#d29922”,
“red”:         “#f85149”,
“font_mono”:   (“Consolas”, 11),
“font_ui”:     (“Segoe UI”, 10),
“font_small”:  (“Segoe UI”, 9),
“font_title”:  (“Segoe UI”, 12, “bold”),
}

# ── History helpers ───────────────────────────────────────────────────────────

def load_history():
if os.path.exists(HISTORY_FILE):
with open(HISTORY_FILE) as f:
return json.load(f)
return []

def save_history(history):
with open(HISTORY_FILE, “w”) as f:
json.dump(history[-MAX_HISTORY:], f, indent=2)

# ── Main App ──────────────────────────────────────────────────────────────────

class AssistantApp:
def **init**(self, root):
self.root = root
self.root.title(“Local AI Assistant”)
self.root.geometry(“760x640”)
self.root.configure(bg=THEME[“bg”])
self.root.resizable(True, True)

```
    self.history       = load_history()
    self.thinking      = False
    self.current_model = tk.StringVar(value=DEFAULT_MODEL)
    self.available_models = []

    self._build_ui()
    self._fetch_models()   # async — populates dropdown + checks connection

    if self.history:
        self._append_system(f"↩ Restored {len(self.history)} messages from previous session")

# ── UI Build ──────────────────────────────────────────────────────────────
def _build_ui(self):
    # Title bar
    title_bar = tk.Frame(self.root, bg=THEME["surface"], pady=8)
    title_bar.pack(fill="x")

    tk.Label(
        title_bar, text="◈ LOCAL AI ASSISTANT",
        font=THEME["font_title"], fg=THEME["accent"], bg=THEME["surface"]
    ).pack(side="left", padx=16)

    self.status_dot = tk.Label(
        title_bar, text="●", font=("Segoe UI", 14),
        fg=THEME["text_dim"], bg=THEME["surface"]
    )
    self.status_dot.pack(side="right", padx=(0, 12))

    self.status_label = tk.Label(
        title_bar, text="Connecting...",
        font=THEME["font_ui"], fg=THEME["text_dim"], bg=THEME["surface"]
    )
    self.status_label.pack(side="right", padx=0)

    # Model bar
    tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x")

    model_bar = tk.Frame(self.root, bg=THEME["surface"], pady=6)
    model_bar.pack(fill="x")

    tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x")

    tk.Label(
        model_bar, text="Model:",
        font=THEME["font_small"], fg=THEME["text_dim"], bg=THEME["surface"]
    ).pack(side="left", padx=(14, 4))

    self.model_menu = tk.OptionMenu(
        model_bar,
        self.current_model,
        DEFAULT_MODEL,
        command=self._on_model_change,
    )
    self._style_optionmenu(self.model_menu)
    self.model_menu.pack(side="left")

    self.refresh_btn = tk.Button(
        model_bar, text="⟳",
        font=("Segoe UI", 11),
        bg=THEME["surface"], fg=THEME["text_dim"],
        activebackground=THEME["border"], activeforeground=THEME["text"],
        relief="flat", cursor="hand2", padx=6, pady=0,
        command=self._fetch_models,
    )
    self.refresh_btn.pack(side="left", padx=(2, 0))

    self.vram_label = tk.Label(
        model_bar, text="",
        font=THEME["font_small"], fg=THEME["text_dim"], bg=THEME["surface"]
    )
    self.vram_label.pack(side="left", padx=12)

    # Chat display
    self.chat_display = scrolledtext.ScrolledText(
        self.root,
        wrap=tk.WORD,
        font=THEME["font_mono"],
        bg=THEME["bg"],
        fg=THEME["text"],
        insertbackground=THEME["accent"],
        selectbackground=THEME["accent_dim"],
        relief="flat",
        borderwidth=0,
        padx=16,
        pady=12,
        state="disabled",
        cursor="arrow",
    )
    self.chat_display.pack(fill="both", expand=True)

    self.chat_display.tag_config("user",   foreground=THEME["accent"], font=("Consolas", 10, "bold"))
    self.chat_display.tag_config("ai",     foreground=THEME["green"],  font=("Consolas", 10, "bold"))
    self.chat_display.tag_config("system", foreground=THEME["text_dim"], font=("Consolas", 9, "italic"))
    self.chat_display.tag_config("body",   foreground=THEME["text"],   font=THEME["font_mono"])
    self.chat_display.tag_config("error",  foreground=THEME["red"])

    # Bottom bar
    tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x", side="bottom")

    bottom = tk.Frame(self.root, bg=THEME["surface"], pady=10)
    bottom.pack(fill="x", side="bottom")

    input_frame = tk.Frame(bottom, bg=THEME["border"])
    input_frame.pack(fill="x", padx=12, pady=(0, 6))

    self.input_field = tk.Text(
        input_frame,
        height=3,
        font=THEME["font_mono"],
        bg=THEME["surface"],
        fg=THEME["text"],
        insertbackground=THEME["accent"],
        relief="flat",
        borderwidth=0,
        padx=10,
        pady=8,
        wrap=tk.WORD,
    )
    self.input_field.pack(fill="x", expand=True)
    self.input_field.bind("<Return>", self._on_enter)
    self.input_field.bind("<Shift-Return>", lambda e: None)
    self.input_field.focus()

    btn_row = tk.Frame(bottom, bg=THEME["surface"])
    btn_row.pack(fill="x", padx=12)

    self.send_btn = tk.Button(
        btn_row, text="Send  ↵",
        font=THEME["font_ui"],
        bg=THEME["accent"], fg="#0d1117",
        activebackground="#79c0ff", activeforeground="#0d1117",
        relief="flat", cursor="hand2", padx=14, pady=4,
        command=self._send,
    )
    self.send_btn.pack(side="right")

    tk.Button(
        btn_row, text="Clear",
        font=THEME["font_ui"],
        bg=THEME["user_bubble"], fg=THEME["text_dim"],
        activebackground=THEME["border"], activeforeground=THEME["text"],
        relief="flat", cursor="hand2", padx=14, pady=4,
        command=self._clear,
    ).pack(side="right", padx=(4, 4))

    tk.Label(
        btn_row, text="Shift+Enter for newline",
        font=THEME["font_small"], fg=THEME["text_dim"], bg=THEME["surface"]
    ).pack(side="left")

def _style_optionmenu(self, menu):
    menu.config(
        bg=THEME["user_bubble"],
        fg=THEME["text"],
        activebackground=THEME["accent_dim"],
        activeforeground=THEME["text"],
        relief="flat",
        highlightthickness=0,
        font=("Consolas", 10),
        cursor="hand2",
        bd=0,
    )
    menu["menu"].config(
        bg=THEME["surface"],
        fg=THEME["text"],
        activebackground=THEME["accent_dim"],
        activeforeground=THEME["text"],
        font=("Consolas", 10),
        relief="flat",
        bd=0,
    )

# ── Fetch models ──────────────────────────────────────────────────────────
def _fetch_models(self):
    self.refresh_btn.config(fg=THEME["yellow"])

    def fetch():
        try:
            r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=4)
            r.raise_for_status()
            models = sorted([m["name"] for m in r.json().get("models", [])])
            self.root.after(0, lambda: self._populate_models(models))
            self.root.after(0, lambda: self._set_status("Ollama connected", THEME["green"]))
        except requests.exceptions.ConnectionError:
            self.root.after(0, lambda: self._set_status("Ollama offline", THEME["red"]))
            self.root.after(0, lambda: self._append_system(
                "⚠  Cannot reach Ollama.  Run:  ollama serve"
            ))
        except Exception as e:
            self.root.after(0, lambda: self._set_status(f"Error: {e}", THEME["red"]))
        finally:
            self.root.after(0, lambda: self.refresh_btn.config(fg=THEME["text_dim"]))

    threading.Thread(target=fetch, daemon=True).start()

def _populate_models(self, models):
    if not models:
        self._append_system("⚠  No models found.  Run:  ollama pull qwen2.5:3b")
        return

    self.available_models = models
    menu = self.model_menu["menu"]
    menu.delete(0, "end")

    for m in models:
        menu.add_command(
            label=m,
            command=lambda val=m: self._on_model_change(val),
        )

    if self.current_model.get() not in models:
        self.current_model.set(models[0])
        self._update_vram_hint(models[0])

    self._append_system(
        f"✓  {len(models)} model(s) loaded — "
        + ", ".join(models[:4])
        + (" …" if len(models) > 4 else "")
    )

def _on_model_change(self, selected):
    self.current_model.set(selected)
    self._update_vram_hint(selected)
    self._append_system(f"⇄  Switched to  {selected}")

def _update_vram_hint(self, model_name):
    name = model_name.lower()
    if any(x in name for x in ["70b", "65b"]):
        hint = "~40GB VRAM"
    elif any(x in name for x in ["32b", "34b", "30b"]):
        hint = "~20GB VRAM"
    elif any(x in name for x in ["14b", "13b", "12b"]):
        hint = "~9GB VRAM"
    elif any(x in name for x in ["8b", "7b"]):
        hint = "~5GB VRAM"
    elif any(x in name for x in ["3b", "4b"]):
        hint = "~3GB VRAM"
    elif any(x in name for x in ["1b", "2b"]):
        hint = "~1.5GB VRAM"
    else:
        hint = ""
    self.vram_label.config(text=hint)

# ── Status ────────────────────────────────────────────────────────────────
def _set_status(self, text, color):
    self.status_label.config(text=text, fg=color)
    self.status_dot.config(fg=color)

# ── Chat helpers ──────────────────────────────────────────────────────────
def _append(self, text, tag="body"):
    self.chat_display.config(state="normal")
    self.chat_display.insert("end", text, tag)
    self.chat_display.config(state="disabled")
    self.chat_display.see("end")

def _append_system(self, text):
    self._append(f"\n{text}\n", "system")

def _append_token(self, token):
    self.chat_display.config(state="normal")
    self.chat_display.insert("end", token, "body")
    self.chat_display.config(state="disabled")
    self.chat_display.see("end")

# ── Send ──────────────────────────────────────────────────────────────────
def _on_enter(self, event):
    if not event.state & 0x1:
        self._send()
        return "break"

def _send(self):
    if self.thinking:
        return
    user_input = self.input_field.get("1.0", "end").strip()
    if not user_input:
        return

    model = self.current_model.get()
    self.input_field.delete("1.0", "end")
    self._append(f"\nYou:  ", "user")
    self._append(f"{user_input}\n", "body")

    self.thinking = True
    self.send_btn.config(state="disabled", text="...")
    self._set_status(f"Thinking ({model})…", THEME["accent"])

    threading.Thread(target=self._stream_response, args=(user_input, model), daemon=True).start()

def _stream_response(self, user_input, model):
    self.history.append({"role": "user", "content": user_input})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.history[-MAX_HISTORY:]

    self.root.after(0, lambda: self._append(f"\nAI:   ", "ai"))

    full_response = ""
    try:
        with requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model, "messages": messages, "stream": True},
            stream=True, timeout=120
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line:
                    chunk = json.loads(line)
                    token = chunk.get("message", {}).get("content", "")
                    if token:
                        full_response += token
                        self.root.after(0, lambda t=token: self._append_token(t))
                    if chunk.get("done"):
                        break
    except requests.exceptions.ConnectionError:
        msg = "[Cannot reach Ollama — is it running?]"
        self.root.after(0, lambda: self._append(msg, "error"))
        full_response = msg
    except Exception as e:
        msg = f"[Error: {e}]"
        self.root.after(0, lambda: self._append(msg, "error"))
        full_response = msg

    self.history.append({"role": "assistant", "content": full_response})
    save_history(self.history)

    self.root.after(0, lambda: self._append("\n"))
    self.root.after(0, self._done_thinking)

def _done_thinking(self):
    self.thinking = False
    self.send_btn.config(state="normal", text="Send  ↵")
    self._set_status("Ollama connected", THEME["green"])
    self.input_field.focus()

# ── Clear ─────────────────────────────────────────────────────────────────
def _clear(self):
    self.history.clear()
    if os.path.exists(HISTORY_FILE):
        os.remove(HISTORY_FILE)
    self.chat_display.config(state="normal")
    self.chat_display.delete("1.0", "end")
    self.chat_display.config(state="disabled")
    self._append_system("History cleared.")
```

# ── Entry point ───────────────────────────────────────────────────────────────

if **name** == “**main**”:
root = tk.Tk()
app = AssistantApp(root)
root.mainloop()
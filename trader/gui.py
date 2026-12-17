"""Simple desktop window: type a coin, get BUY / SELL / HOLD. Run with: python -m trader.gui"""
import queue
import threading
import tkinter as tk
from tkinter import ttk

from trader.app import App, build_app
from trader.config import Settings
from trader.domain.models import normalize_asset

BG, CARD, TEXT, MUTED = "#12141a", "#1c1f28", "#e8eaf0", "#8b90a0"
COLORS = {"BUY": "#2ecc71", "SELL": "#ff5c5c", "HOLD": "#f5b83d"}
POSITIONS = {
    "No position": "NONE",
    "I own it (long)": "LONG",
    "I'm short (futures)": "SHORT",
}
EXPLAIN = {
    ("NONE", "BUY"): "Open a long position.",
    ("NONE", "SELL"): "Bearish: do not buy. Short it only if you trade futures.",
    ("LONG", "HOLD"): "Keep what you own.",
    ("LONG", "SELL"): "Sell what you own.",
    ("SHORT", "HOLD"): "Keep your short.",
    ("SHORT", "BUY"): "Close your short (buy back).",
}


class Window:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.app: App | None = None
        self._results: queue.Queue = queue.Queue()  # worker thread -> main thread
        root.title("Trader")
        root.configure(bg=BG)
        root.geometry("460x560")
        root.minsize(420, 520)
        self._style()

        wrap = tk.Frame(root, bg=BG, padx=28, pady=24)
        wrap.pack(fill="both", expand=True)

        tk.Label(wrap, text="What should I do?", bg=BG, fg=TEXT, font=("Helvetica", 20, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Enter a coin. Signals only, nothing is traded.", bg=BG, fg=MUTED,
                 font=("Helvetica", 10)).pack(anchor="w", pady=(2, 18))

        self.coin = tk.StringVar()
        entry = ttk.Entry(wrap, textvariable=self.coin, font=("Helvetica", 16), style="Dark.TEntry")
        entry.pack(fill="x", ipady=6)
        entry.focus()
        entry.bind("<Return>", lambda _e: self.start())

        self.position = tk.StringVar(value="No position")
        ttk.Combobox(wrap, textvariable=self.position, values=list(POSITIONS), state="readonly",
                     font=("Helvetica", 11)).pack(fill="x", pady=(10, 0), ipady=3)

        self.button = tk.Button(wrap, text="Analyze", command=self.start, bg="#4c7dff", fg="white",
                                activebackground="#6b94ff", activeforeground="white", relief="flat",
                                font=("Helvetica", 12, "bold"), cursor="hand2", pady=8)
        self.button.pack(fill="x", pady=(14, 18))

        card = tk.Frame(wrap, bg=CARD, padx=20, pady=18)
        card.pack(fill="both", expand=True)
        self.answer = tk.Label(card, text="-", bg=CARD, fg=MUTED, font=("Helvetica", 48, "bold"))
        self.answer.pack()
        self.advice = tk.Label(card, text="", bg=CARD, fg=TEXT, font=("Helvetica", 11), wraplength=360)
        self.advice.pack(pady=(0, 10))
        self.details = tk.Label(card, text="", bg=CARD, fg=MUTED, font=("Helvetica", 10), justify="left")
        self.details.pack(anchor="w")
        self.warning = tk.Label(card, text="", bg=CARD, fg="#f5b83d", font=("Helvetica", 10), wraplength=360,
                                justify="left")
        self.warning.pack(anchor="w", pady=(8, 0))

        self.status = tk.Label(wrap, text="", bg=BG, fg=MUTED, font=("Helvetica", 9), wraplength=400, justify="left")
        self.status.pack(anchor="w", pady=(10, 0))
        self._poll()

    def _style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TEntry", fieldbackground=CARD, foreground=TEXT, bordercolor=CARD,
                        lightcolor=CARD, darkcolor=CARD, insertcolor=TEXT, padding=6)
        style.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXT,
                        arrowcolor=TEXT, bordercolor=CARD, lightcolor=CARD, darkcolor=CARD)
        style.map("TCombobox", fieldbackground=[("readonly", CARD)], foreground=[("readonly", TEXT)])
        self.root.option_add("*TCombobox*Listbox.background", CARD)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)

    # --- actions -------------------------------------------------------------
    def start(self) -> None:
        try:
            asset = normalize_asset(self.coin.get())
        except ValueError as exc:
            self.status.config(text=str(exc), fg="#ff5c5c")
            return
        position = POSITIONS[self.position.get()]
        self.button.config(state="disabled", text="Analyzing...")
        self.status.config(text=f"Analyzing {asset}, this takes a few seconds...", fg=MUTED)
        self.answer.config(text="...", fg=MUTED)
        self.advice.config(text="")
        self.details.config(text="")
        self.warning.config(text="")
        threading.Thread(target=self._work, args=(asset, position), daemon=True).start()

    def _work(self, asset: str, position: str) -> None:
        """Runs in a worker thread. It never touches the widgets, it only posts to the queue."""
        try:
            if self.app is None:
                self.app = build_app(Settings.load())
            self.app.storage.set_position(asset, position)
            result = self.app.pipeline.analyze(asset, position)
            self._results.put((self._show, (asset, position, result)))
        except SystemExit as exc:  # config problems such as a missing API key
            self._results.put((self._fail, (str(exc),)))
        except ValueError as exc:  # e.g. coin not listed
            self._results.put((self._fail, (str(exc),)))
        except Exception as exc:
            self._results.put((self._fail, (f"{type(exc).__name__}: {exc}",)))

    def _poll(self) -> None:
        """Runs in the main thread: apply any finished result to the widgets."""
        try:
            while True:
                handler, args = self._results.get_nowait()
                handler(*args)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _show(self, asset: str, position: str, result) -> None:
        s = result.signal
        self.answer.config(text=s.signal, fg=COLORS[s.signal])
        self.advice.config(text=EXPLAIN[(position, s.signal)])
        lv = s.key_levels
        self.details.config(
            text=f"{asset}  [{s.timeframe}]\nConfidence: {s.confidence}%\nPrice: {result.price:,}\n"
            f"Support: {lv.support}   Resistance: {lv.resistance}\nNews: {result.sentiment.sentiment}"
        )
        if s.choppy is not None and s.choppy >= 0.6:
            self.warning.config(text=f"Careful: the market looks choppy ({s.choppy:.0%}). Weak signal.")
        self.status.config(text="Done.", fg=MUTED)
        self.button.config(state="normal", text="Analyze")

    def _fail(self, message: str) -> None:
        self.answer.config(text="-", fg=MUTED)
        self.status.config(text=message, fg="#ff5c5c")
        self.button.config(state="normal", text="Analyze")


def main() -> None:
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()

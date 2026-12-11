import os
import queue
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import yt_dlp
except ImportError:
    yt_dlp = None


LANG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "language.cfg")
LANG_NAMES = {"ru": "Русский", "en": "English"}

TEXTS = {
    "ru": {
        "window_title": "SoundCloud Downloader",
        "title": "SoundCloud Downloader",
        "description": "Скачивает аудио, которое доступно для скачивания или которое вы имеете право сохранять.",
        "url_label": "Ссылка на трек:",
        "paste": "Вставить",
        "folder_label": "Папка для сохранения:",
        "browse": "Обзор...",
        "download": "Скачать трек",
        "footer": "Приложение продолжает работать в свёрнутом виде. Оно не обходит запрет на скачивание, установленный автором.",
        "language": "Язык:",
        "status_ready": "Вставьте ссылку на трек SoundCloud.",
        "status_clipboard_empty": "Буфер обмена пуст.",
        "status_connecting": "Подключение к SoundCloud...",
        "status_downloading": "Скачивание: {title}",
        "status_finalizing": "Скачивание завершено, обработка файла...",
        "status_done": "Скачивание завершено.",
        "status_failed": "Не удалось скачать.",
        "missing_dep_title": "Не найдена библиотека",
        "missing_dep_msg": "Сначала запустите install.bat.",
        "invalid_link_title": "Неверная ссылка",
        "invalid_link_msg": "Вставьте обычную ссылку на трек SoundCloud.",
        "missing_folder_title": "Нет папки",
        "missing_folder_msg": "Выберите папку для сохранения.",
        "success_title": "Готово",
        "success_msg": "Готово: {title}\nСохранено в: {folder}",
        "error_title": "Ошибка скачивания",
        "busy_title": "Идёт скачивание",
        "busy_msg": "Скачивание ещё идёт. Всё равно закрыть приложение? Загрузка будет прервана.",
        "default_track": "трек",
    },
    "en": {
        "window_title": "SoundCloud Downloader",
        "title": "SoundCloud Downloader",
        "description": "Downloads audio that is available for download or that you have permission to save.",
        "url_label": "Track URL:",
        "paste": "Paste",
        "folder_label": "Save folder:",
        "browse": "Browse...",
        "download": "Download track",
        "footer": "The app stays open while minimized. It does not bypass tracks whose download is disabled by the creator.",
        "language": "Language:",
        "status_ready": "Paste a SoundCloud track link.",
        "status_clipboard_empty": "Clipboard is empty.",
        "status_connecting": "Connecting to SoundCloud...",
        "status_downloading": "Downloading: {title}",
        "status_finalizing": "Download finished; finalizing file...",
        "status_done": "Download complete.",
        "status_failed": "Download failed.",
        "missing_dep_title": "Missing dependency",
        "missing_dep_msg": "Run install.bat first.",
        "invalid_link_title": "Invalid link",
        "invalid_link_msg": "Paste a normal SoundCloud track URL.",
        "missing_folder_title": "Missing folder",
        "missing_folder_msg": "Choose a save folder.",
        "success_title": "Success",
        "success_msg": "Done: {title}\nSaved in: {folder}",
        "error_title": "Download error",
        "busy_title": "Download in progress",
        "busy_msg": "A download is running. Close the app anyway? The download will stop.",
        "default_track": "track",
    },
}


def load_language():
    try:
        with open(LANG_FILE, "r", encoding="utf-8") as f:
            code = f.read().strip()
        if code in TEXTS:
            return code
    except OSError:
        pass
    return "ru"


def save_language(code):
    try:
        with open(LANG_FILE, "w", encoding="utf-8") as f:
            f.write(code)
    except OSError:
        pass


class SoundCloudDownloader:
    def __init__(self, root):
        self.root = root
        self.lang = load_language()
        self.root.geometry("620x400")
        self.root.minsize(560, 370)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.folder = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Music", "SoundCloud"))
        self.url = tk.StringVar()
        self.status = tk.StringVar()
        self.status_key = "status_ready"
        self.status_args = {}
        self.busy = False
        self.events = queue.Queue()

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)

        # Header: title + language switcher
        header = ttk.Frame(frame)
        header.pack(fill="x")
        self.title_label = ttk.Label(header, font=("Segoe UI", 18, "bold"))
        self.title_label.pack(side="left")

        self.lang_combo = ttk.Combobox(
            header, state="readonly", width=10, values=list(LANG_NAMES.values())
        )
        self.lang_combo.set(LANG_NAMES[self.lang])
        self.lang_combo.pack(side="right")
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        self.lang_label = ttk.Label(header)
        self.lang_label.pack(side="right", padx=(0, 6))

        self.desc_label = ttk.Label(frame, wraplength=560)
        self.desc_label.pack(anchor="w", pady=(6, 18))

        self.url_title = ttk.Label(frame)
        self.url_title.pack(anchor="w")
        url_row = ttk.Frame(frame)
        url_row.pack(fill="x", pady=(5, 14))
        self.url_entry = ttk.Entry(url_row, textvariable=self.url)
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.paste_button = ttk.Button(url_row, command=self.paste)
        self.paste_button.pack(side="left", padx=(8, 0))

        self.folder_title = ttk.Label(frame)
        self.folder_title.pack(anchor="w")
        folder_row = ttk.Frame(frame)
        folder_row.pack(fill="x", pady=(5, 16))
        ttk.Entry(folder_row, textvariable=self.folder).pack(side="left", fill="x", expand=True)
        self.browse_button = ttk.Button(folder_row, command=self.choose_folder)
        self.browse_button.pack(side="left", padx=(8, 0))

        self.download_button = ttk.Button(frame, command=self.start_download)
        self.download_button.pack(fill="x", ipady=7)

        self.progress = ttk.Progressbar(frame, mode="indeterminate")
        self.progress.pack(fill="x", pady=(14, 8))
        ttk.Label(frame, textvariable=self.status, wraplength=560).pack(anchor="w")

        self.footer_label = ttk.Label(frame, foreground="#666", wraplength=560)
        self.footer_label.pack(anchor="w", side="bottom", pady=(18, 0))

        self.apply_language()
        self.url_entry.focus_set()
        self.root.after(100, self.process_events)

    # ---------- localization ----------
    def t(self, key, **kwargs):
        text = TEXTS[self.lang].get(key, key)
        return text.format(**kwargs) if kwargs else text

    def set_status(self, key, **kwargs):
        self.status_key = key
        self.status_args = kwargs
        self.status.set(self.t(key, **kwargs))

    def apply_language(self):
        self.root.title(self.t("window_title"))
        self.title_label.config(text=self.t("title"))
        self.lang_label.config(text=self.t("language"))
        self.desc_label.config(text=self.t("description"))
        self.url_title.config(text=self.t("url_label"))
        self.paste_button.config(text=self.t("paste"))
        self.folder_title.config(text=self.t("folder_label"))
        self.browse_button.config(text=self.t("browse"))
        self.download_button.config(text=self.t("download"))
        self.footer_label.config(text=self.t("footer"))
        self.status.set(self.t(self.status_key, **self.status_args))

    def on_language_change(self, _event=None):
        chosen = self.lang_combo.get()
        for code, name in LANG_NAMES.items():
            if name == chosen:
                self.lang = code
                save_language(code)
                break
        self.apply_language()
        self.url_entry.focus_set()

    # ---------- actions ----------
    def paste(self):
        try:
            self.url.set(self.root.clipboard_get().strip())
        except tk.TclError:
            self.set_status("status_clipboard_empty")

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.folder.get() or os.path.expanduser("~"))
        if chosen:
            self.folder.set(chosen)

    def start_download(self):
        if yt_dlp is None:
            messagebox.showerror(self.t("missing_dep_title"), self.t("missing_dep_msg"))
            return

        url = self.url.get().strip()
        if not url.startswith(("https://soundcloud.com/", "http://soundcloud.com/")):
            messagebox.showwarning(self.t("invalid_link_title"), self.t("invalid_link_msg"))
            return
        if self.busy:
            return

        raw_folder = self.folder.get().strip()
        if not raw_folder:
            messagebox.showwarning(self.t("missing_folder_title"), self.t("missing_folder_msg"))
            return
        folder = os.path.abspath(os.path.expanduser(raw_folder))

        os.makedirs(folder, exist_ok=True)
        self.busy = True
        self.download_button.config(state="disabled")
        self.progress.start(12)
        self.set_status("status_connecting")
        threading.Thread(target=self.download_worker, args=(url, folder), daemon=True).start()

    def download_worker(self, url, folder):
        def hook(data):
            if data.get("status") == "downloading":
                info = data.get("info_dict") or {}
                title = info.get("title") or ""
                self.events.put(("downloading", title))
            elif data.get("status") == "finished":
                self.events.put(("finalizing", None))

        options = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(folder, "%(title).180B [%(id)s].%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [hook],
            "retries": 3,
        }
        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(url, download=True)
            title = info.get("title") or ""
            self.events.put(("success", (title, folder)))
        except Exception as exc:
            with open("downloader_error.log", "a", encoding="utf-8") as log:
                log.write("\n\n--- Download error ---\n")
                log.write(traceback.format_exc())
            self.events.put(("error", str(exc)))

    def process_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "downloading":
                    self.set_status("status_downloading", title=payload or self.t("default_track"))
                elif kind == "finalizing":
                    self.set_status("status_finalizing")
                elif kind == "success":
                    title, folder = payload
                    self.finish()
                    self.set_status("status_done")
                    messagebox.showinfo(
                        self.t("success_title"),
                        self.t("success_msg", title=title or self.t("default_track"), folder=folder),
                    )
                elif kind == "error":
                    self.finish()
                    self.set_status("status_failed")
                    messagebox.showerror(self.t("error_title"), payload)
        except queue.Empty:
            pass
        self.root.after(100, self.process_events)

    def finish(self):
        self.progress.stop()
        self.busy = False
        self.download_button.config(state="normal")

    def on_close(self):
        if self.busy:
            if not messagebox.askyesno(self.t("busy_title"), self.t("busy_msg")):
                return
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SoundCloudDownloader(root)
    root.mainloop()

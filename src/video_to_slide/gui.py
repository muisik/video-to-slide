from __future__ import annotations

import queue
import threading
import traceback
from pathlib import Path
from typing import Optional

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .i18n import t
from .models import (
    DEFAULT_DUPLICATE_THRESHOLD,
    DEFAULT_LOCAL_CHANGE_THRESHOLD,
    DEFAULT_NEW_SLIDE_THRESHOLD,
    DEFAULT_SAMPLE_INTERVAL,
    DEFAULT_STABLE_SECONDS,
    DEFAULT_STABLE_THRESHOLD,
    DetectionSettings,
    InputSourceType,
    QUALITY_CHOICES,
    ROI_MODE_CHOICES,
    RoiMode,
)
from .pipeline import ProcessingPipeline


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = "en"
        self.root.title(t("app_title", self.lang, version=__version__))

        self.root.geometry("820x660")
        self.root.minsize(700, 540)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.source_type = tk.StringVar(value=InputSourceType.YOUTUBE.value)
        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Desktop"))

        self.roi_mode_label = tk.StringVar(value=t("roi_first", self.lang))
        self.video_quality = tk.StringVar(value=t("quality_highest", self.lang))

        # Çıktı Formatı Bayrakları
        self.export_png = tk.BooleanVar(value=True)
        self.export_pdf = tk.BooleanVar(value=True)
        self.export_pptx = tk.BooleanVar(value=True)

        self.stop_event = threading.Event()
        self.worker_thread: Optional[threading.Thread] = None

        self.sample_interval = tk.StringVar(value=str(DEFAULT_SAMPLE_INTERVAL))
        self.new_slide_threshold = tk.StringVar(value=str(DEFAULT_NEW_SLIDE_THRESHOLD))
        self.local_change_threshold = tk.StringVar(value=str(DEFAULT_LOCAL_CHANGE_THRESHOLD))
        self.stable_threshold = tk.StringVar(value=str(DEFAULT_STABLE_THRESHOLD))
        self.stable_seconds = tk.StringVar(value=str(DEFAULT_STABLE_SECONDS))
        self.duplicate_threshold = tk.StringVar(value=str(DEFAULT_DUPLICATE_THRESHOLD))

        self._build()
        self._poll_log()

    def _build(self) -> None:
        # Üst Başlık ve Dil Bayrak Butonları
        top_bar = ttk.Frame(self.root, padding=(14, 10, 14, 4))
        top_bar.pack(fill="x")

        self.lbl_header = ttk.Label(
            top_bar,
            text=t("header_title", self.lang),
            font=("Segoe UI", 13, "bold"),
        )
        self.lbl_header.pack(side="left")

        lang_frame = ttk.Frame(top_bar)
        lang_frame.pack(side="right")

        self.btn_lang_tr = tk.Button(
            lang_frame,
            text="🇹🇷",
            font=("Segoe UI Emoji", 14),
            relief="flat",
            bd=0,
            padx=4,
            pady=0,
            cursor="hand2",
            activebackground="#e2e8f0",
            bg="#e2e8f0" if self.lang == "tr" else self.root.cget("bg"),
            command=lambda: self._set_language("tr"),
        )
        self.btn_lang_tr.pack(side="left", padx=4)

        self.btn_lang_en = tk.Button(
            lang_frame,
            text="🇺🇸",
            font=("Segoe UI Emoji", 14),
            relief="flat",
            bd=0,
            padx=4,
            pady=0,
            cursor="hand2",
            activebackground="#e2e8f0",
            bg="#e2e8f0" if self.lang == "en" else self.root.cget("bg"),
            command=lambda: self._set_language("en"),
        )
        self.btn_lang_en.pack(side="left", padx=4)


        # Sekmeli Yapı
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        self.tab_main = ttk.Frame(self.notebook, padding=12)
        self.tab_settings = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.tab_main, text=t("tab_main", self.lang))
        self.notebook.add(self.tab_settings, text=t("tab_settings", self.lang))

        self._build_main_tab(self.tab_main)
        self._build_settings_tab(self.tab_settings)

    def _build_main_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(7, weight=1)

        # Giriş Kaynağı Seçimi
        self.source_frame = ttk.LabelFrame(
            parent, text=t("source_group", self.lang), padding=(10, 6)
        )
        self.source_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 6))

        self.rb_youtube = ttk.Radiobutton(
            self.source_frame,
            text=t("source_youtube", self.lang),
            value=InputSourceType.YOUTUBE.value,
            variable=self.source_type,
            command=self._on_source_type_change,
        )
        self.rb_youtube.grid(row=0, column=0, padx=(4, 16), pady=2, sticky="w")

        self.rb_file = ttk.Radiobutton(
            self.source_frame,
            text=t("source_file", self.lang),
            value=InputSourceType.LOCAL_FILE.value,
            variable=self.source_type,
            command=self._on_source_type_change,
        )
        self.rb_file.grid(row=0, column=1, padx=(0, 16), pady=2, sticky="w")

        self.rb_folder = ttk.Radiobutton(
            self.source_frame,
            text=t("source_folder", self.lang),
            value=InputSourceType.LOCAL_FOLDER.value,
            variable=self.source_type,
            command=self._on_source_type_change,
        )
        self.rb_folder.grid(row=0, column=2, padx=(0, 4), pady=2, sticky="w")

        # Giriş Yolu / URL
        self.input_label = ttk.Label(parent, text=t("label_youtube", self.lang))
        self.input_label.grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(parent, textvariable=self.input_path).grid(
            row=1, column=1, sticky="ew", padx=(6, 6), pady=3
        )
        self.browse_button = ttk.Button(
            parent, text=t("btn_browse", self.lang), command=self._browse_input, width=10
        )
        self.browse_button.grid(row=1, column=2, sticky="ew", pady=3)

        # Çıktı Klasörü
        self.lbl_output = ttk.Label(parent, text=t("label_output", self.lang))
        self.lbl_output.grid(row=2, column=0, sticky="w", pady=3)
        ttk.Entry(parent, textvariable=self.output_dir).grid(
            row=2, column=1, sticky="ew", padx=(6, 6), pady=3
        )
        self.btn_output = ttk.Button(
            parent, text=t("btn_choose_folder", self.lang), command=self._choose_output, width=10
        )
        self.btn_output.grid(row=2, column=2, sticky="ew", pady=3)

        # Çıktı Formatları
        self.formats_box = ttk.LabelFrame(
            parent, text=t("formats_group", self.lang), padding=(10, 6)
        )
        self.formats_box.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(4, 6))

        self.cb_png = ttk.Checkbutton(
            self.formats_box, text=t("format_png", self.lang), variable=self.export_png
        )
        self.cb_png.grid(row=0, column=0, padx=(4, 20), pady=2, sticky="w")

        self.cb_pdf = ttk.Checkbutton(
            self.formats_box, text=t("format_pdf", self.lang), variable=self.export_pdf
        )
        self.cb_pdf.grid(row=0, column=1, padx=(0, 20), pady=2, sticky="w")

        self.cb_pptx = ttk.Checkbutton(
            self.formats_box, text=t("format_pptx", self.lang), variable=self.export_pptx
        )
        self.cb_pptx.grid(row=0, column=2, padx=(0, 4), pady=2, sticky="w")

        # Seçenekler (Sunum Alanı ve Kalite)
        options_frame = ttk.Frame(parent)
        options_frame.grid(row=4, column=0, columnspan=3, sticky="ew", pady=4)
        options_frame.columnconfigure(1, weight=3)
        options_frame.columnconfigure(3, weight=2)

        self.lbl_roi = ttk.Label(options_frame, text=t("label_roi", self.lang))
        self.lbl_roi.grid(row=0, column=0, sticky="w", padx=(0, 6), pady=2)

        self.roi_combo = ttk.Combobox(
            options_frame,
            textvariable=self.roi_mode_label,
            state="readonly",
        )
        self._update_roi_choices()
        self.roi_combo.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=2)

        self.quality_label = ttk.Label(options_frame, text=t("label_quality", self.lang))
        self.quality_label.grid(row=0, column=2, sticky="w", padx=(0, 6), pady=2)

        self.quality_combo = ttk.Combobox(
            options_frame,
            textvariable=self.video_quality,
            state="readonly",
            width=16,
        )
        self._update_quality_choices()
        self.quality_combo.grid(row=0, column=3, sticky="ew", pady=2)

        # Aksiyon Butonları
        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=5, column=0, columnspan=3, sticky="ew", pady=6)
        btn_frame.columnconfigure(0, weight=3)
        btn_frame.columnconfigure(1, weight=1)

        self.start_button = ttk.Button(
            btn_frame,
            text=t("btn_start", self.lang),
            command=self._start,
        )
        self.start_button.grid(row=0, column=0, sticky="ew", padx=(0, 8), ipady=3)

        self.stop_button = ttk.Button(
            btn_frame,
            text=t("btn_stop", self.lang),
            command=self._stop,
            state="disabled",
        )
        self.stop_button.grid(row=0, column=1, sticky="ew", ipady=3)

        # Log Başlığı
        self.lbl_log = ttk.Label(
            parent, text=t("log_title", self.lang), font=("Segoe UI", 9, "bold")
        )
        self.lbl_log.grid(row=6, column=0, columnspan=3, sticky="w", pady=(4, 2))

        # Log Kutusu
        log_frame = ttk.Frame(parent)
        log_frame.grid(row=7, column=0, columnspan=3, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_box = tk.Text(log_frame, height=8, wrap="word", state="disabled")
        self.log_box.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_box.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_box.configure(yscrollcommand=scrollbar.set)

    def _build_settings_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.columnconfigure(3, weight=1)

        self.lbl_settings_title = ttk.Label(
            parent,
            text=t("settings_title", self.lang),
            font=("Segoe UI", 11, "bold"),
        )
        self.lbl_settings_title.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        self.field_labels: dict[str, ttk.Label] = {}
        fields = [
            ("lbl_sample_interval", self.sample_interval, 1, 0),
            ("lbl_new_slide", self.new_slide_threshold, 1, 2),
            ("lbl_local_change", self.local_change_threshold, 2, 0),
            ("lbl_stable_diff", self.stable_threshold, 2, 2),
            ("lbl_stable_sec", self.stable_seconds, 3, 0),
            ("lbl_duplicate", self.duplicate_threshold, 3, 2),
        ]

        for key, var, row, col in fields:
            lbl = ttk.Label(parent, text=t(key, self.lang))
            lbl.grid(row=row, column=col, sticky="w", padx=(0, 6), pady=6)
            self.field_labels[key] = lbl
            ttk.Entry(parent, textvariable=var, width=12).grid(
                row=row, column=col + 1, sticky="ew", padx=(0, 12), pady=6
            )

        # Bilgilendirme Kutusu
        self.info_box = ttk.LabelFrame(
            parent, text=t("info_title", self.lang), padding=(10, 8)
        )
        self.info_box.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(12, 8))

        self.lbl_info_text = ttk.Label(
            self.info_box, text=t("info_text", self.lang), justify="left", wraplength=700
        )
        self.lbl_info_text.pack(fill="x")

        # Sıfırlama Butonu
        self.btn_reset = ttk.Button(
            parent,
            text=t("btn_reset", self.lang),
            command=self._reset_settings,
        )
        self.btn_reset.grid(row=5, column=0, columnspan=2, sticky="w", pady=6)

        # Geliştirici & Proje Bilgilendirme Kartı
        self.author_box = ttk.LabelFrame(
            parent, text=t("author_title", self.lang), padding=(10, 8)
        )
        self.author_box.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(8, 4))

        self.lbl_author_text = ttk.Label(
            self.author_box,
            text=t("author_text", self.lang),
            justify="left",
            wraplength=700,
        )
        self.lbl_author_text.pack(fill="x")

    def _set_language(self, lang: str) -> None:

        self.lang = lang
        default_bg = self.root.cget("bg")
        self.btn_lang_tr.configure(
            bg="#cbd5e1" if self.lang == "tr" else default_bg,
            relief="solid" if self.lang == "tr" else "flat",
            bd=1 if self.lang == "tr" else 0,
        )
        self.btn_lang_en.configure(
            bg="#cbd5e1" if self.lang == "en" else default_bg,
            relief="solid" if self.lang == "en" else "flat",
            bd=1 if self.lang == "en" else 0,
        )
        self._refresh_ui_texts()


    def _update_roi_choices(self) -> None:
        choices = [
            t("roi_first", self.lang),
            t("roi_every", self.lang),
            t("roi_full", self.lang),
        ]
        self.roi_combo["values"] = choices
        if self.roi_mode_label.get() not in choices:
            self.roi_mode_label.set(choices[0])

    def _update_quality_choices(self) -> None:
        choices = [
            t("quality_highest", self.lang),
            t("quality_1080", self.lang),
            t("quality_720", self.lang),
            t("quality_480", self.lang),
            t("quality_360", self.lang),
        ]
        self.quality_combo["values"] = choices
        if self.video_quality.get() not in choices:
            self.video_quality.set(choices[0])

    def _refresh_ui_texts(self) -> None:
        self.root.title(t("app_title", self.lang, version=__version__))
        self.lbl_header.configure(text=t("header_title", self.lang))

        self.notebook.tab(0, text=t("tab_main", self.lang))
        self.notebook.tab(1, text=t("tab_settings", self.lang))

        self.source_frame.configure(text=t("source_group", self.lang))
        self.rb_youtube.configure(text=t("source_youtube", self.lang))
        self.rb_file.configure(text=t("source_file", self.lang))
        self.rb_folder.configure(text=t("source_folder", self.lang))

        self._on_source_type_change()
        self.lbl_output.configure(text=t("label_output", self.lang))
        self.browse_button.configure(text=t("btn_browse", self.lang))
        self.btn_output.configure(text=t("btn_choose_folder", self.lang))

        self.formats_box.configure(text=t("formats_group", self.lang))
        self.cb_png.configure(text=t("format_png", self.lang))
        self.cb_pdf.configure(text=t("format_pdf", self.lang))
        self.cb_pptx.configure(text=t("format_pptx", self.lang))

        self.lbl_roi.configure(text=t("label_roi", self.lang))
        self.quality_label.configure(text=t("label_quality", self.lang))
        self._update_roi_choices()
        self._update_quality_choices()

        self.start_button.configure(text=t("btn_start", self.lang))
        self.stop_button.configure(text=t("btn_stop", self.lang))
        self.lbl_log.configure(text=t("log_title", self.lang))

        self.lbl_settings_title.configure(text=t("settings_title", self.lang))
        for key, lbl in self.field_labels.items():
            lbl.configure(text=t(key, self.lang))

        self.info_box.configure(text=t("info_title", self.lang))
        self.lbl_info_text.configure(text=t("info_text", self.lang))
        self.btn_reset.configure(text=t("btn_reset", self.lang))
        self.author_box.configure(text=t("author_title", self.lang))
        self.lbl_author_text.configure(text=t("author_text", self.lang))


    def _on_source_type_change(self) -> None:
        st = self.source_type.get()
        if st == InputSourceType.YOUTUBE.value:
            self.input_label.configure(text=t("label_youtube", self.lang))
            self.quality_combo.configure(state="readonly")
        elif st == InputSourceType.LOCAL_FILE.value:
            self.input_label.configure(text=t("label_file", self.lang))
            self.quality_combo.configure(state="disabled")
        else:
            self.input_label.configure(text=t("label_folder", self.lang))
            self.quality_combo.configure(state="disabled")

    def _browse_input(self) -> None:
        st = self.source_type.get()
        if st == InputSourceType.LOCAL_FILE.value:
            chosen = filedialog.askopenfilename(
                title="Video",
                filetypes=[
                    ("Video Files", "*.mp4;*.mkv;*.mov;*.webm;*.avi;*.m4v"),
                    ("All Files", "*.*"),
                ],
            )
            if chosen:
                self.input_path.set(chosen)
        elif st == InputSourceType.LOCAL_FOLDER.value:
            chosen = filedialog.askdirectory(title="Folder")
            if chosen:
                self.input_path.set(chosen)
        else:
            try:
                clipboard_text = self.root.clipboard_get().strip()
                if "youtube.com" in clipboard_text or "youtu.be" in clipboard_text:
                    self.input_path.set(clipboard_text)
                    self._log(f"URL: {clipboard_text}")
                else:
                    messagebox.showinfo(
                        t("msg_info", self.lang),
                        t("msg_missing_input", self.lang),
                    )
            except Exception:
                messagebox.showinfo(
                    t("msg_info", self.lang),
                    t("msg_missing_input", self.lang),
                )

    def _choose_output(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.output_dir.get())
        if chosen:
            self.output_dir.set(chosen)

    def _reset_settings(self) -> None:
        self.sample_interval.set(str(DEFAULT_SAMPLE_INTERVAL))
        self.new_slide_threshold.set(str(DEFAULT_NEW_SLIDE_THRESHOLD))
        self.local_change_threshold.set(str(DEFAULT_LOCAL_CHANGE_THRESHOLD))
        self.stable_threshold.set(str(DEFAULT_STABLE_THRESHOLD))
        self.stable_seconds.set(str(DEFAULT_STABLE_SECONDS))
        self.duplicate_threshold.set(str(DEFAULT_DUPLICATE_THRESHOLD))
        messagebox.showinfo(t("msg_info", self.lang), t("msg_reset_done", self.lang))

    def _log(self, message: str) -> None:
        self.log_queue.put(message)

    def _poll_log(self) -> None:
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.log_box.configure(state="normal")
                self.log_box.insert("end", message + "\n")
                self.log_box.see("end")
                self.log_box.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(150, self._poll_log)

    @staticmethod
    def _number(value: str, field_name: str) -> float:
        try:
            return float(value.strip().replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"{field_name} must be numeric.") from exc

    def _read_settings(self) -> DetectionSettings:
        raw_quality = self.video_quality.get().replace("p", "").strip()
        height_val = QUALITY_CHOICES.get(self.video_quality.get())
        if height_val is None:
            try:
                height_val = int(raw_quality)
            except ValueError:
                height_val = 1080

        settings = DetectionSettings(
            sample_interval=self._number(self.sample_interval.get(), "Sample interval"),
            new_slide_threshold=self._number(self.new_slide_threshold.get(), "New slide threshold"),
            local_change_threshold=self._number(self.local_change_threshold.get(), "Local threshold"),
            stable_threshold=self._number(self.stable_threshold.get(), "Stable diff threshold"),
            stable_seconds=self._number(self.stable_seconds.get(), "Stable duration"),
            duplicate_threshold=self._number(self.duplicate_threshold.get(), "Duplicate threshold"),
            max_video_height=height_val,
            export_png=self.export_png.get(),
            export_pdf=self.export_pdf.get(),
            export_pptx=self.export_pptx.get(),
        )
        if not 0.10 <= settings.sample_interval <= 2.0:
            raise ValueError("Sampling interval must be between 0.10–2.0 seconds.")
        for name, value in [
            ("New slide", settings.new_slide_threshold),
            ("Local change", settings.local_change_threshold),
            ("Stable diff", settings.stable_threshold),
            ("Duplicate", settings.duplicate_threshold),
        ]:
            if not 0 <= value <= 100:
                raise ValueError(f"{name} must be between 0–100%.")
        if not 0.20 <= settings.stable_seconds <= 5.0:
            raise ValueError("Stable duration must be between 0.20–5.0 seconds.")
        return settings

    def _stop(self) -> None:
        if self.worker_thread is None or not self.worker_thread.is_alive():
            return
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self._log(t("log_stopping", self.lang))

    def _start(self) -> None:
        input_val = self.input_path.get().strip()
        if not input_val:
            messagebox.showerror(
                t("msg_error", self.lang),
                t("msg_missing_input", self.lang),
            )
            return

        if not (self.export_png.get() or self.export_pdf.get() or self.export_pptx.get()):
            messagebox.showerror(
                t("msg_error", self.lang),
                t("msg_missing_format", self.lang),
            )
            return

        try:
            settings = self._read_settings()
        except ValueError as exc:
            messagebox.showerror(t("msg_error", self.lang), str(exc))
            return

        output_root = Path(self.output_dir.get()).expanduser()
        try:
            output_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror(t("msg_error", self.lang), str(exc))
            return

        roi_mode = ROI_MODE_CHOICES.get(
            self.roi_mode_label.get(),
            RoiMode.FIRST_VIDEO_ONLY,
        )
        source_type = InputSourceType(self.source_type.get())

        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._log("=" * 60)
        self._log(t("log_started", self.lang))
        self.worker_thread = threading.Thread(
            target=self._worker,
            args=(input_val, output_root, roi_mode, source_type, settings),
            daemon=True,
        )
        self.worker_thread.start()

    def _worker(
        self,
        input_source: str,
        output_root: Path,
        roi_mode: RoiMode,
        source_type: InputSourceType,
        settings: DetectionSettings,
    ) -> None:
        try:
            result = ProcessingPipeline(self._log).run(
                url=input_source,
                output_root=output_root,
                roi_mode=roi_mode,
                source_type=source_type,
                settings=settings,
                stop_event=self.stop_event,
            )
            title = t("msg_stopped" if result.stopped else "msg_completed", self.lang)
            summary = t(
                "msg_processed",
                self.lang,
                processed=result.processed,
                skipped=result.skipped,
                failures=len(result.failures),
            )
            if result.failures:
                summary += f"\n\nLog: {result.collection_root / 'playlist_hata_ozeti.txt'}"
            self.root.after(
                0,
                lambda: messagebox.showinfo(title, summary),
            )
        except Exception as exc:
            self._log(f"ERROR: {exc}")
            try:
                (output_root / "slayt_hata_logu.txt").write_text(
                    traceback.format_exc(),
                    encoding="utf-8",
                )
            except OSError:
                pass
            self.root.after(
                0,
                lambda: messagebox.showerror(t("msg_error", self.lang), str(exc)),
            )
        finally:
            self.root.after(0, lambda: self.start_button.configure(state="normal"))
            self.root.after(0, lambda: self.stop_button.configure(state="disabled"))
            self.worker_thread = None

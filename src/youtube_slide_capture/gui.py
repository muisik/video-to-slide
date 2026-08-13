from __future__ import annotations

import queue
import threading
import traceback
from pathlib import Path
from typing import Optional

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .models import (
    DEFAULT_DUPLICATE_THRESHOLD,
    DEFAULT_LOCAL_CHANGE_THRESHOLD,
    DEFAULT_NEW_SLIDE_THRESHOLD,
    DEFAULT_QUALITY_LABEL,
    DEFAULT_SAMPLE_INTERVAL,
    DEFAULT_STABLE_SECONDS,
    DEFAULT_STABLE_THRESHOLD,
    DetectionSettings,
    QUALITY_CHOICES,
)
from .pipeline import ProcessingPipeline


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"YouTube Slayt Yakalayıcı v{__version__}")
        self.root.geometry("820x790")
        self.root.minsize(740, 680)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.url = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Desktop"))
        self.select_roi = tk.BooleanVar(value=True)
        self.video_quality = tk.StringVar(value=DEFAULT_QUALITY_LABEL)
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
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(10, weight=1)

        ttk.Label(outer, text="YouTube Slayt Yakalayıcı", font=("", 16, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 14)
        )
        ttk.Label(outer, text="Video / oynatma listesi linki").grid(row=1, column=0, sticky="w")
        ttk.Entry(outer, textvariable=self.url).grid(
            row=1, column=1, columnspan=2, sticky="ew", pady=5
        )
        ttk.Label(outer, text="Çıktı klasörü").grid(row=2, column=0, sticky="w")
        ttk.Entry(outer, textvariable=self.output_dir).grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Button(outer, text="Seç", command=self._choose_output).grid(row=2, column=2, padx=(8, 0))
        ttk.Checkbutton(
            outer,
            text="Sunum alanını ilk videoda bir kez seç (önerilir)",
            variable=self.select_roi,
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 6))

        ttk.Label(outer, text="Video kalitesi").grid(row=4, column=0, sticky="w", pady=5)
        ttk.Combobox(
            outer,
            textvariable=self.video_quality,
            values=list(QUALITY_CHOICES.keys()),
            state="readonly",
        ).grid(row=4, column=1, columnspan=2, sticky="ew", pady=5)

        settings_box = ttk.LabelFrame(
            outer,
            text="Algılama ayarları — önerilen değerler hazır gelir",
            padding=12,
        )
        settings_box.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(4, 10))
        settings_box.columnconfigure(1, weight=1)
        settings_box.columnconfigure(3, weight=1)

        fields = [
            ("Örnekleme aralığı (sn)", self.sample_interval, 0, 0),
            ("Genel yeni slayt farkı (%)", self.new_slide_threshold, 0, 2),
            ("Yerel değişim farkı (%)", self.local_change_threshold, 1, 0),
            ("Sabit kare farkı (%)", self.stable_threshold, 1, 2),
            ("Sabit kalma süresi (sn)", self.stable_seconds, 2, 0),
            ("Birebir tekrar farkı (%)", self.duplicate_threshold, 2, 2),
        ]
        for label, variable, row, column in fields:
            ttk.Label(settings_box, text=label).grid(
                row=row, column=column, sticky="w", padx=(0, 8), pady=5
            )
            ttk.Entry(settings_box, textvariable=variable, width=12).grid(
                row=row, column=column + 1, sticky="ew", pady=5
            )

        ttk.Label(
            outer,
            text=(
                "İlk sabit ve notsuz kare kaydedilir. Karşılaştırmada parlak tahta "
                "kalemi renkleri temizlenir; kaydedilen PNG orijinaldir. Sonraki "
                "videolar tarama sürerken arka planda tek tek indirilir."
            ),
            wraplength=770,
        ).grid(row=6, column=0, columnspan=3, sticky="w", pady=(2, 12))

        self.start_button = ttk.Button(
            outer,
            text="İndir ve PNG + PDF + PowerPoint Oluştur",
            command=self._start,
        )
        self.start_button.grid(row=7, column=0, columnspan=3, sticky="ew", pady=5)
        self.stop_button = ttk.Button(
            outer,
            text="Durdur",
            command=self._stop,
            state="disabled",
        )
        self.stop_button.grid(row=8, column=0, columnspan=3, sticky="ew", pady=5)
        ttk.Label(outer, text="İşlem kaydı").grid(
            row=9, column=0, columnspan=3, sticky="w", pady=(12, 4)
        )
        self.log_box = tk.Text(outer, height=14, wrap="word", state="disabled")
        self.log_box.grid(row=10, column=0, columnspan=3, sticky="nsew")

    def _choose_output(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.output_dir.get())
        if chosen:
            self.output_dir.set(chosen)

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
            raise ValueError(f"{field_name} sayısal olmalı.") from exc

    def _read_settings(self) -> DetectionSettings:
        settings = DetectionSettings(
            sample_interval=self._number(self.sample_interval.get(), "Örnekleme aralığı"),
            new_slide_threshold=self._number(self.new_slide_threshold.get(), "Genel değişim"),
            local_change_threshold=self._number(self.local_change_threshold.get(), "Yerel değişim"),
            stable_threshold=self._number(self.stable_threshold.get(), "Sabit kare farkı"),
            stable_seconds=self._number(self.stable_seconds.get(), "Sabit kalma süresi"),
            duplicate_threshold=self._number(self.duplicate_threshold.get(), "Tekrar farkı"),
            max_video_height=QUALITY_CHOICES.get(self.video_quality.get(), 1080),
        )
        if not 0.10 <= settings.sample_interval <= 2.0:
            raise ValueError("Örnekleme aralığı 0,10–2 saniye arasında olmalı.")
        for name, value in [
            ("Genel değişim", settings.new_slide_threshold),
            ("Yerel değişim", settings.local_change_threshold),
            ("Sabit kare farkı", settings.stable_threshold),
            ("Tekrar farkı", settings.duplicate_threshold),
        ]:
            if not 0 <= value <= 100:
                raise ValueError(f"{name} %0–100 arasında olmalı.")
        if not 0.20 <= settings.stable_seconds <= 5.0:
            raise ValueError("Sabit kalma süresi 0,20–5 saniye arasında olmalı.")
        return settings

    def _stop(self) -> None:
        if self.worker_thread is None or not self.worker_thread.is_alive():
            return
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self._log(
            "Durdurma istendi. Mevcut indirme/tarama güvenli noktada kesilecek; "
            "tamamlanmış işler ve indirilmiş kaynaklar korunacak."
        )

    def _start(self) -> None:
        url = self.url.get().strip()
        if not url:
            messagebox.showerror("Eksik bilgi", "YouTube bağlantısını girin.")
            return
        try:
            settings = self._read_settings()
        except ValueError as exc:
            messagebox.showerror("Ayar hatası", str(exc))
            return

        output_root = Path(self.output_dir.get()).expanduser()
        try:
            output_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Klasör hatası", str(exc))
            return

        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._log("=" * 60)
        self._log("İşlem başlatıldı.")
        self.worker_thread = threading.Thread(
            target=self._worker,
            args=(url, output_root, self.select_roi.get(), settings),
            daemon=True,
        )
        self.worker_thread.start()

    def _worker(
        self,
        url: str,
        output_root: Path,
        select_roi: bool,
        settings: DetectionSettings,
    ) -> None:
        try:
            result = ProcessingPipeline(self._log).run(
                url=url,
                output_root=output_root,
                select_roi=select_roi,
                settings=settings,
                stop_event=self.stop_event,
            )
            title = "Durduruldu" if result.stopped else "Tamamlandı"
            summary = (
                f"{'İşlem durduruldu' if result.stopped else 'İşlem tamamlandı'}.\n\n"
                f"Yeni işlenen: {result.processed}\n"
                f"Zaten hazır olduğu için atlanan: {result.skipped}\n"
                f"Hatalı: {len(result.failures)}"
            )
            if result.failures:
                summary += f"\n\nHata özeti:\n{result.collection_root / 'playlist_hata_ozeti.txt'}"
            self.root.after(
                0,
                lambda: messagebox.showinfo(title, summary),
            )
        except Exception as exc:
            self._log(f"HATA: {exc}")
            try:
                (output_root / "youtube_slayt_hata_logu.txt").write_text(
                    traceback.format_exc(),
                    encoding="utf-8",
                )
            except OSError:
                pass
            self.root.after(
                0,
                lambda: messagebox.showerror("İşlem başarısız", str(exc)),
            )
        finally:
            self.root.after(0, lambda: self.start_button.configure(state="normal"))
            self.root.after(0, lambda: self.stop_button.configure(state="disabled"))
            self.worker_thread = None

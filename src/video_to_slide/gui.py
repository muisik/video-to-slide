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
    InputSourceType,
    QUALITY_CHOICES,
    ROI_MODE_CHOICES,
    RoiMode,
)
from .pipeline import ProcessingPipeline


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"Video to Slide — Slayt Yakalayıcı v{__version__}")
        self.root.geometry("880x820")
        self.root.minsize(780, 700)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.source_type = tk.StringVar(value=InputSourceType.YOUTUBE.value)
        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Desktop"))
        self.roi_mode_label = tk.StringVar(
            value="İlk videoda bir kez seç ve tümüne uygula (Önerilir)"
        )
        self.video_quality = tk.StringVar(value=DEFAULT_QUALITY_LABEL)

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
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=12, pady=12)

        tab_main = ttk.Frame(notebook, padding=14)
        tab_settings = ttk.Frame(notebook, padding=14)

        notebook.add(tab_main, text="🎬  İşlem Merkezi")
        notebook.add(tab_settings, text="⚙️  Gelişmiş Algılama Ayarları")

        self._build_main_tab(tab_main)
        self._build_settings_tab(tab_settings)

    def _build_main_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(9, weight=1)

        # Başlık
        ttk.Label(
            parent,
            text="Video to Slide — Otomatik Slayt ve Not Çıkarıcı",
            font=("", 15, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        # Giriş Kaynağı Seçimi
        source_frame = ttk.LabelFrame(parent, text="Giriş Kaynağı Türü", padding=8)
        source_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        sources = [
            ("🌐 YouTube (URL / Playlist)", InputSourceType.YOUTUBE.value),
            ("🎬 Yerel Tek Video Dosyası", InputSourceType.LOCAL_FILE.value),
            ("📁 Yerel Video Klasörü (Toplu)", InputSourceType.LOCAL_FOLDER.value),
        ]
        for col, (text, value) in enumerate(sources):
            ttk.Radiobutton(
                source_frame,
                text=text,
                value=value,
                variable=self.source_type,
                command=self._on_source_type_change,
            ).grid(row=0, column=col, padx=12, pady=3, sticky="w")

        # Giriş Yolu / URL
        self.input_label = ttk.Label(parent, text="YouTube bağlantısı:")
        self.input_label.grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=self.input_path).grid(
            row=2, column=1, sticky="ew", padx=(6, 6), pady=4
        )
        self.browse_button = ttk.Button(
            parent, text="Gözat...", command=self._browse_input, width=10
        )
        self.browse_button.grid(row=2, column=2, sticky="ew", pady=4)

        # Çıktı Klasörü
        ttk.Label(parent, text="Çıktı klasörü:").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=self.output_dir).grid(
            row=3, column=1, sticky="ew", padx=(6, 6), pady=4
        )
        ttk.Button(parent, text="Klasör Seç", command=self._choose_output, width=10).grid(
            row=3, column=2, sticky="ew", pady=4
        )

        # Çıktı Formatları (PNG, PDF, PPTX)
        formats_box = ttk.LabelFrame(parent, text="Üretilecek Çıktı Formatları", padding=8)
        formats_box.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(4, 6))

        ttk.Checkbutton(
            formats_box, text="🖼️  PNG Görselleri (png/)", variable=self.export_png
        ).grid(row=0, column=0, padx=(10, 20), pady=2, sticky="w")

        ttk.Checkbutton(
            formats_box, text="📄  PDF Belgesi (.pdf)", variable=self.export_pdf
        ).grid(row=0, column=1, padx=(0, 20), pady=2, sticky="w")

        ttk.Checkbutton(
            formats_box, text="📊  PowerPoint (.pptx)", variable=self.export_pptx
        ).grid(row=0, column=2, padx=(0, 10), pady=2, sticky="w")

        # Temel Seçenekler Grubu (ROI ve Kalite)
        options_frame = ttk.Frame(parent)
        options_frame.grid(row=5, column=0, columnspan=3, sticky="ew", pady=6)
        options_frame.columnconfigure(1, weight=1)
        options_frame.columnconfigure(3, weight=1)

        ttk.Label(options_frame, text="Sunum alanı (ROI):").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=3
        )
        ttk.Combobox(
            options_frame,
            textvariable=self.roi_mode_label,
            values=list(ROI_MODE_CHOICES.keys()),
            state="readonly",
        ).grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=3)

        self.quality_label = ttk.Label(options_frame, text="YouTube kalitesi:")
        self.quality_label.grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        self.quality_combo = ttk.Combobox(
            options_frame,
            textvariable=self.video_quality,
            values=list(QUALITY_CHOICES.keys()),
            state="readonly",
            width=22,
        )
        self.quality_combo.grid(row=0, column=3, sticky="ew", pady=3)

        # Aksiyon Butonları
        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=6, column=0, columnspan=3, sticky="ew", pady=6)
        btn_frame.columnconfigure(0, weight=3)
        btn_frame.columnconfigure(1, weight=1)

        self.start_button = ttk.Button(
            btn_frame,
            text="▶️  Slaytları Yakala ve Çıktıları Oluştur",
            command=self._start,
        )
        self.start_button.grid(row=0, column=0, sticky="ew", padx=(0, 8), ipady=4)

        self.stop_button = ttk.Button(
            btn_frame,
            text="⏹️ Durdur",
            command=self._stop,
            state="disabled",
        )
        self.stop_button.grid(row=0, column=1, sticky="ew", ipady=4)

        # Log Başlığı & Bilgi
        ttk.Label(parent, text="İşlem Günlüğü ve Durum:", font=("", 10, "bold")).grid(
            row=8, column=0, columnspan=3, sticky="w", pady=(8, 4)
        )

        # Log Alanı
        log_frame = ttk.Frame(parent)
        log_frame.grid(row=9, column=0, columnspan=3, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_box = tk.Text(log_frame, height=11, wrap="word", state="disabled")
        self.log_box.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_box.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_box.configure(yscrollcommand=scrollbar.set)

    def _build_settings_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.columnconfigure(3, weight=1)

        ttk.Label(
            parent,
            text="Algılama ve Karşılaştırma Hassasiyeti",
            font=("", 13, "bold"),
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        fields = [
            ("Örnekleme aralığı (sn):", self.sample_interval, 1, 0, "Videonun kaç saniyede bir taranacağını belirler (Örn: 0.30)"),
            ("Genel slayt değişim eşiği (%):", self.new_slide_threshold, 1, 2, "Tüm karedeki piksel farkı bu oranı aşarsa yeni slayt sayılır"),
            ("Yerel grid değişim eşiği (%):", self.local_change_threshold, 2, 0, "Küçük soru/cevap değişimlerini yakalamak için 4x4 ızgara eşiği"),
            ("Sabit kare fark toleransı (%):", self.stable_threshold, 2, 2, "Hareketsiz kareleri tespit etmek için kabul edilen piksel farkı"),
            ("Gerekli sabit kalma süresi (sn):", self.stable_seconds, 3, 0, "Slaytın net ve sabit sayılması için geçmesi gereken süre"),
            ("Birebir kopya eleme eşiği (%):", self.duplicate_threshold, 3, 2, "Aynı slaytın tekrar kaydedilmesini önleyen yakınlık eşiği"),
        ]

        for label_text, var, row, col, _hint in fields:
            ttk.Label(parent, text=label_text).grid(
                row=row, column=col, sticky="w", padx=(0, 8), pady=8
            )
            ttk.Entry(parent, textvariable=var, width=14).grid(
                row=row, column=col + 1, sticky="ew", padx=(0, 16), pady=8
            )

        # Bilgilendirme Kutusu
        info_box = ttk.LabelFrame(parent, text="💡 Algılama Mantığı ve Kurallar", padding=12)
        info_box.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(18, 12))

        info_text = (
            "• İlk Temiz Kare İlkesi: Eğitmenin yazı yazmaya başlamadan önceki ilk temiz ve sabit "
            "hali yakalanır.\n"
            "• Tahta Kalemi Maskeleme: Karşılaştırmada parlak renkli kalem darbeleri filtrelenir; "
            "kaydedilen PNG orijinal ve tam kalitededir.\n"
            "• Soru Şablonu Koruma: Benzer tasarımlı farklı sorular ORB benzerliğiyle ezilmez; "
            "piksel tabanlı güvenli fark kullanılır."
        )
        ttk.Label(info_box, text=info_text, justify="left", wraplength=760).pack(fill="x")

        # Sıfırlama Butonu
        ttk.Button(
            parent,
            text="🔄 Varsayılan Algılama Değerlerine Sıfırla",
            command=self._reset_settings,
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=10)

    def _on_source_type_change(self) -> None:
        st = self.source_type.get()
        if st == InputSourceType.YOUTUBE.value:
            self.input_label.configure(text="YouTube bağlantısı:")
            self.quality_combo.configure(state="readonly")
        elif st == InputSourceType.LOCAL_FILE.value:
            self.input_label.configure(text="Yerel video dosyası:")
            self.quality_combo.configure(state="disabled")
        else:
            self.input_label.configure(text="Yerel video klasörü:")
            self.quality_combo.configure(state="disabled")

    def _browse_input(self) -> None:
        st = self.source_type.get()
        if st == InputSourceType.LOCAL_FILE.value:
            chosen = filedialog.askopenfilename(
                title="Video Dosyası Seçin",
                filetypes=[
                    ("Video Dosyaları", "*.mp4;*.mkv;*.mov;*.webm;*.avi;*.m4v"),
                    ("Tüm Dosyalar", "*.*"),
                ],
            )
            if chosen:
                self.input_path.set(chosen)
        elif st == InputSourceType.LOCAL_FOLDER.value:
            chosen = filedialog.askdirectory(title="Video Klasörü Seçin")
            if chosen:
                self.input_path.set(chosen)
        else:
            # YouTube modunda panodan yapıştırma kolaylığı
            try:
                clipboard_text = self.root.clipboard_get().strip()
                if "youtube.com" in clipboard_text or "youtu.be" in clipboard_text:
                    self.input_path.set(clipboard_text)
                    self._log(f"Panodaki YouTube bağlantısı yapıştırıldı: {clipboard_text}")
                else:
                    messagebox.showinfo(
                        "YouTube Modu",
                        "YouTube video veya oynatma listesi (playlist) linkini metin kutusuna yapıştırın.",
                    )
            except Exception:
                messagebox.showinfo(
                    "YouTube Modu",
                    "YouTube video veya oynatma listesi (playlist) linkini metin kutusuna yapıştırın.",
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
        messagebox.showinfo("Bilgi", "Algılama ayarları önerilen varsayılan değerlere sıfırlandı.")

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
            export_png=self.export_png.get(),
            export_pdf=self.export_pdf.get(),
            export_pptx=self.export_pptx.get(),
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
            "Durdurma istendi. Mevcut işlem güvenli noktada kesilecek; "
            "tamamlanmış çıktılar korunacak."
        )

    def _start(self) -> None:
        input_val = self.input_path.get().strip()
        if not input_val:
            messagebox.showerror(
                "Eksik bilgi", "Lütfen bir YouTube bağlantısı veya yerel video/klasör yolu girin."
            )
            return

        if not (self.export_png.get() or self.export_pdf.get() or self.export_pptx.get()):
            messagebox.showerror(
                "Format seçimi", "Lütfen en az bir çıktı formatı (PNG, PDF veya PowerPoint) seçin."
            )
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

        roi_mode = ROI_MODE_CHOICES.get(
            self.roi_mode_label.get(),
            RoiMode.FIRST_VIDEO_ONLY,
        )
        source_type = InputSourceType(self.source_type.get())

        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._log("=" * 60)
        self._log("İşlem başlatıldı.")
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
                (output_root / "slayt_hata_logu.txt").write_text(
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

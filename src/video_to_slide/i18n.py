from __future__ import annotations

from typing import Any

TRANSLATIONS: dict[str, dict[str, str]] = {
    "tr": {
        "app_title": "Video to Slide Slayt Yakalayıcı v{version}",
        "header_title": "Video to Slide Otomatik Slayt ve Not Çıkarıcı",
        "tab_main": "🎬 İşlem Merkezi",
        "tab_settings": "⚙️ Gelişmiş Ayarlar",
        "source_group": "Giriş Kaynağı Türü",
        "source_youtube": "🌐 YouTube (URL / Playlist)",
        "source_file": "🎬 Tekil Video Dosyası",
        "source_folder": "📁 Video Klasörü (Toplu)",
        "label_youtube": "YouTube linki:",
        "label_file": "Video dosyası:",
        "label_folder": "Video klasörü:",
        "label_output": "Çıktı klasörü:",
        "formats_group": "Üretilecek Çıktı Formatları",
        "format_png": "🖼 PNG Görselleri (png/)",
        "format_pdf": "📄 PDF Belgesi (.pdf)",
        "format_pptx": "📊 PowerPoint (.pptx)",
        "label_roi": "Sunum alanı:",
        "label_quality": "Kalite:",
        "roi_first": "İlk videoda bir kez seç (Önerilen)",
        "roi_every": "Her videoda ayrı seç",
        "roi_full": "Seçim yapma (Tam ekran)",
        "quality_highest": "En Yüksek Kalite",
        "quality_1080": "1080p",
        "quality_720": "720p",
        "quality_480": "480p",
        "quality_360": "360p",
        "btn_browse": "Gözat...",
        "btn_choose_folder": "Klasör Seç",
        "btn_start": "▶ Slaytları Yakala ve Çıktıları Oluştur",
        "btn_stop": "⏹ Durdur",
        "log_title": "İşlem Günlüğü ve Durum:",
        "settings_title": "Algılama ve Karşılaştırma Hassasiyeti",
        "lbl_sample_interval": "Örnekleme aralığı (sn):",
        "lbl_new_slide": "Genel slayt değişim eşiği (%):",
        "lbl_local_change": "Yerel grid değişim eşiği (%):",
        "lbl_stable_diff": "Sabit kare fark toleransı (%):",
        "lbl_stable_sec": "Gerekli sabit kalma süresi (sn):",
        "lbl_duplicate": "Birebir kopya eleme eşiği (%):",
        "info_title": "💡 Algılama Mantığı ve Kurallar",
        "info_text": (
            "• İlk Temiz Kare İlkesi: Eğitmenin yazı yazmaya başlamadan önceki ilk temiz ve sabit hali yakalanır.\n"
            "• Tahta Kalemi Maskeleme: Karşılaştırmada parlak renkli kalem darbeleri filtrelenir; kaydedilen PNG orijinal ve tam kalitededir.\n"
            "• Soru Şablonu Koruma: Benzer tasarımlı farklı sorular piksel bazında ayrı ayrı korunur."
        ),
        "btn_reset": "🔄 Varsayılan Algılama Değerlerine Sıfırla",
        "author_title": "👤 Geliştirici & Proje Bilgisi",
        "author_text": "Geliştirici: Muhammet Işık (@muisik)\nGitHub: https://github.com/muisik/video-to-slide\nLisans: MIT License • Sürüm: v1.0.1",
        "msg_reset_done": "Algılama ayarları önerilen varsayılan değerlere sıfırlandı.",


        "msg_missing_input": "Lütfen bir YouTube bağlantısı veya yerel video/klasör yolu girin.",
        "msg_missing_format": "Lütfen en az bir çıktı formatı (PNG, PDF veya PowerPoint) seçin.",
        "msg_info": "Bilgi",
        "msg_error": "Hata",
        "msg_completed": "İşlem Tamamlandı",
        "msg_stopped": "İşlem Durduruldu",
        "msg_processed": "Yeni işlenen: {processed}\nZaten hazır: {skipped}\nHatalı: {failures}",
        "log_started": "İşlem başlatıldı.",
        "log_stopping": "Durdurma istendi. Tamamlanmış çıktılar korunacak...",
        "lang_switch": "Dil: ",
    },
    "en": {
        "app_title": "Video to Slide Slide Capture v{version}",
        "header_title": "Video to Slide Automatic Slide & Note Extractor",
        "tab_main": "🎬 Processing Hub",
        "tab_settings": "⚙️ Advanced Settings",
        "source_group": "Input Source Type",
        "source_youtube": "🌐 YouTube (URL / Playlist)",
        "source_file": "🎬 Single Video File",
        "source_folder": "📁 Video Folder (Batch)",
        "label_youtube": "YouTube link:",
        "label_file": "Video file:",
        "label_folder": "Video folder:",
        "label_output": "Output folder:",
        "formats_group": "Output Formats to Generate",
        "format_png": "🖼 PNG Images (png/)",
        "format_pdf": "📄 PDF Document (.pdf)",
        "format_pptx": "📊 PowerPoint (.pptx)",
        "label_roi": "Presentation area:",
        "label_quality": "Quality:",
        "roi_first": "Select once on first video (Recommended)",
        "roi_every": "Select on every video",
        "roi_full": "No selection (Full frame)",
        "quality_highest": "Highest Quality",
        "quality_1080": "1080p",
        "quality_720": "720p",
        "quality_480": "480p",
        "quality_360": "360p",
        "btn_browse": "Browse...",
        "btn_choose_folder": "Select Folder",
        "btn_start": "▶ Capture Slides & Generate Outputs",
        "btn_stop": "⏹ Stop",
        "log_title": "Process Log & Status:",
        "settings_title": "Detection and Comparison Sensitivity",
        "lbl_sample_interval": "Sampling interval (sec):",
        "lbl_new_slide": "Global slide change threshold (%):",
        "lbl_local_change": "Local grid change threshold (%):",
        "lbl_stable_diff": "Stable frame difference tolerance (%):",
        "lbl_stable_sec": "Required stable duration (sec):",
        "lbl_duplicate": "Exact duplicate rejection threshold (%):",
        "info_title": "💡 Detection Logic & Rules",
        "info_text": (
            "• First Clean Frame: Captures the stable slide before handwritten annotations appear.\n"
            "• Marker Masking: Thin bright colored whiteboard strokes are ignored in comparisons; saved PNG is untouched.\n"
            "• Template Preservation: Pixel-based difference preserves questions with similar templates."
        ),
        "btn_reset": "🔄 Reset to Default Detection Settings",
        "author_title": "👤 Author & Project Info",
        "author_text": "Developer: Muhammet Işık (@muisik)\nGitHub: https://github.com/muisik/video-to-slide\nLicense: MIT License • Version: v1.0.1",

        "msg_reset_done": "Detection settings have been reset to recommended defaults.",

        "msg_missing_input": "Please provide a YouTube URL or a local video/folder path.",
        "msg_missing_format": "Please select at least one output format (PNG, PDF, or PowerPoint).",
        "msg_info": "Information",
        "msg_error": "Error",
        "msg_completed": "Process Completed",
        "msg_stopped": "Process Stopped",
        "msg_processed": "Processed: {processed}\nSkipped (ready): {skipped}\nFailed: {failures}",
        "log_started": "Process started.",
        "log_stopping": "Stop requested. Completed outputs are preserved...",
        "lang_switch": "Language: ",
    },
}


def t(key: str, lang: str = "tr", **kwargs: Any) -> str:
    text = TRANSLATIONS.get(lang, TRANSLATIONS["tr"]).get(key, key)
    if kwargs:
        text = text.format(**kwargs)
    return text

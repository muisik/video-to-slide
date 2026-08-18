# Video to Slide — Slayt Yakalayıcı (YouTube & Yerel Video)

![Video to Slide Banner](docs/images/banner.jpg)

[🇬🇧 English Documentation](README.md) • [🇹🇷 Türkçe Dokümantasyon](README.tr.md)

YouTube videolarını, oynatma listelerini veya bilgisayarınızdaki yerel video dosyalarını/klasörlerini işler; sunum alanındaki ilk temiz ve sabit slayt karelerini yakalar, ardından yüksek kaliteli PNG görselleri, PDF belgesi ve düzenlenebilir PowerPoint (.pptx) sunumu üretir.

---

## 📸 Ekran Görüntüleri

### 🎬 İşlem Merkezi (Processing Hub)
![İşlem Merkezi](docs/images/app_main_tab.png)

### ⚙️ Gelişmiş Algılama Ayarları (Advanced Settings)
![Gelişmiş Algılama Ayarları](docs/images/app_settings_tab.png)

---

## 🚀 Öne Çıkan Özellikler

- **Çoklu Giriş Desteği:**
  - 🌐 **YouTube URL & Playlist:** Tekil video veya oynatma listesi linklerini otomatik çözümler.
  - 🎬 **Yerel Video Dosyası:** Bilgisayarınızdaki tekil `.mp4`, `.mkv`, `.mov`, `.webm`, `.avi` videoları işler.
  - 📁 **Yerel Video Klasörü:** Seçilen bir klasördeki tüm videoları toplu olarak sırayla dönüştürür.
- **Çift Dil Desteği:** Tek tıkla Türkçe 🇹🇷 ve İngilizce 🇺🇸 bayrak butonlarıyla anında dil geçişi.
- **Seçilebilir Çıktı Formatları:** PNG görselleri, PDF ve PowerPoint (.pptx) çıktılarından istenenleri seçebilme.
- **Modern & Sekmeli Arayüz:** İşlem merkezi ve gelişmiş algılama ayarları ayrı sekmelerde toplanmıştır.
- **Esnek Sunum Alanı (ROI) Seçim Modları:**
  - *İlk videoda bir kez seç (Önerilen)*
  - *Her videoda ayrı seç*
  - *Seçim yapma (Tam ekran)*
- **İlk Temiz Kare Yakalama:** Eğitmenin üzerine yazı yazmadığı ilk sabit ve net an kaydedilir.
- **Tahta Kalemi Filtresi:** Karşılaştırma aşamasında renkli kalem izleri filtrelenir; kaydedilen PNG orijinal ve tam kalitededir.
- **Akıllı Soru & Şablon Koruma:** Benzer tasarımlı farklı sorular ORB gibi yaklaşımlarla elenmez; aynı-konum piksel farkı ile tüm sorular korunur.
- **Çoklu Platform:** Windows (`.exe`), Linux (`binary`) ve macOS (`binary`) desteği.

---

## 🏗️ Mimari Yapı

```text
src/video_to_slide/
├── models.py      # Veri modelleri, ROI modları, giriş tipleri ve ayarlar
├── i18n.py        # Çoklu dil (TR / EN) çeviri altyapısı
├── youtube.py     # yt-dlp, yerel dosya/klasör çözümleme, kalite ve önbellek
├── imaging.py     # Renk temizleme ve piksel farkı algoritmaları
├── detector.py    # İlk temiz kare durum makinesi
├── roi.py         # Etkileşimli sunum alanı seçimi ve kalıcılık
├── exporters.py   # PNG koleksiyonundan PDF ve PPTX üretimi
├── pipeline.py    # Oynatma listesi, yerel kuyruk ve indirme orkestrasyonu
├── gui.py         # Sekmeli Tkinter kullanıcı arayüzü
└── main.py        # CLI giriş noktası ve --self-test doğrulaması
```

---

## 💻 Kullanım

### Hazır Paketler (GitHub Releases)

1. [Releases](https://github.com/muisik/video-to-slide/releases) sayfasından işletim sisteminize uygun dosyayı indirin:
   - **Windows:** `video-to-slide-windows-x64.exe`
   - **Linux:** `video-to-slide-linux-x64`
   - **macOS:** `video-to-slide-macos-x64`
2. Programı çalıştırın (Python kurulumu gerektirmez).
3. Giriş türünü seçin (YouTube, Yerel Video veya Video Klasörü).
4. Çıktı klasörünü, çıktı formatlarını ve ROI modunu belirleyin.
5. **"Slaytları Yakala"** butonuna basarak işlemi başlatın.

---

## 🛠️ Kaynaktan Çalıştırma ve Geliştirme

```bash
# Sanal ortam oluşturma ve etkinleştirme
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# Bağımlılıkları yükleme
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

# Testleri çalıştırma
python -m pytest

# Uygulamayı başlatma
python -m video_to_slide
```

### Taşınabilir Binary Derleme

```bash
python build.py
```

Çıktı `dist/` klasöründe işletim sisteminize göre oluşturulur (`video-to-slide.exe` veya `video-to-slide`).

---

## 👤 Geliştirici & Lisans

- **Geliştirici:** Muhammet Işık ([@muisik](https://github.com/muisik))
- **Lisans:** Bu proje MIT lisansı ile lisanslanmıştır. Dağıtılan paketler `THIRD_PARTY_NOTICES.md` ve `THIRD_PARTY_LICENSES.txt` içerisinde belirtilen açık kaynaklı kütüphaneleri içerir.

# YouTube Slayt Yakalayıcı

YouTube videosu veya oynatma listesini indirir; sunum alanındaki ilk temiz ve
sabit slayt karelerini PNG olarak çıkarır, ardından PDF ve düzenlenebilir
PowerPoint dosyası üretir.

## Temel davranış

- Tek video ve oynatma listesi desteği.
- 1080p tercih edilir; yoksa 720p, 480p ve mevcut en iyi kaliteye iner.
- İlk videoda sunum alanı bir kez seçilir ve playlist boyunca korunur.
- İlk sabit, notsuz kare kaydedilir.
- Karşılaştırma kopyasında parlak kırmızı, mavi, mor, yeşil ve turuncu tahta
  kalemi izleri temizlenir; kaydedilen PNG orijinal görüntüdür.
- Aynı koordinatlardaki pikseller karşılaştırılır.
- Genel değişim eşiği varsayılan olarak `%8`dir; küçük bir soru alanındaki yoğun
  değişiklikler ayrıca yerel 4×4 bölge kontrolüyle yakalanır.
- ORB veya “aynı şablona benziyor” yaklaşımı kullanılmaz. Yalnızca piksel olarak
  neredeyse birebir aynı slayt tekrar kabul edilir.
- Örnekleme aralığı varsayılan olarak `0,30 saniye`dir.
- Slayt taraması sürerken sıradaki videolar tek indirme işçisiyle arka planda
  indirilir.
- 403 ve geçici ağ hatalarında bağlantı yeniden çıkarılarak kontrollü tekrar
  denenir.
- Durdurma düğmesi yarım PNG taramasını temizler; tamamlanan işler ve kaynak
  videolar korunur.


## Mimari

```text
src/youtube_slide_capture/
├── youtube.py     # yt-dlp, kalite, kimlik, önbellek ve 403 tekrarları
├── imaging.py     # renk temizleme ve aynı-konum piksel farkları
├── detector.py    # ilk temiz kare durum makinesi
├── roi.py         # sunum alanı seçimi
├── exporters.py   # PDF/PPTX ve tamamlanma işaretleri
├── pipeline.py    # playlist ve arka plan indirme orkestrasyonu
├── gui.py         # Tkinter arayüzü
└── main.py        # giriş noktası ve paket self-test
```

## Windows kullanımı

1. GitHub sayfasındaki **Releases** bölümünü açın.
2. `youtube-slide-capture.exe` dosyasını indirin.
3. EXE'yi çalıştırın. Python, BAT veya kurulum yöneticisi gerekmez.
4. YouTube bağlantısını ve çıktı klasörünü seçin.
5. İlk videoda sunum alanını fareyle işaretleyip `Enter` tuşuna basın.

Her video klasöründe şunlar birlikte tutulur:

```text
video/
png/
Ders Başlığı.pdf
Ders Başlığı.pptx
.tamamlandi.json
```

## Kaynaktan geliştirme

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python -m pytest
python -m youtube_slide_capture
```

Windows EXE derlemesi:

```bash
python build.py
```

Çıktı: `dist/youtube-slide-capture.exe`

## GitHub Release akışı

- `main` ve pull request gönderimleri testleri çalıştırır.
- `v*` biçimindeki bir Git etiketi Windows derlemesini başlatır.
- Paketlenmiş EXE `--self-test` ile doğrulanır.
- EXE, SHA-256 ve derleme ortamından üretilen üçüncü taraf lisans dökümü aynı
  GitHub Release'e yüklenir.
- `workflow_dispatch` etiketsiz deneme derlemesi üretir ve Actions artifact'i
  olarak saklar.

İlk yayın örneği:

```bash
git tag v0.1.0
git push origin v0.1.0
```

## Sınırlamalar

- Özel veya silinmiş YouTube videolarına erişim sağlamaz.
- YouTube tarafındaki değişiklikler nedeniyle yt-dlp'nin güncel tutulması gerekir.
- Siyah kalem notları renk temizleme filtresinden geçmez.
- Slaydın kendi parlak ve ince renkli metinleri karşılaştırma kopyasında tahta
  kalemi sanılabilir; orijinal PNG bundan etkilenmez.
- Windows EXE, GitHub'ın `windows-latest` koşucusunda üretilir; Linux üzerinde
  Windows EXE derlenmez.

## Lisans

Kaynak kod MIT © 2026 Muhammet Işık. Windows paketi üçüncü taraf bileşenler
içerir; her Release ile yayımlanan `THIRD_PARTY_LICENSES.txt` ve
`THIRD_PARTY_NOTICES.md` dosyalarına bakın.

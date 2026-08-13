from __future__ import annotations

import json
import re
import shutil
import threading
from pathlib import Path
from typing import Callable, Optional

import cv2
try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None

from .models import InputSourceType, VIDEO_EXTENSIONS, VideoItem
from .runtime import OperationCancelled, raise_if_cancelled, wait_with_cancel





def _youtube_dl(options: dict):
    try:
        from yt_dlp import YoutubeDL
    except ImportError as exc:
        raise RuntimeError(
            "yt-dlp kurulmamış. Kaynak kurulumunda proje bağımlılıklarını yükleyin."
        ) from exc
    return YoutubeDL(options)

def safe_filename(text: str, max_length: int = 110) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", text)
    text = re.sub(r"\s+", " ", text).strip(" ._")
    return (text[:max_length].rstrip() or "video")

def video_watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"

def detected_js_runtimes() -> dict[str, dict[str, str]]:
    """Bilgisayarda mevcut yt-dlp uyumlu JavaScript çalışma ortamlarını bulur."""
    runtimes: dict[str, dict[str, str]] = {}
    candidates = (
        ("deno", ("deno", "deno.exe")),
        ("node", ("node", "node.exe")),
        ("quickjs", ("qjs", "qjs.exe")),
    )
    for runtime_name, executable_names in candidates:
        for executable_name in executable_names:
            path = shutil.which(executable_name)
            if path:
                runtimes[runtime_name] = {"path": path}
                break
    return runtimes

def transient_download_error(error: BaseException) -> bool:
    message = str(error).lower()
    transient_tokens = (
        "http error 403",
        "403: forbidden",
        "http error 429",
        "too many requests",
        "unable to download video data",
        "timed out",
        "timeout",
        "connection reset",
        "connection aborted",
        "remote end closed",
        "temporary failure",
        "network is unreachable",
        "fragment",
    )
    return any(token in message for token in transient_tokens)

def build_conservative_format(
    max_height: int,
    ffmpeg_available: bool,
) -> str:
    """403 sonrası mümkünse tek-parça/alternatif akışı önceleyen yedek seçim."""
    if ffmpeg_available:
        return (
            f"best[height<={max_height}][ext=mp4]/"
            f"best[height<={max_height}]/"
            f"bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}]+bestaudio/best"
        )
    return (
        f"best[height<={max_height}][ext=mp4]/"
        f"best[height<={max_height}]/"
        f"bestvideo[height<={max_height}][ext=mp4]/"
        f"bestvideo[height<={max_height}]/best"
    )

def resolve_video_items(
    url: str,
    log: Callable[[str], None],
) -> tuple[list[VideoItem], str, bool]:
    """Tek video veya playlist linkini, indirilecek video listesine dönüştürür."""
    log("Bağlantı okunuyor...")
    options = {
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "extractor_retries": 5,
        "sleep_interval_requests": 0.75,
        "retry_sleep_functions": {
            "extractor": lambda attempt: min(2.0 * (attempt + 1), 8.0),
            "http": lambda attempt: min(2.0 ** attempt, 10.0),
        },
    }
    js_runtimes = detected_js_runtimes()
    if js_runtimes:
        options["js_runtimes"] = js_runtimes

    with _youtube_dl(options) as ydl:
        info = ydl.extract_info(url, download=False)

    if not info:
        raise RuntimeError("YouTube bağlantısı okunamadı.")

    entries = info.get("entries")
    if entries is not None:
        playlist_title = info.get("title") or "YouTube Oynatma Listesi"
        items: list[VideoItem] = []
        seen_video_ids: set[str] = set()
        duplicate_count = 0

        for fallback_index, entry in enumerate(entries, start=1):
            if not entry:
                continue

            video_id = str(entry.get("id") or "").strip()
            if not video_id:
                continue

            # Playlist kayıtlarındaki webpage_url/url alanları bazı liste türlerinde
            # aynı bağlantıyı tekrar edebiliyor. Tek güvenilir kaynak video kimliğidir.
            if video_id in seen_video_ids:
                duplicate_count += 1
                continue
            seen_video_ids.add(video_id)

            title = entry.get("title") or f"Video {fallback_index}"
            item_url = video_watch_url(video_id)

            try:
                playlist_index = int(entry.get("playlist_index") or fallback_index)
            except (TypeError, ValueError):
                playlist_index = fallback_index

            items.append(
                VideoItem(
                    video_id=video_id,
                    title=title,
                    url=item_url,
                    index=playlist_index,
                )
            )

        if duplicate_count:
            log(
                f"Oynatma listesindeki {duplicate_count} tekrar kayıt "
                "video kimliğine göre atlandı."
            )

        if not items:
            raise RuntimeError("Oynatma listesinde işlenebilir video bulunamadı.")
        items.sort(key=lambda item: item.index)
        log(f"Oynatma listesi bulundu: {len(items)} video.")
        return items, playlist_title, True

    video_id = str(info.get("id") or "").strip()
    if not video_id:
        raise RuntimeError("Video kimliği alınamadı.")
    title = info.get("title") or "video"
    webpage_url = info.get("webpage_url") or url
    return [VideoItem(video_id=video_id, title=title, url=webpage_url, index=1)], title, False


def resolve_input_source(
    path_or_url: str,
    source_type: InputSourceType = InputSourceType.YOUTUBE,
    log: Optional[Callable[[str], None]] = None,
) -> tuple[list[VideoItem], str, bool]:
    """Giriş kaynağını (YouTube URL, Yerel Video veya Yerel Klasör) VideoItem listesine dönüştürür."""
    _log = log or (lambda msg: None)
    raw_input = path_or_url.strip().strip('"').strip("'")
    if not raw_input:
        raise ValueError("Giriş bağlantısı veya dosya/klasör yolu belirtilmedi.")

    candidate_path = Path(raw_input)

    # Açık seçim veya dosya varlığı kontrolü
    if source_type == InputSourceType.LOCAL_FILE or (
        source_type == InputSourceType.YOUTUBE
        and candidate_path.is_file()
        and candidate_path.suffix.lower() in VIDEO_EXTENSIONS
    ):
        if not candidate_path.exists() or not candidate_path.is_file():
            raise FileNotFoundError(f"Video dosyası bulunamadı: {candidate_path}")
        if candidate_path.suffix.lower() not in VIDEO_EXTENSIONS:
            raise ValueError(
                f"Desteklenmeyen video formatı: {candidate_path.suffix}. "
                f"Desteklenenler: {', '.join(sorted(VIDEO_EXTENSIONS))}"
            )
        title = candidate_path.stem
        video_id = f"local_{abs(hash(str(candidate_path.resolve()))) % 100000000:08d}"
        _log(f"Yerel video seçildi: {candidate_path.name}")
        item = VideoItem(
            video_id=video_id,
            title=title,
            url=str(candidate_path),
            index=1,
            local_path=candidate_path.resolve(),
        )
        return [item], title, False

    elif source_type == InputSourceType.LOCAL_FOLDER or (
        source_type == InputSourceType.YOUTUBE
        and candidate_path.is_dir()
    ):
        if not candidate_path.exists() or not candidate_path.is_dir():
            raise NotADirectoryError(f"Klasör bulunamadı: {candidate_path}")

        files = list_video_files(candidate_path, recursive=False)
        files.sort(key=lambda p: p.name.lower())
        if not files:
            raise RuntimeError(
                f"Seçilen klasörde desteklenen video dosyası bulunamadı: {candidate_path}"
            )

        items = []
        for i, file_path in enumerate(files, start=1):
            title = file_path.stem
            video_id = f"local_{i:03d}_{abs(hash(str(file_path.resolve()))) % 1000000:06d}"
            items.append(
                VideoItem(
                    video_id=video_id,
                    title=title,
                    url=str(file_path),
                    index=i,
                    local_path=file_path.resolve(),
                )
            )
        collection_title = candidate_path.name or "Yerel Video Koleksiyonu"
        _log(f"Yerel klasör tarandı: {len(items)} video bulundu.")
        return items, collection_title, True

    else:
        return resolve_video_items(raw_input, _log)


def video_id_from_filename(path: Path) -> Optional[str]:
    """Dosya adındaki YouTube kimliğini yalnızca kesin biçimlerden çıkarır."""
    stem = path.stem

    if stem.startswith("video_"):
        candidate = stem[len("video_") :].strip()
        return candidate or None

    match = re.search(r"\[([A-Za-z0-9_-]{6,})\]$", stem)
    return match.group(1) if match else None

def list_video_files(directory: Path, recursive: bool = False) -> list[Path]:
    if not directory.exists() or not directory.is_dir():
        return []

    try:
        iterator = directory.rglob("*") if recursive else directory.iterdir()
        return [
            path
            for path in iterator
            if path.is_file()
            and path.suffix.lower() in VIDEO_EXTENSIONS
            and not path.name.lower().endswith(".part")
        ]
    except OSError:
        return []

def find_video_file(
    video_id: str,
    directories: list[Path],
    recursive: bool = False,
) -> Optional[Path]:
    """
    Videoyu gerçek YouTube kimliğiyle bulur.

    pathlib.glob içindeki [abc] bir karakter kümesidir. Önceki sürümde
    bu nedenle farklı videolar yanlışlıkla eşleşebiliyordu.
    """
    valid: list[Path] = []

    for directory in directories:
        for path in list_video_files(directory, recursive=recursive):
            if video_id_from_filename(path) == video_id:
                valid.append(path)

    if not valid:
        return None

    return max(valid, key=lambda path: path.stat().st_size)

def find_existing_project_dir(
    collection_root: Path,
    video_id: str,
) -> Optional[Path]:
    """Başlık değişse bile aynı video kimliğine ait eski proje klasörünü bulur."""
    if not collection_root.exists():
        return None

    suffix = f"[{video_id}]"
    try:
        matches = [
            child
            for child in collection_root.iterdir()
            if child.is_dir() and child.name.rstrip().endswith(suffix)
        ]
    except OSError:
        return None

    if not matches:
        return None

    def project_score(folder: Path) -> tuple[int, int]:
        png_count = (
            len(list((folder / "png").glob("*.png")))
            if (folder / "png").exists()
            else 0
        )
        try:
            size = sum(
                file.stat().st_size
                for file in folder.rglob("*")
                if file.is_file()
            )
        except OSError:
            size = 0
        return png_count, size

    return max(matches, key=project_score)

def unique_quarantine_path(project_dir: Path) -> Path:
    candidate = project_dir.with_name(project_dir.name + " - ESKI HATALI")
    counter = 2
    while candidate.exists():
        candidate = project_dir.with_name(
            project_dir.name + f" - ESKI HATALI {counter}"
        )
        counter += 1
    return candidate

def quarantine_mismatched_project(
    project_dir: Path,
    item: VideoItem,
    log: Callable[[str], None],
) -> Path:
    """
    Önceki hatalı sürüm başka bir videoyu bu kimliğin klasörüne koyduysa
    yanlış çıktıları silmeden kenara alır ve temiz klasör açar.
    """
    video_dir = project_dir / "video"
    videos = list_video_files(video_dir, recursive=False)
    if not videos:
        return project_dir

    if any(video_id_from_filename(path) == item.video_id for path in videos):
        return project_dir

    recognized_foreign = [
        path for path in videos if video_id_from_filename(path) is not None
    ]
    if not recognized_foreign:
        return project_dir

    quarantine = unique_quarantine_path(project_dir)
    project_dir.rename(quarantine)
    project_dir.mkdir(parents=True, exist_ok=True)
    log(
        "Önceki sürümün yanlış videolu klasörü korumaya alındı: "
        f"{quarantine.name}"
    )
    return project_dir

def copy_legacy_video_to_project(
    item: VideoItem,
    project_dir: Path,
    legacy_cache_dir: Path,
    output_root: Path,
    log: Callable[[str], None],
) -> Optional[Path]:
    """Önceki sürümün önbelleğindeki videoyu ders klasörüne taşımadan kopyalar."""
    video_dir = project_dir / "video"
    video_dir.mkdir(parents=True, exist_ok=True)

    existing = find_video_file(
        item.video_id,
        [video_dir],
        recursive=False,
    )
    if existing is not None:
        return existing

    legacy = find_video_file(
        item.video_id,
        [legacy_cache_dir, output_root],
        recursive=True,
    )
    if legacy is None:
        return None

    target = video_dir / f"video_{item.video_id}{legacy.suffix.lower()}"
    if legacy.resolve() != target.resolve() and not target.exists():
        shutil.copy2(legacy, target)
        log(
            "Daha önce indirilen doğru video kimliğine göre bulundu ve kullanıldı: "
            f"{target.name}"
        )
    return target if target.exists() else legacy

def video_dimensions(video_path: Path) -> tuple[int, int]:
    cap = cv2.VideoCapture(str(video_path))
    try:
        if not cap.isOpened():
            return 0, 0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        return width, height
    finally:
        cap.release()

def quality_marker_path(project_dir: Path) -> Path:
    return project_dir / "video" / ".kalite.json"

def read_quality_marker(project_dir: Path) -> dict:
    path = quality_marker_path(project_dir)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}

def write_quality_marker(
    project_dir: Path,
    item: VideoItem,
    requested_height: int,
    video_path: Path,
) -> None:
    width, height = video_dimensions(video_path)
    quality_marker_path(project_dir).write_text(
        json.dumps(
            {
                "video_id": item.video_id,
                "requested_max_height": requested_height,
                "actual_width": width,
                "actual_height": height,
                "file_name": video_path.name,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

def cached_video_meets_quality(
    project_dir: Path,
    item: VideoItem,
    video_path: Path,
    requested_height: int,
) -> bool:
    marker_data = read_quality_marker(project_dir)

    if (
        marker_data.get("video_id") == item.video_id
        and int(marker_data.get("requested_max_height") or 0) >= requested_height
    ):
        return True

    _, actual_height = video_dimensions(video_path)
    return actual_height >= requested_height

def cached_video_needs_quality_upgrade(
    project_dir: Path,
    item: VideoItem,
    requested_height: int,
) -> bool:
    video_dir = project_dir / "video"
    cached = find_video_file(item.video_id, [video_dir], recursive=False)
    if cached is None:
        return False
    return not cached_video_meets_quality(
        project_dir,
        item,
        cached,
        requested_height,
    )

def find_ffmpeg_executable() -> Optional[str]:
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    if imageio_ffmpeg is not None:
        try:
            candidate = imageio_ffmpeg.get_ffmpeg_exe()
            if candidate and Path(candidate).exists():
                return candidate
        except Exception:
            pass

    return None

def build_quality_format(
    max_height: int,
    ffmpeg_available: bool,
) -> str:
    if ffmpeg_available:
        return (
            f"bestvideo[height<={max_height}][ext=mp4][vcodec^=avc1]"
            f"+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}][ext=mp4]"
            f"+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}]+bestaudio/"
            f"best[height<={max_height}][ext=mp4]/"
            f"best[height<={max_height}]/best"
        )

    # Slayt yakalama için çözünürlük önceliklidir. ffmpeg yoksa YouTube'un
    # yüksek çözünürlüklü video akışı tek başına indirilir.
    return (
        f"bestvideo[height<={max_height}][ext=mp4][vcodec^=avc1]/"
        f"bestvideo[height<={max_height}][ext=mp4]/"
        f"best[height<={max_height}][ext=mp4]/"
        f"bestvideo[height<={max_height}]/"
        f"best[height<={max_height}]/best"
    )

def unique_low_quality_backup(video_path: Path) -> Path:
    width, height = video_dimensions(video_path)
    resolution = f"{width}x{height}" if width and height else "bilinmiyor"
    candidate = video_path.with_name(
        f"dusuk_kalite_yedek_{resolution}_{video_path.name}"
    )
    counter = 2
    while candidate.exists():
        candidate = video_path.with_name(
            f"dusuk_kalite_yedek_{resolution}_{counter}_{video_path.name}"
        )
        counter += 1
    return candidate

def clear_derived_outputs_for_quality_upgrade(project_dir: Path) -> None:
    slides_dir = project_dir / "png"
    if slides_dir.exists():
        shutil.rmtree(slides_dir)

    for pattern in ("*.pdf", "*.pptx"):
        for path in project_dir.glob(pattern):
            try:
                path.unlink()
            except OSError:
                pass

    completion_marker = project_dir / ".tamamlandi.json"
    if completion_marker.exists():
        try:
            completion_marker.unlink()
        except OSError:
            pass

def download_video_item(
    item: VideoItem,
    project_dir: Path,
    legacy_cache_dir: Path,
    output_root: Path,
    max_height: int,
    log: Callable[[str], None],
    stop_event: Optional[threading.Event] = None,
) -> tuple[Path, str, bool]:
    """Seçilen kaliteye kadar en iyi videoyu indirir ve yerelde saklar."""
    raise_if_cancelled(stop_event)

    if item.local_path is not None and item.local_path.exists():
        log(f"Yerel video dosyası doğrudan kullanılıyor: {item.local_path.name}")
        return item.local_path, item.title, False

    video_dir = project_dir / "video"
    video_dir.mkdir(parents=True, exist_ok=True)


    cached = copy_legacy_video_to_project(
        item=item,
        project_dir=project_dir,
        legacy_cache_dir=legacy_cache_dir,
        output_root=output_root,
        log=log,
    )

    quality_upgraded = False
    backup_path: Optional[Path] = None
    original_cached_path: Optional[Path] = None

    if cached is not None:
        width, height = video_dimensions(cached)
        if cached_video_meets_quality(
            project_dir,
            item,
            cached,
            max_height,
        ):
            log(
                f"İndirilmiş video kullanılıyor: {cached.name} "
                f"({width}x{height})"
            )
            return cached, item.title, False

        quality_upgraded = True
        original_cached_path = cached
        backup_path = unique_low_quality_backup(cached)
        cached.rename(backup_path)
        log(
            f"Mevcut video {width}x{height}; seçilen kalite için "
            "daha yüksek sürüm aranıyor."
        )

    ffmpeg_path = find_ffmpeg_executable()
    normal_format = build_quality_format(
        max_height=max_height,
        ffmpeg_available=ffmpeg_path is not None,
    )
    conservative_format = build_conservative_format(
        max_height=max_height,
        ffmpeg_available=ffmpeg_path is not None,
    )

    expected_url = video_watch_url(item.video_id)
    retry_delays = (0.0, 4.0, 10.0)
    last_error: Optional[BaseException] = None

    def restore_previous_video() -> None:
        if (
            backup_path is not None
            and backup_path.exists()
            and original_cached_path is not None
            and not original_cached_path.exists()
        ):
            backup_path.rename(original_cached_path)

    for attempt_index, retry_delay in enumerate(retry_delays, start=1):
        raise_if_cancelled(stop_event)

        if retry_delay:
            log(
                f"Geçici indirme hatası sonrası bağlantı yenilenecek; "
                f"{int(retry_delay)} saniye bekleniyor "
                f"({attempt_index}/{len(retry_delays)})."
            )
            wait_with_cancel(stop_event, retry_delay)

        # Son denemede farklı/tek-parça bir akışa geçerek format kaynaklı
        # rastgele 403 ihtimalini azalt.
        format_selector = (
            conservative_format
            if attempt_index == len(retry_delays)
            else normal_format
        )

        log(f"Video indiriliyor: {item.title}")
        log(
            f"Kalite tercihi: en fazla {max_height}p; "
            "yoksa aşağı kaliteye geçilir."
        )
        if attempt_index == len(retry_delays):
            log("Alternatif YouTube akışı deneniyor.")

        options = {
            "format": format_selector,
            "outtmpl": str(video_dir / f"video_{item.video_id}.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "overwrites": True,
            "continuedl": True,
            "retries": 10,
            "fragment_retries": 10,
            "extractor_retries": 5,
            "file_access_retries": 5,
            "concurrent_fragment_downloads": 1,
            "sleep_interval_requests": 0.75,
            "retry_sleep_functions": {
                "http": lambda retry_no: min(2.0 ** retry_no, 10.0),
                "fragment": lambda retry_no: min(1.5 * (retry_no + 1), 8.0),
                "extractor": lambda retry_no: min(2.0 * (retry_no + 1), 8.0),
                "file_access": lambda retry_no: min(1.0 + retry_no, 5.0),
            },
        }

        js_runtimes = detected_js_runtimes()
        if js_runtimes:
            options["js_runtimes"] = js_runtimes

        if ffmpeg_path is not None:
            options["ffmpeg_location"] = ffmpeg_path
            options["merge_output_format"] = "mp4"
        else:
            log(
                "Video birleştirici bulunamadı; slayt kalitesi için "
                "yüksek çözünürlüklü görüntü akışı indirilecek."
            )

        last_percent = {"value": -1}

        def progress_hook(data: dict) -> None:
            raise_if_cancelled(stop_event)

            if data.get("status") == "downloading":
                raw = str(data.get("_percent_str", "")).replace("%", "").strip()
                try:
                    percent = int(float(raw))
                except ValueError:
                    return
                if percent >= last_percent["value"] + 10:
                    last_percent["value"] = percent
                    log(f"İndirme: %{percent}")
            elif data.get("status") == "finished":
                log("İndirme tamamlandı.")

        options["progress_hooks"] = [progress_hook]

        try:
            with _youtube_dl(options) as ydl:
                info = ydl.extract_info(expected_url, download=True)
                raise_if_cancelled(stop_event)

                if not info:
                    raise RuntimeError("Video bilgisi alınamadı.")

                actual_id = str(info.get("id") or "").strip()
                if actual_id != item.video_id:
                    raise RuntimeError(
                        "Yanlış video indirimi engellendi: "
                        f"beklenen {item.video_id}, gelen {actual_id or 'bilinmiyor'}."
                    )

                actual_title = info.get("title") or item.title

            downloaded = find_video_file(
                item.video_id,
                [video_dir],
                recursive=False,
            )
            if downloaded is None:
                raise RuntimeError(
                    f"Beklenen video dosyası bulunamadı: {item.video_id}"
                )

            width, height = video_dimensions(downloaded)
            if width <= 0 or height <= 0:
                try:
                    downloaded.unlink()
                except OSError:
                    pass
                raise RuntimeError(
                    "İndirilen video dosyası doğrulanamadı; bağlantı yenilenecek."
                )

            write_quality_marker(
                project_dir,
                item,
                max_height,
                downloaded,
            )
            log(f"İndirilen video çözünürlüğü: {width}x{height}")

            if backup_path is not None and backup_path.exists():
                backup_path.unlink()

            return downloaded, actual_title, quality_upgraded

        except OperationCancelled:
            restore_previous_video()
            raise
        except Exception as exc:
            last_error = exc

            if stop_event is not None and stop_event.is_set():
                restore_previous_video()
                raise OperationCancelled(
                    "İşlem kullanıcı tarafından durduruldu."
                ) from exc

            if (
                attempt_index >= len(retry_delays)
                or not transient_download_error(exc)
            ):
                restore_previous_video()
                raise

            log(
                "403/ağ kaynaklı geçici hata algılandı. "
                "Aynı geçici medya adresi kullanılmadan yeniden denenecek."
            )

    restore_previous_video()
    if last_error is not None:
        raise last_error
    raise RuntimeError("Video indirilemedi.")

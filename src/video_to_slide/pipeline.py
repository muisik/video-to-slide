from __future__ import annotations

import os
import threading
import traceback
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from .detector import extract_slides
from .exporters import (
    images_to_pdf,
    images_to_pptx,
    prepare_existing_outputs,
    write_completion_marker,
)
from .models import DetectionSettings, InputSourceType, PreparedVideo, RoiMode
from .roi import choose_roi_ratio, load_roi, save_roi
from .runtime import OperationCancelled, raise_if_cancelled, wait_with_cancel
from .youtube import (
    cached_video_needs_quality_upgrade,
    clear_derived_outputs_for_quality_upgrade,
    copy_legacy_video_to_project,
    detected_js_runtimes,
    download_video_item,
    find_existing_project_dir,
    quarantine_mismatched_project,
    resolve_input_source,
    resolve_video_items,
    safe_filename,
)


@dataclass(frozen=True)
class PipelineResult:
    processed: int
    skipped: int
    failures: tuple[str, ...]
    stopped: bool
    collection_root: Path


class ProcessingPipeline:
    def __init__(self, log: Callable[[str], None]) -> None:
        self.log = log

    def run(
        self,
        url: str,
        output_root: Path,
        select_roi: Optional[bool] = None,
        roi_mode: RoiMode = RoiMode.FIRST_VIDEO_ONLY,
        source_type: InputSourceType = InputSourceType.YOUTUBE,
        settings: DetectionSettings = DetectionSettings(),
        stop_event: Optional[threading.Event] = None,
    ) -> PipelineResult:
        if select_roi is False:
            roi_mode = RoiMode.FULL_FRAME
        stop_event = stop_event or threading.Event()

        app_root = (
            Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
            / "YouTubeSlideCapture"
        )
        legacy_cache_root = app_root / "video_cache"
        failures: list[str] = []
        processed = 0
        skipped = 0
        stopped = False
        collection_root = output_root
        executor: Optional[ThreadPoolExecutor] = None
        futures: dict[str, Future] = {}

        try:
            raise_if_cancelled(stop_event)
            items, collection_title, is_collection = resolve_input_source(
                path_or_url=url,
                source_type=source_type,
                log=self.log,
            )
            raise_if_cancelled(stop_event)

            collection_root = (
                output_root / safe_filename(collection_title)
                if is_collection
                else output_root
            )
            collection_root.mkdir(parents=True, exist_ok=True)

            global_roi_path = (
                collection_root / "_sunum_alani.json"
                if is_collection
                else collection_root
                / f"{safe_filename(items[0].title)} [{items[0].video_id}]"
                / "_sunum_alani.json"
            )
            cached_global_roi = (
                load_roi(global_roi_path)
                if roi_mode == RoiMode.FIRST_VIDEO_ONLY
                else None
            )
            if cached_global_roi is not None:
                self.log("Daha önce seçilen sunum alanı kullanılacak.")

            prepared: list[PreparedVideo] = []
            for sequence, item in enumerate(items, start=1):
                raise_if_cancelled(stop_event)
                prefix = f"{sequence:03d} - " if is_collection else ""
                desired_project_dir = collection_root / (
                    f"{prefix}{safe_filename(item.title)} [{item.video_id}]"
                )
                existing_project_dir = find_existing_project_dir(
                    collection_root,
                    item.video_id,
                )
                project_dir = existing_project_dir or desired_project_dir
                project_dir.mkdir(parents=True, exist_ok=True)

                if existing_project_dir is not None and existing_project_dir != desired_project_dir:
                    self.log(
                        "Başlık değişmiş olsa da aynı video kimliğine ait mevcut "
                        f"klasör kullanılacak: {existing_project_dir.name}"
                    )

                project_dir = quarantine_mismatched_project(project_dir, item, self.log)
                prefix_log = lambda message, s=sequence: self.log(
                    f"[Hazırlık {s}/{len(items)}] {message}"
                )
                complete, _, _, _ = prepare_existing_outputs(
                    project_dir,
                    item.title,
                    prefix_log,
                )
                cached = (
                    item.local_path
                    if item.local_path is not None
                    else copy_legacy_video_to_project(
                        item=item,
                        project_dir=project_dir,
                        legacy_cache_dir=legacy_cache_root,
                        output_root=output_root,
                        log=prefix_log,
                    )
                )
                quality_upgrade_required = bool(
                    complete
                    and cached is not None
                    and item.local_path is None
                    and cached_video_needs_quality_upgrade(
                        project_dir,
                        item,
                        settings.max_video_height,
                    )
                )
                prepared.append(
                    PreparedVideo(
                        sequence=sequence,
                        item=item,
                        project_dir=project_dir,
                        complete=complete,
                        quality_upgrade_required=quality_upgrade_required,
                    )
                )

            runtime_names = list(detected_js_runtimes())
            if runtime_names:
                self.log(
                    "YouTube doğrulaması için bulunan çalışma ortamı: "
                    + ", ".join(runtime_names)
                )
            else:
                self.log(
                    "Deno/Node bulunamadı. Güncel yt-dlp indirmeyi deneyecek; "
                    "bazı YouTube akışlarında harici JavaScript ortamı gerekebilir."
                )

            executor = ThreadPoolExecutor(
                max_workers=1,
                thread_name_prefix="video-download",
            )

            def download_job(work: PreparedVideo):
                raise_if_cancelled(stop_event)
                if work.sequence > 1:
                    wait_with_cancel(stop_event, 1.5)
                download_log = lambda message: self.log(
                    f"[İndirme {work.sequence}/{len(prepared)}] {message}"
                )
                return download_video_item(
                    item=work.item,
                    project_dir=work.project_dir,
                    legacy_cache_dir=legacy_cache_root,
                    output_root=output_root,
                    max_height=settings.max_video_height,
                    log=download_log,
                    stop_event=stop_event,
                )

            for work in prepared:
                if work.complete and not work.quality_upgrade_required:
                    continue
                futures[work.item.video_id] = executor.submit(download_job, work)

            for work in prepared:
                raise_if_cancelled(stop_event)
                item = work.item
                project_dir = work.project_dir
                self.log("")
                self.log(f"[{work.sequence}/{len(prepared)}] {item.title}")

                if work.complete and not work.quality_upgrade_required:
                    self.log("Zaten tamamlanmış; indirme ve işleme atlandı.")
                    skipped += 1
                    continue

                if work.quality_upgrade_required:
                    self.log(
                        "Mevcut çıktı düşük çözünürlüklü; seçilen kaliteyle "
                        "yeniden oluşturulacak."
                    )

                future = futures.get(item.video_id)
                if future is None:
                    raise RuntimeError(f"İndirme kuyruğu oluşturulamadı: {item.video_id}")
                if not future.done():
                    self.log("Video arka plan indirme kuyruğunda; hazır olması bekleniyor.")

                try:
                    video_path, actual_title, quality_upgraded = future.result()
                    raise_if_cancelled(stop_event)

                    if quality_upgraded:
                        clear_derived_outputs_for_quality_upgrade(project_dir)

                    current_roi: Optional[tuple[float, float, float, float]] = None
                    if roi_mode == RoiMode.FIRST_VIDEO_ONLY:
                        if cached_global_roi is None:
                            cached_global_roi = choose_roi_ratio(video_path, self.log, stop_event)
                            save_roi(global_roi_path, cached_global_roi)
                            self.log(
                                "Sunum alanı kaydedildi; listedeki diğer videolarda "
                                "tekrar sorulmayacak."
                            )
                        current_roi = cached_global_roi
                    elif roi_mode == RoiMode.EVERY_VIDEO:
                        item_roi_path = project_dir / "_sunum_alani.json"
                        current_roi = load_roi(item_roi_path)
                        if current_roi is None:
                            current_roi = choose_roi_ratio(video_path, self.log, stop_event)
                            save_roi(item_roi_path, current_roi)
                    else:  # FULL_FRAME
                        current_roi = None

                    scan_log = lambda message, s=work.sequence: self.log(
                        f"[Tarama {s}/{len(prepared)}] {message}"
                    )
                    slides = extract_slides(
                        video_path=video_path,
                        output_dir=project_dir / "png",
                        roi_ratio=current_roi,
                        settings=settings,
                        log=scan_log,
                        stop_event=stop_event,
                    )

                    raise_if_cancelled(stop_event)

                    output_title = safe_filename(actual_title or item.title)
                    created_outputs: list[str] = []

                    if settings.export_pdf:
                        pdf_path = project_dir / f"{output_title}.pdf"
                        images_to_pdf(slides, pdf_path)
                        created_outputs.append(f"PDF: {pdf_path.name}")
                        raise_if_cancelled(stop_event)

                    if settings.export_pptx:
                        pptx_path = project_dir / f"{output_title}.pptx"
                        images_to_pptx(slides, pptx_path)
                        created_outputs.append(f"PowerPoint: {pptx_path.name}")
                        raise_if_cancelled(stop_event)

                    if settings.export_png:
                        created_outputs.append(f"PNG klasörü: {len(slides)} görsel")
                    else:
                        # PNG istenmemişse geçici görsel klasörünü temizle
                        png_dir = project_dir / "png"
                        if png_dir.exists() and (settings.export_pdf or settings.export_pptx):
                            import shutil
                            shutil.rmtree(png_dir, ignore_errors=True)

                    write_completion_marker(project_dir, item, len(slides))

                    self.log(f"Tamamlandı: {len(slides)} slayt.")
                    for out_info in created_outputs:
                        self.log(f"  • {out_info}")
                    processed += 1

                except OperationCancelled:
                    raise
                except Exception as item_exc:
                    failures.append(f"{item.title}: {item_exc}")
                    self.log(f"VİDEO HATASI: {item_exc}")
                    (project_dir / "hata_logu.txt").write_text(
                        traceback.format_exc(),
                        encoding="utf-8",
                    )
        except OperationCancelled:
            stopped = True
            self.log("İşlem kullanıcı tarafından durduruldu.")
        finally:
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)

        if failures:
            (collection_root / "playlist_hata_ozeti.txt").write_text(
                "\n".join(failures),
                encoding="utf-8",
            )

        return PipelineResult(
            processed=processed,
            skipped=skipped,
            failures=tuple(failures),
            stopped=stopped,
            collection_root=collection_root,
        )

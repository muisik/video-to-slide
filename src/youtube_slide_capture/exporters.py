from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from . import __version__
from .models import VideoItem
from .youtube import safe_filename


def images_to_pdf(images: list[Path], pdf_path: Path) -> None:
    opened: list[Image.Image] = []
    try:
        for path in images:
            image = Image.open(path)
            converted = image.convert("RGB") if image.mode != "RGB" else image.copy()
            image.close()
            opened.append(converted)

        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        with pdf_path.open("wb") as output_file:
            opened[0].save(
                output_file,
                "PDF",
                resolution=150.0,
                save_all=True,
                append_images=opened[1:],
            )
    finally:
        for image in opened:
            image.close()

def images_to_pptx(images: list[Path], pptx_path: Path) -> None:
    """Her PNG'yi ayrı PowerPoint slaydı yapar; resimler seçilip silinebilir/taşınabilir."""
    if not images:
        raise ValueError("PowerPoint oluşturmak için görüntü bulunamadı.")

    with Image.open(images[0]) as first:
        image_width, image_height = first.size

    presentation = Presentation()
    slide_width = Inches(13.333)
    slide_height = int(slide_width * image_height / max(1, image_width))
    presentation.slide_width = slide_width
    presentation.slide_height = slide_height
    blank_layout = presentation.slide_layouts[6]

    for image_path in images:
        slide = presentation.slides.add_slide(blank_layout)
        slide.shapes.add_picture(
            str(image_path),
            0,
            0,
            width=presentation.slide_width,
            height=presentation.slide_height,
        )

    pptx_path.parent.mkdir(parents=True, exist_ok=True)
    with pptx_path.open("wb") as output_file:
        presentation.save(output_file)

def sorted_pngs(slides_dir: Path) -> list[Path]:
    return sorted(slides_dir.glob("*.png")) if slides_dir.exists() else []

def prepare_existing_outputs(
    project_dir: Path,
    title: str,
    log: Callable[[str], None],
) -> tuple[bool, Path, Path, list[Path]]:
    """PNG mevcutsa eksik PDF/PPTX'i üretir; ikisi hazırsa videoyu tamamen atlar."""
    safe_title = safe_filename(title)
    slides_dir = project_dir / "png"
    images = sorted_pngs(slides_dir)

    existing_pdfs = sorted(project_dir.glob("*.pdf"))
    existing_pptx = sorted(project_dir.glob("*.pptx"))

    pdf_path = (
        existing_pdfs[0]
        if existing_pdfs
        else project_dir / f"{safe_title}.pdf"
    )
    pptx_path = (
        existing_pptx[0]
        if existing_pptx
        else project_dir / f"{safe_title}.pptx"
    )

    if images:
        if not pdf_path.exists():
            log("Mevcut PNG'lerden eksik PDF oluşturuluyor...")
            images_to_pdf(images, pdf_path)
        if not pptx_path.exists():
            log("Mevcut PNG'lerden eksik PowerPoint oluşturuluyor...")
            images_to_pptx(images, pptx_path)

    complete = bool(images and pdf_path.exists() and pptx_path.exists())
    return complete, pdf_path, pptx_path, images

def write_completion_marker(
    project_dir: Path,
    item: VideoItem,
    slide_count: int,
) -> None:
    marker = project_dir / ".tamamlandi.json"
    marker.write_text(
        json.dumps(
            {
                "version": __version__,
                "video_id": item.video_id,
                "title": item.title,
                "slide_count": slide_count,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

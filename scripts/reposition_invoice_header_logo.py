"""Deterministically translate the Moradi logo inside the composite invoice header.

This script intentionally edits only non-white logo pixels in the bounded left-hand
logo area.  It refuses to write a candidate if the source geometry, hash, image
properties, or destination-clearance checks do not match the approved baseline.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


EXPECTED_SHA256 = "2878fabcf4dc5d00110d53b59bc016e556a4f63c684b9b5f52759434427d92c9"
EXPECTED_SIZE = (7016, 1063)
EXPECTED_MODE = "RGB"
EXPECTED_DPI = (599.9988, 599.9988)
SOURCE_REGION = (0, 0, 1500, 900)
EXPECTED_LOGO_BBOX = (127, 38, 1160, 840)
TRANSLATION = (256, 92)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def binary_nonzero_mask(image: Image.Image) -> Image.Image:
    return image.convert("L").point(lambda value: 255 if value else 0)


def binary_nonwhite_mask(image: Image.Image) -> Image.Image:
    white = Image.new("RGB", image.size, "white")
    return binary_nonzero_mask(ImageChops.difference(image, white))


def create_candidate(source_path: Path, output_path: Path, qa_path: Path | None) -> None:
    if sha256(source_path) != EXPECTED_SHA256:
        raise RuntimeError("Source SHA-256 does not match the approved Header PNG.")

    with Image.open(source_path) as opened:
        opened.load()
        source = opened.copy()
        source_dpi = opened.info.get("dpi")

    if source.size != EXPECTED_SIZE or source.mode != EXPECTED_MODE:
        raise RuntimeError(f"Unexpected image properties: {source.mode} {source.size}")
    if source_dpi is None or any(
        abs(actual - expected) > 0.01
        for actual, expected in zip(source_dpi, EXPECTED_DPI)
    ):
        raise RuntimeError(f"Unexpected DPI: {source_dpi}")

    region = source.crop(SOURCE_REGION)
    logo_mask = binary_nonwhite_mask(region)
    if logo_mask.getbbox() != EXPECTED_LOGO_BBOX:
        raise RuntimeError(f"Unexpected logo bounding box: {logo_mask.getbbox()}")

    full_source_mask = Image.new("L", source.size, 0)
    full_source_mask.paste(logo_mask, SOURCE_REGION[:2])
    full_destination_mask = Image.new("L", source.size, 0)
    full_destination_mask.paste(logo_mask, TRANSLATION)

    all_nonwhite = binary_nonwhite_mask(source)
    non_logo_artwork = ImageChops.subtract(all_nonwhite, full_source_mask)
    if ImageChops.darker(non_logo_artwork, full_destination_mask).getbbox() is not None:
        raise RuntimeError("Translated logo would overlap existing non-logo Header artwork.")

    candidate = source.copy()
    candidate.paste(Image.new("RGB", source.size, "white"), mask=full_source_mask)
    candidate.paste(region, TRANSLATION, logo_mask)

    changed = binary_nonzero_mask(ImageChops.difference(source, candidate))
    allowed = ImageChops.lighter(full_source_mask, full_destination_mask)
    forbidden_change = ImageChops.subtract(changed, allowed)
    if forbidden_change.getbbox() is not None:
        raise RuntimeError("Pixels outside the approved source/destination union changed.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    candidate.save(output_path, format="PNG", dpi=EXPECTED_DPI, optimize=False)

    with Image.open(output_path) as check:
        check.load()
        candidate_dpi = check.info.get("dpi")
        if check.format != "PNG" or check.mode != EXPECTED_MODE or check.size != EXPECTED_SIZE:
            raise RuntimeError("Written candidate does not preserve format, mode, or dimensions.")
        if candidate_dpi is None or any(
            abs(actual - expected) > 0.01
            for actual, expected in zip(candidate_dpi, EXPECTED_DPI)
        ):
            raise RuntimeError(f"Written candidate does not preserve DPI: {candidate_dpi}")

    if qa_path:
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        crop_box = (0, 0, 1800, 1063)
        before = source.crop(crop_box)
        after = candidate.crop(crop_box)
        scale = 0.45
        preview_size = (round(before.width * scale), round(before.height * scale))
        before.thumbnail(preview_size, Image.Resampling.LANCZOS)
        after.thumbnail(preview_size, Image.Resampling.LANCZOS)
        sheet = Image.new("RGB", (before.width * 2 + 30, before.height + 55), "#eeeeee")
        sheet.paste(before, (0, 55))
        sheet.paste(after, (before.width + 30, 55))
        draw = ImageDraw.Draw(sheet)
        draw.text((10, 16), "BEFORE (approved original)", fill="black")
        draw.text((before.width + 40, 16), "AFTER (translated +256, +92 px)", fill="black")
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(qa_path, format="PNG")

    print(f"original_sha256={sha256(source_path)}")
    print(f"candidate_sha256={sha256(output_path)}")
    print(f"properties=PNG {source.mode} {source.size[0]}x{source.size[1]} dpi={source_dpi}")
    print(f"source_logo_bbox={EXPECTED_LOGO_BBOX}")
    print(f"translation={TRANSLATION}")
    print(f"changed_bbox={changed.getbbox()}")
    print("outside_approved_region_unchanged=true")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--qa", type=Path)
    args = parser.parse_args()
    create_candidate(args.source, args.output, args.qa)


if __name__ == "__main__":
    main()

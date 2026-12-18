"""Offline checks for trusted, locally staged screen capture directories."""

import hashlib
import json
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageOps
from pydantic import ValidationError

from apps.catalogue.artifacts import read_design_markdown, read_image
from apps.catalogue.ingestion import capture_defaults, prepare_motion
from apps.catalogue.providers import source_parts
from apps.catalogue.schemas import ScreenIn
from apps.catalogue.sites import site_origin


def has_embedded_metadata(image):
    # PNG text can follow the image data. Load before consulting Pillow's text map.
    image.load()
    return bool(
        getattr(image, "text", None)
        or {"exif", "xmp", "comment", "photoshop", "iptc"} & image.info.keys()
    )


def inspect_screen(shot):
    """Compare decoded screens locally, not the byte-sensitive API retry identity."""
    with Image.open(BytesIO(shot)) as image:
        flagged = has_embedded_metadata(image)
        ImageOps.exif_transpose(image, in_place=True)
        digest = hashlib.sha256(f"{image.width}x{image.height}:".encode())
        # Bound conversion buffers even for tall pages and very wide section crops.
        for top in range(0, image.height, 512):
            for left in range(0, image.width, 512):
                box = (left, top, min(left + 512, image.width), min(top + 512, image.height))
                digest.update(image.crop(box).convert("RGBA").tobytes())
        return digest.digest(), flagged


def check_bundle(folder, position):
    stage = "payload.json"
    try:
        with ExitStack() as stack:

            def asset(name):
                nonlocal stage
                stage = name
                path = folder / name
                if path.is_symlink() or not path.is_file():
                    raise ValueError
                return stack.enter_context(path.open("rb"))

            limit = 128 * 1024
            raw = asset(stage).read(limit + 1)
            if len(raw) > limit:
                raise ValueError
            payload = ScreenIn.model_validate(json.loads(raw.decode("utf-8")))
            source_parts(payload.source_url)
            origin = site_origin(source_parts(payload.site.url))
            guide = read_design_markdown(asset("DESIGN.md"))
            shot, _ = read_image(
                asset("screen.png"),
                viewport_width=None if payload.selector else payload.viewport_width,
            )
            pixels, flagged = inspect_screen(shot)
            thumb, _ = read_image(asset("thumb.png"), thumbnail=True)
            with Image.open(BytesIO(thumb)) as image:
                metadata = (
                    "screen.png" if flagged else "thumb.png" if has_embedded_metadata(image) else ""
                )
            stage = "motion.mp4 or motion_notes"
            video = folder / "motion.mp4"
            clip, _ = prepare_motion(
                payload.model_dump(),
                asset(video.name) if video.exists() or video.is_symlink() else None,
                False,
            )
            stage = "bundle encoding"
            receipt = capture_defaults(payload, shot, thumb, guide, clip)
    except ValidationError as exc:
        # Never echo supplied values or unknown field names.
        field = exc.errors(include_input=False)[0]["loc"]
        if field and field[0] in ScreenIn.model_fields:
            stage += f" ({field[0]})"
        raise CommandError(f"Screen {position}: invalid {stage}.") from None
    except (OSError, ValueError, RecursionError, OverflowError):
        raise CommandError(f"Screen {position}: check {stage}.") from None
    return (
        (origin, payload.capture.platform, payload.capture.rights_basis),
        receipt,
        pixels,
        metadata,
    )


class Command(BaseCommand):
    help = "Check one screen or up to 24 ordered screen bundles offline. Never submits."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("folders", nargs="+", type=Path)

    def handle(self, *args, **options):
        folders = options["folders"]
        if not 1 <= len(folders) <= 24:
            raise CommandError("Supply 1–24 screen directories.")
        scope = None
        keys, images, digests = set(), set(), []
        for position, folder in enumerate(folders, 1):
            current, receipt, pixels, metadata = check_bundle(Path(folder), position)
            if scope is not None and current != scope:
                raise CommandError(f"Screen {position}: inconsistent site, platform or rights.")
            scope = current
            if receipt["key"] in keys:
                raise CommandError(f"Screen {position}: repeated capture key.")
            if pixels in images:
                raise CommandError(f"Screen {position}: repeated screenshot.")
            if metadata:
                raise CommandError(f"Screen {position}: remove embedded metadata from {metadata}.")
            keys.add(receipt["key"])
            images.add(pixels)
            digests.append(receipt["digest"])
        self.stdout.write(json.dumps({"offline": True, "digests": digests}))

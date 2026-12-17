from io import BytesIO

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.catalogue.captures import MAX_BYTES, normalize


def test_reject_invalid_animated_or_excessive_uploads():
    frame = Image.new("RGB", (64, 64), "red")
    animated = BytesIO()
    frame.save(animated, "PNG", save_all=True, append_images=[Image.new("RGB", frame.size, "blue")])
    wide = BytesIO()
    Image.new("RGB", (8193, 32)).save(wide, "PNG")
    for content in [animated.getvalue(), wide.getvalue(), b"not an image", b"x" * (MAX_BYTES + 1)]:
        with pytest.raises(ValidationError):
            normalize(SimpleUploadedFile("a.png", content))

import pytest

from apps.catalogue.contrast import contrast_result


@pytest.mark.parametrize(
    ("foreground", "background", "usage", "ratio", "meets"),
    [
        ("#000000", "#ffffff", "text", 21, True),
        ("#777777", "#777777", "ui", 1, False),
        ("#ff0000", "#ffffff", "text", 3.9985, False),
        ("#ff0000", "#ffffff", "large_text", 3.9985, True),
        ("#0000FF", "#000000", "ui", 2.444, False),
        ("#707972", "#ffffff", "text", 4.4998, False),
        ("#767676", "#ffffff", "text", 4.5422, True),
        ("#0a0a0a", "#0b0b0b", "text", 1.0059, False),
    ],
)
def test_opaque_srgb_contrast(foreground, background, usage, ratio, meets):
    for fg, bg in [(foreground, background), (background, foreground)]:
        check = contrast_result({"foreground": fg, "background": bg, "usage": usage})
        assert check["ratio"] == ratio
        assert check["meets_minimum"] is meets

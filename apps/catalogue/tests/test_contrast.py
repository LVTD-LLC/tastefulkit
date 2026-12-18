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


@pytest.mark.parametrize(
    ("foreground", "background", "usage", "expected"),
    [
        ("#777777", "#FFFFFF", "text", "#767676"),
        ("#111111", "#000000", "text", "#757575"),
        ("#000000", "#000000", "large_text", "#5a5a5a"),
        ("#ffffff", "#ffffff", "ui", "#949494"),
        ("#707972", "#FFFFFF", "text", "#6f7871"),
    ],
)
def test_current_failure_offers_retest_color_without_changing_report(
    foreground, background, usage, expected
):
    from apps.catalogue.contrast import contrast_checks

    pair = dict(foreground=foreground, background=background, usage=usage, element="Save")
    preview = dict(contrast=pair, width=390, state="focus")
    check, previous = contrast_checks([dict(previews=[preview], previous_previews=[preview])])
    assert not check["meets_minimum"]
    candidate = check["try_foreground"]
    assert candidate["foreground"] == expected
    assert pair["foreground"] == foreground
    assert "try_foreground" not in previous
    improved = {**pair, "foreground": candidate["foreground"]}
    (retest,) = contrast_checks([dict(previews=[dict(preview, contrast=improved)])])
    assert retest["meets_minimum"] and retest["ratio"] == candidate["ratio"]
    assert "try_foreground" not in retest


@pytest.mark.parametrize("usage", ["text", "large_text", "ui"])
def test_failed_pairs_get_a_passing_mix_at_all_gray_levels(usage):
    from apps.catalogue.contrast import contrast_checks

    for level in range(256):
        color = "#" + f"{level:02x}" * 3
        pair = dict(foreground=color, background=color, usage=usage, element="Label")
        preview = dict(contrast=pair, width=320, state="focus")
        (check,) = contrast_checks([dict(previews=[preview])])
        improved = {**pair, "foreground": check["try_foreground"]["foreground"]}
        assert contrast_result(improved)["meets_minimum"]

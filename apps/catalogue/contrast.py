"""WCAG 2 relative contrast of caller-supplied opaque sRGB pairs, not pixels."""


def linear(channel):
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(color):
    red, green, blue = bytes.fromhex(color[1:])
    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def contrast_result(pair):
    light, dark = sorted(
        (luminance(pair["foreground"]), luminance(pair["background"])), reverse=True
    )
    ratio = (light + 0.05) / (dark + 0.05)
    minimum = 4.5 if pair["usage"] == "text" else 3.0
    return {
        "ratio": round(ratio, 4),
        "minimum": minimum,
        "meets_minimum": ratio >= minimum,
    }


def pair_identity(item):
    pair = item["contrast"]
    return item["width"], item["state"], pair["element"], pair["usage"]


def contrast_checks(rows):
    for index, row in enumerate(rows, 1):
        fresh = {pair_identity(i) for i in row.get("previews", []) if i.get("contrast")}
        for source in ("previews", "previous_previews"):
            for position, item in enumerate(row.get(source, []), 1):
                if not (pair := item.get("contrast")):
                    continue
                check = contrast_result(pair)
                if source == "previous_previews":
                    check["rechecked"] = pair_identity(item) in fresh
                yield {"decision": index, "source": source, "preview": position, **check}

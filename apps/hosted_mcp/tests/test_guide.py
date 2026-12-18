from apps.hosted_mcp.guide import guide_samples


def test_limits_count_dropped_roles_not_optional_properties():
    colors = "".join(f'  ink-{i}: "#aabbcc"\n' for i in range(20))
    fonts = "".join(
        f"  h-{i}: {{fontFamily: Mono, fontSize: 1.5rem, fontWeight: '700', lineHeight: auto}}\n"
        for i in range(11)
    )
    text = f"---\nname: Demo\ncolors:\n{colors}typography:\n{fonts}---\n## Body\n" + "x" * 100
    result = guide_samples(text)
    assert result["status"] == "available"
    assert result["omitted"] == {"colors": 4, "typography": 3}
    assert list(result["colors"]) == [f"ink-{i}" for i in range(16)]
    assert len(result["typography"]) == 8
    assert result["typography"]["h-0"] == {
        "fontFamily": "Mono",
        "fontSize": "1.5rem",
        "fontWeight": 700,
    }
    assert guide_samples(text + "x" * 131072)["status"] == "unavailable"
    assert (
        guide_samples(text.replace("#aabbcc", "red").replace("1.5rem", "auto"))["status"]
        == "unsupported"
    )

import json

import httpx
import pytest

from scripts import benchmark_retrieval as benchmark


def test_benchmark_reports_only_counts_and_fixed_queries():
    calls = []

    def fixture(request):
        if request.method == "GET":
            assert "authorization" not in request.headers
            return httpx.Response(200, headers={"x-deployment-revision": "a" * 40})
        assert str(request.url) == "https://tastefulkit.com/mcp/"
        assert request.headers["authorization"] == "Bearer test-secret"
        params = json.loads(request.content)["params"]
        calls.append(params["name"])
        query = params["arguments"]["q"]
        items = []
        if params["name"] == "search_designs" and query in benchmark.CONTROLS:
            items = [
                dict(
                    kind=benchmark.CONTROLS[query],
                    match_basis="task_metadata",
                    reference_version="b" * 64,
                    title="untrusted content",
                )
            ]
        if params["name"] == "search_product_screens" and query == "CSV mapping":
            items = [dict(source="standalone")]
        page = dict(items=items, total=len(items), search_mode="text")
        return httpx.Response(200, json={"result": {"structuredContent": page}})

    with httpx.Client(transport=httpx.MockTransport(fixture)) as client:
        report = benchmark.run(client, "test-secret")
    assert len(calls) == 3 * len(report["tasks"])
    assert set(calls) == {"search_designs", "search_product_screens", "search_product_flows"}
    assert "CSV mapping" not in report["no_reviewed_screen"]
    assert "team invite" in report["no_reviewed_screen"]
    assert not any(row["flags"] for row in report["tasks"])
    assert not any(s in json.dumps(report) for s in ("test-secret", "untrusted content"))


def test_benchmark_rejects_bad_routes_and_false_control_hits():
    design = dict(kind="ui_library", match_basis="description")
    one = dict(total=1, items=[design], search_mode="semantic")
    empty = dict(total=0, items=[])
    bad_flow = dict(total=1, items=[dict(source="standalone")])
    result = benchmark.measure("sign in", one, empty, bad_flow)
    assert set(result["flags"]) == {
        "unexpected_route",
        "wrong_kind",
        "unversioned",
        "lost_control",
        "invalid_flow",
    }
    assert not result["direct_in_sample"]


@pytest.mark.parametrize(
    "reply", [{"isError": True}, {"structuredContent": {"total": 2, "items": []}}]
)
def test_benchmark_does_not_count_errors_as_gaps(reply):
    def failed(request):
        return httpx.Response(200, json={"result": reply})

    with httpx.Client(transport=httpx.MockTransport(failed)) as client, pytest.raises(ValueError):
        benchmark.search(client, "fixture", "search_designs", "sign in")


def test_mixed_deployment_discards_report(monkeypatch):
    revisions = iter(["a" * 40, "b" * 40])
    monkeypatch.setattr(benchmark, "revision", lambda client: next(revisions))
    monkeypatch.setattr(benchmark, "search", lambda *_: dict(total=0, items=[], search_mode="text"))
    with pytest.raises(ValueError, match="Deployment changed"):
        benchmark.run(None, "fixture")


def test_benchmark_masks_errors(monkeypatch, capsys):
    def fail(client, token):
        raise RuntimeError(f"server message: {token}")

    monkeypatch.setenv("TASTEFULKIT_API_KEY", "test-secret")
    monkeypatch.setattr(benchmark, "run", fail)
    with pytest.raises(SystemExit) as exc:
        benchmark.main()
    assert "incomplete" in str(exc.value)
    assert "test-secret" not in str(exc.value)
    assert not any(capsys.readouterr())


def test_phrase_report_checks_canonical_citations_and_redacts_responses():
    calls = []
    design_id = "12345678-0000-4000-8000-0123456789ab"

    def fixture(request):
        if request.method == "GET":
            assert "authorization" not in request.headers
            return httpx.Response(200, headers={"x-deployment-revision": "a" * 40})
        assert str(request.url) == "https://tastefulkit.com/mcp/"
        params = json.loads(request.content)["params"]
        args = params["arguments"]
        calls.append(params["name"])
        if params["name"] == "search_designs":
            item = dict(
                id=design_id,
                reference_version="b" * 64,
                match_basis="task_metadata",
                title="untrusted content",
                kind="hero",
            )
            page = dict(items=[item], total=1, search_mode="text")
        else:
            assert params["name"] == "review_design_decisions"
            assert args["task"] == "Find a hero with two CTAs"
            (decision,) = args["decisions"]
            assert decision["design_id"] == design_id
            assert decision["reference_version"] == "b" * 64
            assert decision["reference_inspection"] == "metadata"
            assert decision["basis"] == "task"
            assert "untrusted content" not in str(args)
            page = dict(available=True, decisions=[dict(citation="metadata_match")])
        return httpx.Response(200, json={"result": {"structuredContent": page}})

    with httpx.Client(transport=httpx.MockTransport(fixture)) as client:
        row = benchmark.compare_phrase(
            client, "test-secret", "hero with two CTAs", "Find a hero with two CTAs", "hero"
        )
    assert calls == ["search_designs", "search_designs", "review_design_decisions"]
    assert row["citations_checked"] == 1
    assert row["flags"] == []
    assert not any(
        s in json.dumps(row) for s in ("test-secret", "untrusted content", design_id, "b" * 64)
    )


@pytest.mark.parametrize(
    ("change", "flag"),
    [
        ({"id": "second"}, "page_changed"),
        ({"reference_version": "c" * 64}, "page_changed"),
        ({"match_basis": "description"}, "page_changed"),
        ({"kind": "pricing_page"}, "wrong_kind"),
    ],
)
def test_phrase_checks_evidence_not_just_counts(monkeypatch, change, flag):
    item = dict(id="first", kind="hero", match_basis="task_metadata", reference_version="b" * 64)

    def search(client, token, tool, query):
        return dict(total=1, items=[item if query == "hero" else item | change], search_mode="text")

    def receipt(client, token, tool, arguments):
        assert arguments["decisions"][0]["design_id"] == "first"
        return dict(available=True, decisions=[dict(citation="task_not_supported_by_metadata")])

    monkeypatch.setattr(benchmark, "search", search)
    monkeypatch.setattr(benchmark, "call_tool", receipt)
    row = benchmark.compare_phrase(None, "fixture", "hero", "show heroes", "hero")
    assert flag in row["flags"]
    assert "citation_failed" in row["flags"]


def test_empty_phrase_controls_are_not_parity(monkeypatch):
    monkeypatch.setattr(benchmark, "search", lambda *_: dict(total=0, items=[], search_mode="text"))
    row = benchmark.compare_phrase(None, "fixture", "hero", "show heroes", "hero")
    assert "lost_control" in row["flags"]
    assert row["citations_checked"] == 0


def test_phrase_report_rejects_incomplete_receipts(monkeypatch):
    item = dict(id="first", kind="hero", match_basis="task_metadata", reference_version="b" * 64)
    monkeypatch.setattr(
        benchmark, "search", lambda *_: dict(total=1, items=[item], search_mode="text")
    )
    monkeypatch.setattr(benchmark, "call_tool", lambda *_: dict(available=True, decisions=[]))
    with pytest.raises(ValueError):
        benchmark.compare_phrase(None, "fixture", "hero", "show heroes", "hero")


def test_fixed_phrases_use_same_local_route():
    from apps.catalogue.retrieval import intent_for

    for canonical, variant, kind in benchmark.PHRASES:
        intent = intent_for(canonical)
        assert intent and intent.kind == kind
        assert intent_for(variant) == intent


def test_phrase_mode_does_not_send_unversioned_samples(monkeypatch, capsys):
    monkeypatch.setenv("TASTEFULKIT_API_KEY", "fixture")
    monkeypatch.setattr(benchmark, "revision", lambda _: "a" * 40)
    monkeypatch.setattr(benchmark, "PHRASES", (("hero", "show heroes", "hero"),))
    item = dict(id="first", kind="hero", match_basis="task_metadata", reference_version=None)
    monkeypatch.setattr(
        benchmark, "search", lambda *_: dict(total=1, items=[item], search_mode="text")
    )
    monkeypatch.setattr(benchmark, "call_tool", lambda *_: pytest.fail("unexpected call"))
    assert benchmark.main(phrases=True) == 1
    (row,) = json.loads(capsys.readouterr().out)["tasks"]
    assert row["flags"] == ["unversioned"]
    assert row["citations_checked"] == 0

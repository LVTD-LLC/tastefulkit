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

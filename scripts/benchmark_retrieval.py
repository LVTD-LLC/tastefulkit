"""Opt-in public retrieval benchmark. Print counts, not catalogue or account data."""

import json
import os
import re
import sys
from datetime import UTC, datetime

import httpx

SITE = "https://tastefulkit.com"
# Keep the queries fixed and public. These tasks have a strict text route.
CONTROLS = {
    "sign in": "auth_form",
    "sign up": "auth_form",
    "minimal pricing": "pricing_page",
    "warm landing page": "landing_page",
    "hero with two CTAs": "hero",
    "pricing with 3 tiers": "pricing_page",
}
PRODUCT_TASKS = (
    "team invite",
    "API key creation",
    "billing settings",
    "cancel subscription",
    "onboarding checklist",
    "empty state dashboard",
    "table filter",
    "CSV mapping",
    "CSV validation errors",
)


def revision(client):
    response = client.get(f"{SITE}/indexnow-key.txt")
    response.raise_for_status()
    value = response.headers.get("x-deployment-revision", "")
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("Missing revision")
    return value


def search(client, token, tool, query):
    response = client.post(
        f"{SITE}/mcp/",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
        },
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": {"q": query}},
        },
    )
    response.raise_for_status()
    result = response.json()["result"]
    if result.get("isError"):
        raise ValueError("Tool error")
    page = result["structuredContent"]
    total, items = page["total"], page["items"]
    if type(total) is not int or total < 0 or not isinstance(items, list):
        raise ValueError("Invalid result")
    if len(items) != min(total, 24 if tool == "search_designs" else 8):
        raise ValueError("Incomplete first page")
    return page


def measure(query, page, screens, flows):
    expected = CONTROLS.get(query, "dashboard")
    top = page["items"][:5]
    direct = sum(item["match_basis"] == "task_metadata" for item in top)
    flags = []
    if page["search_mode"] != "text":
        flags.append("unexpected_route")
    if any(item["kind"] != expected for item in top):
        flags.append("wrong_kind")
    if any(not re.fullmatch("[0-9a-f]{64}", item.get("reference_version") or "") for item in top):
        flags.append("unversioned")
    if query in CONTROLS and not direct:
        flags.append("lost_control")
    if any(row["source"] != "flow" or row["step_count"] < 2 for row in flows["items"]):
        flags.append("invalid_flow")
    return {
        "query": query,
        "designs": page["total"],
        "sample": len(top),
        "direct_in_sample": direct,
        "reviewed_screen_matches": screens["total"],
        "journeys": flows["total"],
        "flags": flags,
    }


def run(client, token):
    start = revision(client)
    rows = []
    for query in (*CONTROLS, *PRODUCT_TASKS):
        pages = [
            search(client, token, tool, query)
            for tool in ("search_designs", "search_product_screens", "search_product_flows")
        ]
        rows.append(measure(query, *pages))
    if revision(client) != start:
        raise ValueError("Deployment changed")
    return {
        "revision": start,
        "checked_at": datetime.now(UTC).isoformat(),
        "tasks": rows,
        "no_reviewed_screen": [
            row["query"]
            for row in rows
            if row["query"] in PRODUCT_TASKS and not row["reviewed_screen_matches"]
        ],
    }


def main():
    if not (token := os.environ.get("TASTEFULKIT_API_KEY")):
        sys.exit("Set TASTEFULKIT_API_KEY in the environment.")
    try:
        with httpx.Client(timeout=15, follow_redirects=False) as client:
            report = run(client, token)
    except Exception:
        # Never echo exception text, URLs, response bodies or credentials.
        sys.exit(
            "Benchmark incomplete. Check authentication, service health and deployment stability."
        )
    print(json.dumps(report, indent=2))
    return int(any(row["flags"] for row in report["tasks"]))


if __name__ == "__main__":
    sys.exit(main())

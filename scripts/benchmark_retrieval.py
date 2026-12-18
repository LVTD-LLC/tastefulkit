"""Opt-in public retrieval benchmark. Print counts, not catalogue or account data."""

import argparse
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
# Public, equivalent phrasings only. No account context or unbounded user input.
PHRASES = (
    ("sign in", "Show me sign in examples", "auth_form"),
    ("sign up", "Find sign up forms", "auth_form"),
    ("sign in with Google", "Show Google login screens", "auth_form"),
    ("dark mode sign in", "Find a dark theme login page", "auth_form"),
    ("warm landing page", "Warm landing page inspiration", "landing_page"),
    ("minimal landing page", "Show minimalist landing pages", "landing_page"),
    ("hero with two CTAs", "Find a hero with two CTAs", "hero"),
    ("hero with illustration", "Find a hero section with illustrations", "hero"),
    ("footer social links", "Show footers with social media links", "footer"),
    ("pricing 3 tiers", "Find 3 tier pricing pages", "pricing_page"),
    ("pricing billing toggle", "Find a pricing page with a billing toggle", "pricing_page"),
    ("pricing FAQ", "Pricing with frequently asked questions", "pricing_page"),
    ("pricing annual billing", "Pricing with a yearly billing option", "pricing_page"),
)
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


def call_tool(client, token, tool, arguments):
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
            "params": {"name": tool, "arguments": arguments},
        },
    )
    response.raise_for_status()
    result = response.json()["result"]
    if result.get("isError"):
        raise ValueError("Tool error")
    return result["structuredContent"]


def search(client, token, tool, query):
    page = call_tool(client, token, tool, {"q": query})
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


def page_evidence(page):
    return [(item["id"], item["reference_version"], item["match_basis"]) for item in page["items"]]


def check_citations(client, token, task, direct):
    # Reuse canonical IDs even when the natural prompt loses results. This
    # separates ranking drift from evidence the decision tool no longer accepts.
    decisions = [
        {
            "design_id": item["id"],
            "reference_version": item["reference_version"],
            "basis": "task",
            "choice": "Reference candidate",
            "reason": "Benchmark metadata support only",
            "reference_inspection": "metadata",
        }
        for item in direct
    ]
    receipt = call_tool(
        client, token, "review_design_decisions", {"task": task, "decisions": decisions}
    )
    rows = receipt["decisions"]
    if (
        receipt["available"] is not True
        or not isinstance(rows, list)
        or len(rows) != len(decisions)
    ):
        raise ValueError("Incomplete decision receipt")
    return sum(row["citation"] == "metadata_match" for row in rows)


def compare_phrase(client, token, canonical, variant, kind):
    base, alternate = pages = [
        search(client, token, "search_designs", q) for q in (canonical, variant)
    ]
    flags = []
    if any(page["search_mode"] != "text" for page in pages):
        flags.append("unexpected_route")
    if any(item["kind"] != kind for page in pages for item in page["items"]):
        flags.append("wrong_kind")
    if base["total"] != alternate["total"] or page_evidence(base) != page_evidence(alternate):
        flags.append("page_changed")
    direct = [item for item in base["items"][:5] if item["match_basis"] == "task_metadata"]
    matched = 0
    if not direct:
        flags.append("lost_control")
    elif any(not re.fullmatch("[0-9a-f]{64}", item["reference_version"] or "") for item in direct):
        flags.append("unversioned")
    else:
        matched = check_citations(client, token, variant, direct)
        if matched != len(direct):
            flags.append("citation_failed")
    return {
        "query": canonical,
        "phrase": variant,
        "designs": base["total"],
        "phrase_designs": alternate["total"],
        "citations_checked": 0 if "unversioned" in flags else len(direct),
        "citations_matched": matched,
        "flags": flags,
    }


def run_phrases(client, token):
    start = revision(client)
    rows = [compare_phrase(client, token, *pair) for pair in PHRASES]
    return report(client, start, rows)


def report(client, start, rows):
    if revision(client) != start:
        raise ValueError("Deployment changed")
    return {"revision": start, "checked_at": datetime.now(UTC).isoformat(), "tasks": rows}


def run(client, token):
    start = revision(client)
    rows = []
    for query in (*CONTROLS, *PRODUCT_TASKS):
        pages = [
            search(client, token, tool, query)
            for tool in ("search_designs", "search_product_screens", "search_product_flows")
        ]
        rows.append(measure(query, *pages))
    return {
        **report(client, start, rows),
        "no_reviewed_screen": [
            row["query"]
            for row in rows
            if row["query"] in PRODUCT_TASKS and not row["reviewed_screen_matches"]
        ],
    }


def main(*, phrases=False):
    if not (token := os.environ.get("TASTEFULKIT_API_KEY")):
        sys.exit("Set TASTEFULKIT_API_KEY in the environment.")
    try:
        with httpx.Client(timeout=15, follow_redirects=False) as client:
            result = (run_phrases if phrases else run)(client, token)
    except Exception:
        # Never echo exception text, URLs, response bodies or credentials.
        sys.exit(
            "Benchmark incomplete. Check authentication, service health and deployment stability."
        )
    print(json.dumps(result, indent=2))
    return int(any(row["flags"] for row in result["tasks"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--phrases",
        action="store_true",
        help="Compare fixed phrasings and metadata receipts instead of coverage.",
    )
    sys.exit(main(phrases=parser.parse_args().phrases))

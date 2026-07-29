"""Turn docs/api_samples.json into docs/API_SPECIFICATION.md.

    python scripts/capture_api_samples.py && python scripts/build_api_spec.py

The assignment requires sample JSON input and output for every endpoint, so the
generated document keeps every captured JSON object valid and complete. The
machine-readable source remains docs/api_samples.json.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

SECTIONS = [
    ("1. Health and public reference data", [
        "Health check", "Live rule version", "Disclosed event deck", "Year 1 setup"]),
    ("2. Authentication", [
        "Register a player", "Register with a duplicate email", "Log in",
        "Log in with the wrong password", "Who am I"]),
    ("3. Guest simulation", [
        "Simulate one year as a guest", "Simulate with the wrong coin total"]),
    ("4. Saved runs", [
        "Create a saved run", "List my runs", "Submit Year 1",
        "Submit a year out of order", "Read one run", "Rename a run", "Delete a run"]),
    ("5. Plain-language explanations", ["Explain the result in plain words"]),
    ("6. Administrator — bible editor", [
        "Register an administrator", "Player token refused by the admin portal",
        "List bible versions", "Publish a new bible version",
        "Publish without a citation", "Activate a version", "Read one version",
        "Publish a draft to withdraw", "Withdraw an unused version"]),
    ("7. Administrator — deck and analytics", [
        "Deck with administrator settings", "Disable an event card", "Analytics"]),
    ("8. Historical backtesting", [
        "List historical windows", "Upload a window as a player",
        "Upload a historical window", "Read one window", "Run a backtest",
        "Read a backtest result", "Delete a window that has results",
        "Delete the backtest run", "Delete a window"]),
]

WRITES = {
    "POST /api/auth/register": "`users` — one row inserted",
    "POST /api/runs": "`simulation_runs` — one row inserted",
    "POST /api/runs/<id>/years":
        "`simulation_years` (1) + `year_allocations` (6) + `year_results` (1), "
        "and `simulation_runs.current_year` / `status` updated",
    "PATCH /api/runs/<id>": "`simulation_runs` — `name` and `updated_at` updated",
    "DELETE /api/runs/<id>":
        "`simulation_runs` deleted; `simulation_years`, `year_allocations`, "
        "`year_results`, and an attached `backtest_results` row removed by "
        "cascade",
    "POST /api/admin/rules":
        "`rule_sets` — one row inserted, plus one `rule_coefficients` row per "
        "editable coefficient",
    "POST /api/admin/rules/<id>/activate":
        "`rule_sets.is_active` — cleared on all rows, set on one",
    "DELETE /api/admin/rules/<id>":
        "`rule_sets` deleted; `rule_coefficients` removed by cascade",
    "PATCH /api/admin/events/<event_id>":
        "`event_card_settings` — one row inserted or updated",
    "POST /api/backtests/windows": "`backtest_windows` — one row inserted",
    "POST /api/backtests":
        "`simulation_runs` (1) + `simulation_years` (5) + "
        "`year_allocations` (30) + `year_results` (5) + "
        "`backtest_results` (1)",
    "DELETE /api/backtests/windows/<id>":
        "`backtest_windows` — one unreferenced row deleted; a referenced "
        "window is rejected with 409 instead",
}

ADMIN_ONLY = {
    "GET /api/admin/rules",
    "POST /api/admin/rules",
    "POST /api/admin/rules/<id>/activate",
    "GET /api/admin/rules/<id>",
    "DELETE /api/admin/rules/<id>",
    "GET /api/admin/events",
    "PATCH /api/admin/events/<event_id>",
    "GET /api/admin/analytics",
    "POST /api/backtests/windows",
    "DELETE /api/backtests/windows/<id>",
}


def generalize(path):
    parts = []
    for piece in path.strip("/").split("/"):
        if piece.isdigit():
            parts.append("<id>")
        elif piece in {"flash_flood", "not_a_card"}:
            parts.append("<event_id>")
        else:
            parts.append(piece)
    return "/" + "/".join(parts)


def block(value, label):
    if value is None:
        return f"_{label}: none._\n"
    text = json.dumps(value, indent=2, ensure_ascii=False)
    return f"```json\n{text}\n```\n"


def auth_label(route, sample):
    if route in ADMIN_ONLY:
        return "admin"
    return "token" if sample["auth"] != "none" else "public"


def main():
    with open(os.path.join(DOCS, "api_samples.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    by_name = {item["name"]: item for item in data["samples"]}

    out = []
    w = out.append

    w("# Turnaround Mayor — API Specification\n")
    w("> Every request and response below was **recorded from a running "
      "instance**, not written by hand. Regenerate with:\n>\n"
      "> ```\n> python scripts/capture_api_samples.py\n"
      "> python scripts/build_api_spec.py\n> ```\n>\n"
      f"> Captured: {data['capturedAt']}\n")

    w("\n## Conventions\n")
    w("- Base URL in development: `http://localhost:5001`")
    w("- When a request or response has a body, it is JSON "
      "(`Content-Type: application/json`). Successful `DELETE` operations "
      "return HTTP 204 with no response body")
    w("- Protected endpoints take `Authorization: Bearer <token>`; a token comes "
      "from register or login and is valid for seven days")
    w("- Application validation and authorization errors return "
      "`{\"error\": \"<plain sentence>\"}` with a 4xx status; some add fields "
      "such as `expectedCoins` or `editableKeys`. JWT library errors, such as a "
      "missing Authorization header, use its standard `{\"msg\": \"...\"}` shape")
    w("- Money is in millions of US dollars. One coin equals one million dollars")
    w("- Field names are camelCase in JSON and snake_case in the database\n")

    w("\n## Endpoint index\n")
    w("| # | Method | Path | Auth | Writes to database |")
    w("|---|---|---|---|---|")
    seen, index = set(), 0
    for _, names in SECTIONS:
        for name in names:
            sample = by_name.get(name)
            if not sample:
                continue
            route = f"{sample['method']} {generalize(sample['path'])}"
            if route in seen:
                continue
            seen.add(route)
            index += 1
            auth = auth_label(route, sample)
            w(f"| {index} | `{sample['method']}` | `{generalize(sample['path'])}` "
              f"| {auth} | {WRITES.get(route, '—')} |")
    w(f"\n{index} unique method-and-path endpoints are registered by Flask. "
      "Rows marked — are read-only by design. The recorded examples below "
      "include successful calls and selected validation/authorization errors.\n")

    for title, names in SECTIONS:
        w(f"\n---\n\n## {title}\n")
        for name in names:
            sample = by_name.get(name)
            if not sample:
                continue
            w(f"\n### {name}\n")
            w(f"`{sample['method']} {sample['path']}` → **{sample['status']}**\n")
            route = f"{sample['method']} {generalize(sample['path'])}"
            auth = ("Administrator token required." if route in ADMIN_ONLY
                    else "Bearer token required." if sample["auth"] != "none"
                    else "No authentication.")
            w(f"{auth}\n")
            if sample["note"]:
                w(f"{sample['note']}\n")
            if route in WRITES and 200 <= sample["status"] < 300:
                w(f"\n**Database effect:** {WRITES[route]}\n")
            elif route in WRITES:
                w("\n**Database effect:** none; this request was rejected "
                  "before a successful write.\n")
            w("\n**Request**\n")
            w(block(sample["request"], "Request body"))
            w("\n**Response**\n")
            w(block(sample["response"], "Response body"))

    w("\n---\n\n## Notes on two deliberate design choices\n")
    w("\n### Guest endpoints do not write to the database\n")
    w("`POST /api/simulate` and `POST /api/explain` are stateless. The client "
      "resends the full year history and receives the full report back. This is "
      "not an omission: it lets anyone try the simulator without an account, and "
      "it keeps the engine a pure function, which is what makes the Historical "
      "Backtest meaningful. Anything a player wants to keep goes through "
      "`POST /api/runs/<id>/years`, which does write.\n")
    w("\n### Event card effects are not editable through the API\n")
    w("An administrator can enable, disable, and reword a card. An administrator "
      "cannot change what a card does. Card effects are code with unit tests "
      "behind them; exposing them as editable data would mean shipping untested "
      "game mechanics through a web form.\n")

    path = os.path.join(DOCS, "API_SPECIFICATION.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out).rstrip() + "\n")
    print(f"Wrote {path} ({index} endpoints, {len(by_name)} recorded examples)")


if __name__ == "__main__":
    main()

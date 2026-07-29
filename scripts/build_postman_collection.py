"""Generate a Postman collection from the recorded API samples.

    python scripts/capture_api_samples.py
    python scripts/build_postman_collection.py

Import docs/Turnaround-Mayor.postman_collection.json into Postman, run the
requests top to bottom, and every call works without typing anything: tokens
and IDs are captured from earlier responses into collection variables by small
test scripts, the same way a real client would.

Generated from the same recording as the specification, so the collection and
the document can never disagree.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

# Which responses feed later requests. Postman has no memory otherwise.
CAPTURE = {
    "Register a player": [("playerToken", "token")],
    "Register an administrator": [("adminTokenPreRole", "token")],
    "Create a saved run": [("runId", "run.id")],
    "Publish a new bible version": [("ruleSetId", "ruleSet.id")],
    "Upload a historical window": [("windowId", "window.id")],
    "Run a backtest": [("backtestRunId", "run.id")],
}

TOKEN_FOR = {
    "player": ["Who am I", "Create a saved run", "List my runs", "Submit Year 1",
               "Submit a year out of order", "Read one run", "Rename a run",
               "Delete a run", "Upload a window as a player", "Run a backtest",
               "Read a backtest result", "Delete the backtest run",
               "Player token refused by the admin portal"],
}

FOLDERS = [
    ("1. Health and reference", [
        "Health check", "Live rule version", "Disclosed event deck", "Year 1 setup"]),
    ("2. Authentication", [
        "Register a player", "Register with a duplicate email", "Log in",
        "Log in with the wrong password", "Who am I"]),
    ("3. Guest simulation", [
        "Simulate one year as a guest", "Simulate with the wrong coin total"]),
    ("4. Saved runs", [
        "Create a saved run", "List my runs", "Submit Year 1",
        "Submit a year out of order", "Read one run", "Rename a run"]),
    ("5. Explanations", ["Explain the result in plain words"]),
    ("6. Admin — bible editor", [
        "Register an administrator", "Player token refused by the admin portal",
        "List bible versions", "Publish a new bible version",
        "Publish without a citation", "Activate a version", "Read one version",
        "Publish a draft to withdraw", "Withdraw an unused version"]),
    ("7. Admin — deck and analytics", [
        "Deck with administrator settings", "Disable an event card", "Analytics"]),
    ("8. Backtesting", [
        "List historical windows", "Upload a historical window", "Read one window",
        "Run a backtest", "Read a backtest result",
        "Delete a window that has results"]),
    ("9. Cleanup", ["Delete the backtest run", "Delete a window", "Delete a run"]),
]


def variabilize(path):
    """Swap recorded IDs for Postman variables so the run is repeatable."""
    replacements = [
        ("/api/runs/", "runId"),
        ("/api/admin/rules/", "ruleSetId"),
        ("/api/backtests/windows/", "windowId"),
        ("/api/backtests/", "backtestRunId"),
    ]
    for prefix, variable in replacements:
        if path.startswith(prefix):
            rest = path[len(prefix):]
            head, slash, tail = rest.partition("/")
            if head.isdigit():
                return f"{prefix}{{{{{variable}}}}}{slash}{tail}"
    return path


def test_script(sample):
    lines = [
        f"pm.test(\"status is {sample['status']}\", function () {{",
        f"    pm.response.to.have.status({sample['status']});",
        "});",
    ]
    for variable, dotted in CAPTURE.get(sample["name"], []):
        parts = dotted.split(".")
        access = "".join(f"[\"{part}\"]" for part in parts)
        lines += [
            "",
            "var body = pm.response.json();",
            f"if (body{access}) {{ pm.collectionVariables.set(\"{variable}\", "
            f"body{access}); }}",
        ]
    if sample["status"] < 400:
        lines += ["", "pm.test(\"response is JSON\", function () {",
                  "    pm.response.to.be.json;", "});"]
    return "\n".join(lines)


def token_variable(name, path):
    if "/api/admin/" in path and name != "Player token refused by the admin portal":
        return "adminToken"
    if name in TOKEN_FOR["player"]:
        return "playerToken"
    return None


def main():
    with open(os.path.join(DOCS, "api_samples.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    by_name = {item["name"]: item for item in data["samples"]}

    items = []
    for folder, names in FOLDERS:
        requests_in_folder = []
        for name in names:
            sample = by_name.get(name)
            if not sample:
                continue
            path = variabilize(sample["path"])
            headers = [{"key": "Content-Type", "value": "application/json"}]
            variable = token_variable(name, sample["path"])
            if variable:
                headers.append({"key": "Authorization",
                                "value": f"Bearer {{{{{variable}}}}}"})

            request = {
                "method": sample["method"],
                "header": headers,
                "url": {
                    "raw": "{{baseUrl}}" + path,
                    "host": ["{{baseUrl}}"],
                    "path": [p for p in path.strip("/").split("/") if p],
                },
                "description": sample["note"] or "",
            }
            if sample["request"] is not None:
                request["body"] = {
                    "mode": "raw",
                    "raw": json.dumps(sample["request"], indent=2, ensure_ascii=False),
                    "options": {"raw": {"language": "json"}},
                }

            requests_in_folder.append({
                "name": f"{name}  [{sample['status']}]",
                "request": request,
                "event": [{"listen": "test",
                           "script": {"type": "text/javascript",
                                      "exec": test_script(sample).split("\n")}}],
            })
        if requests_in_folder:
            items.append({"name": folder, "item": requests_in_folder})

    collection = {
        "info": {
            "name": "Turnaround Mayor API",
            "description":
                "Generated from a recorded run of the real server "
                f"({data['capturedAt']}).\n\n"
                "Setup:\n"
                "1. Start the server: cd server && python app.py\n"
                "2. Run the requests in order, top to bottom. Tokens and IDs are "
                "captured automatically into collection variables.\n"
                "3. One manual step: after \"Register an administrator\", promote "
                "that account in the database, then set the adminToken variable "
                "from a login response. There is deliberately no API that grants "
                "administrator rights, so no request can escalate its own "
                "privileges.\n\n"
                "Requests whose name ends in [400], [401], [403], [404] or [409] "
                "are meant to fail. Their tests assert the failure, because "
                "refusing a bad request correctly is part of the contract.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": "baseUrl", "value": "http://localhost:5001"},
            {"key": "playerToken", "value": ""},
            {"key": "adminToken", "value": ""},
            {"key": "adminTokenPreRole", "value": ""},
            {"key": "runId", "value": ""},
            {"key": "ruleSetId", "value": ""},
            {"key": "windowId", "value": ""},
            {"key": "backtestRunId", "value": ""},
        ],
        "item": items,
    }

    out = os.path.join(DOCS, "Turnaround-Mayor.postman_collection.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(collection, handle, indent=2, ensure_ascii=False)
    total = sum(len(folder["item"]) for folder in items)
    print(f"Wrote {out} ({len(items)} folders, {total} requests)")


if __name__ == "__main__":
    main()

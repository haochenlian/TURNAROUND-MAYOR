"""Live demonstration: after every write, print the database rows it produced.

    # terminal 1
    cd server && python app.py

    # terminal 2
    python scripts/demo_db_evidence.py

The Milestone 2 recording has to show "evidence of the database update after
EACH operation". Doing that by hand means alt-tabbing to a database browser
twenty times, which is slow to record and easy to get wrong on camera. This
script does the same thing in a fixed order, printing:

    the HTTP call  ->  the JSON response  ->  SELECT * from the affected tables

It talks to a real server over HTTP and reads the real SQLite file, so nothing
here is a mock. Read-only endpoints are included on purpose, with a row count
before and after, because "this operation correctly changed nothing" is also
evidence.

Options:
    --base   API base URL      (default http://localhost:5001)
    --db     SQLite file       (default server/dev.db)
    --fresh  delete the database file first, for a clean recording
"""
import argparse
import json
import os
import sqlite3
import sys
import time

try:
    import requests
except ImportError:
    sys.exit("pip install requests")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRANTON_DATASET = os.path.join(
    ROOT, "server", "data", "scranton_2020_2024.json"
)

TABLES = ["users", "rule_sets", "rule_coefficients", "event_card_settings",
          "simulation_runs", "simulation_years", "year_allocations",
          "year_results", "backtest_windows", "backtest_results"]

BOLD, DIM, GREEN, YELLOW, CYAN, RED, OFF = (
    "\033[1m", "\033[2m", "\033[32m", "\033[33m", "\033[36m", "\033[31m", "\033[0m")

STEP = [0]


def rule(char="─", width=78):
    print(DIM + char * width + OFF)


def heading(text):
    STEP[0] += 1
    print()
    rule("═")
    print(f"{BOLD}STEP {STEP[0]}  {text}{OFF}")
    rule("═")


def show_json(payload, limit=16):
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    lines = text.splitlines()
    for line in lines[:limit]:
        print("  " + line)
    if len(lines) > limit:
        print(f"  {DIM}... {len(lines) - limit} more lines{OFF}")


class Demo:
    def __init__(self, base, db_path):
        self.base = base.rstrip("/")
        self.db_path = db_path

    # -- database ---------------------------------------------------------
    def query(self, sql, params=()):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in connection.execute(sql, params).fetchall()]
        finally:
            connection.close()

    def count(self, table):
        try:
            return self.query(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
        except sqlite3.OperationalError:
            return 0

    def counts(self):
        return {table: self.count(table) for table in TABLES}

    def dump(self, table, where="", params=(), columns=None, limit=8):
        sql = f"SELECT {columns or '*'} FROM {table}"
        if where:
            sql += f" WHERE {where}"
        sql += f" LIMIT {limit}"
        try:
            rows = self.query(sql, params)
        except sqlite3.OperationalError as error:
            print(f"  {RED}{error}{OFF}")
            return
        print(f"  {CYAN}sqlite> {sql}{OFF}")
        if not rows:
            print(f"  {DIM}(no rows){OFF}")
            return
        headers = list(rows[0])
        widths = [max(len(str(h)), *(len(str(r[h])[:38]) for r in rows)) for h in headers]
        print("  " + " | ".join(str(h).ljust(w) for h, w in zip(headers, widths)))
        print("  " + "-+-".join("-" * w for w in widths))
        for row in rows:
            print("  " + " | ".join(str(row[h])[:38].ljust(w)
                                    for h, w in zip(headers, widths)))
        print(f"  {DIM}{len(rows)} row(s){OFF}")

    # -- http -------------------------------------------------------------
    def call(self, method, path, body=None, token=None, expect=None, quiet=False):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        print(f"  {YELLOW}{method} {path}{OFF}"
              + (f"  {DIM}(as {'admin' if token == getattr(self, 'admin_token', None) and token else 'player'}){OFF}"
                 if token else ""))
        if body is not None:
            print(f"  {DIM}request:{OFF}")
            show_json(body, limit=12)
        response = requests.request(method, self.base + path, headers=headers,
                                    json=body, timeout=20)
        colour = GREEN if response.status_code < 400 else RED
        print(f"  {colour}HTTP {response.status_code}{OFF}")
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if payload is not None and not quiet:
            print(f"  {DIM}response:{OFF}")
            show_json(payload)
        elif payload is not None:
            print(f"  {DIM}(response body omitted — this call is here only to read "
                  f"one field){OFF}")
        if expect and response.status_code != expect:
            print(f"  {RED}expected {expect}{OFF}")
        return payload or {}

    def evidence(self, before, *tables, why=None):
        """Show the row-count delta, then the rows themselves.

        `why` explains an expected no-change. A read and a refused write both
        leave the tables alone, but for opposite reasons, and calling a
        rejected POST "read-only" would be wrong on camera.
        """
        after = self.counts()
        print(f"\n  {BOLD}Database evidence{OFF}")
        changed = False
        for table in TABLES:
            if before[table] != after[table]:
                changed = True
                print(f"  {GREEN}{table}: {before[table]} -> {after[table]}"
                      f" ({after[table] - before[table]:+d}){OFF}")
        if not changed:
            print(f"  {DIM}No table changed. "
                  f"{why or 'This operation only reads.'}{OFF}")
        for spec in tables:
            print()
            self.dump(*spec) if isinstance(spec, tuple) else self.dump(spec)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:5001")
    parser.add_argument("--db", default=os.path.join(ROOT, "server", "dev.db"))
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--pause", type=float, default=0.0,
                        help="seconds to wait between steps, for recording")
    args = parser.parse_args()

    if args.fresh and os.path.exists(args.db):
        os.remove(args.db)
        print(f"{YELLOW}Deleted {args.db}. Restart the server, then press Enter.{OFF}")
        input()

    demo = Demo(args.base, args.db)
    try:
        requests.get(demo.base + "/api/health", timeout=5)
    except requests.RequestException:
        sys.exit(f"{RED}No server at {demo.base}. "
                 f"Run `cd server && python app.py` first.{OFF}")

    stamp = int(time.time())
    player_email = f"player{stamp}@demo.test"
    admin_email = f"admin{stamp}@demo.test"

    def pause():
        if args.pause:
            time.sleep(args.pause)

    # ---------------------------------------------------------------- 1
    heading("Health check — a read that must not touch the database")
    before = demo.counts()
    demo.call("GET", "/api/health", expect=200)
    demo.evidence(before, why="A liveness probe touches no table.")
    pause()

    # ---------------------------------------------------------------- 2
    heading("Register a player — INSERT into users")
    before = demo.counts()
    player = demo.call("POST", "/api/auth/register", {
        "displayName": "Demo Player", "email": player_email,
        "password": "password123"}, expect=201)
    player_token = player.get("token")
    demo.evidence(before, ("users", "email = ?", (player_email,),
                           "id, email, display_name, role, "
                           "substr(password_hash, 1, 28) || '...' AS password_hash"))
    print(f"  {DIM}The password was sent as plain text and stored as a hash. "
          f"The raw value appears nowhere in the table.{OFF}")
    pause()

    # ---------------------------------------------------------------- 3
    heading("Register the same email again — rejected, nothing inserted")
    before = demo.counts()
    demo.call("POST", "/api/auth/register", {
        "displayName": "Impostor", "email": player_email,
        "password": "password123"}, expect=409)
    demo.evidence(before, ("users", "email = ?", (player_email,), "id, email"),
                  why="The write was refused, so still exactly one row for "
                      "this email.")
    pause()

    # ---------------------------------------------------------------- 4
    heading("Log in — a read that returns a token and writes nothing")
    before = demo.counts()
    demo.call("POST", "/api/auth/login",
              {"email": player_email, "password": "password123"}, expect=200)
    demo.evidence(before, why="Logging in issues a token; it stores nothing.")
    pause()

    # ---------------------------------------------------------------- 5
    heading("Create a saved run — INSERT into simulation_runs")
    before = demo.counts()
    run = demo.call("POST", "/api/runs", {
        "name": "Demo five-year plan", "mode": "future", "seed": 20260729},
        token=player_token, expect=201)
    run_id = run.get("run", {}).get("id")
    demo.evidence(before, ("simulation_runs", "id = ?", (run_id,),
                           "id, user_id, name, mode, status, current_year, rule_set_id"))
    print(f"  {DIM}rule_set_id records which bible version this run is played "
          f"under, so the result stays reproducible after any rule change.{OFF}")
    pause()

    # ---------------------------------------------------------------- 6
    heading("Submit Year 1 — one call writes three tables and updates a fourth")
    before = demo.counts()
    coins = demo.call("GET", "/api/simulate/start", expect=200, quiet=True).get("startCoins", 18)
    plan = {"safety": 4, "transit": 4, "works": 4, "parks": 2,
            "housing": 1, "education": max(0, coins - 15)}
    demo.call("POST", f"/api/runs/{run_id}/years", {
        "yearNumber": 1, "condition": "baseline", "allocation": plan,
        "eventId": "fema_grant", "eventChoice": None},
        token=player_token, expect=201)
    demo.evidence(
        before,
        ("simulation_years", "run_id = ?", (run_id,),
         "id, run_id, year_number, condition, event_id"),
        ("year_allocations",
         "simulation_year_id IN (SELECT id FROM simulation_years WHERE run_id = ?)",
         (run_id,), "id, simulation_year_id, department, coins"),
        ("year_results",
         "simulation_year_id IN (SELECT id FROM simulation_years WHERE run_id = ?)",
         (run_id,),
         "id, population, satisfaction, revenue, debt, backlog, next_wallet_coins"),
        ("simulation_runs", "id = ?", (run_id,),
         "id, name, status, current_year, updated_at"))
    print(f"  {DIM}Six allocation rows because six departments were funded. "
          f"simulation_runs.current_year moved 0 -> 1 in the same transaction.{OFF}")
    pause()

    # ---------------------------------------------------------------- 7
    heading("Submit Year 5 out of order — rejected, no partial rows written")
    before = demo.counts()
    demo.call("POST", f"/api/runs/{run_id}/years", {
        "yearNumber": 5, "condition": "baseline",
        "allocation": {"safety": 3, "transit": 3, "works": 3,
                       "parks": 3, "housing": 3, "education": max(0, coins - 15)}},
        token=player_token, expect=409)
    demo.evidence(before, ("simulation_years", "run_id = ?", (run_id,),
                           "id, year_number"),
                  why="The write was refused before any row was created — no "
                      "half-written year is left behind.")
    pause()

    # ---------------------------------------------------------------- 8
    heading("Rename the run — UPDATE simulation_runs")
    before = demo.counts()
    demo.call("PATCH", f"/api/runs/{run_id}",
              {"name": "Demo five-year plan (revised)"},
              token=player_token, expect=200)
    demo.evidence(before, ("simulation_runs", "id = ?", (run_id,),
                           "id, name, updated_at"),
                  why="This is an UPDATE: the row count stays the same, but "
                      "the selected row shows the new name and timestamp.")
    print(f"  {DIM}Row count is unchanged because this is an UPDATE, not an "
          f"INSERT. The evidence is the new name and updated_at.{OFF}")
    pause()

    # ---------------------------------------------------------------- 9
    heading("Promote an administrator — the one step with no API")
    before = demo.counts()
    admin = demo.call("POST", "/api/auth/register", {
        "displayName": "Demo Administrator", "email": admin_email,
        "password": "password123"}, expect=201)
    admin_token = admin.get("token")
    demo.admin_token = admin_token
    connection = sqlite3.connect(args.db)
    connection.execute("UPDATE users SET role = 'admin' WHERE email = ?", (admin_email,))
    connection.commit()
    connection.close()
    print(f"  {CYAN}sqlite> UPDATE users SET role = 'admin' WHERE email = "
          f"'{admin_email}'{OFF}")
    print(f"  {DIM}Deliberate: there is no endpoint that grants administrator "
          f"rights, so no request can escalate its own privileges.{OFF}")
    admin_token = demo.call("POST", "/api/auth/login", {
        "email": admin_email, "password": "password123"}, expect=200).get("token")
    demo.admin_token = admin_token
    demo.evidence(before, ("users", "1=1", (), "id, email, role"))
    pause()

    # --------------------------------------------------------------- 10
    heading("Player token on an admin route — 403, nothing written")
    before = demo.counts()
    demo.call("GET", "/api/admin/rules", token=player_token, expect=403)
    demo.evidence(before, why="Blocked at the role check, before any query ran.")
    pause()

    # --------------------------------------------------------------- 11
    heading("Import Scranton 2020-2024 — INSERT one verified backtest window")
    before = demo.counts()
    with open(SCRANTON_DATASET, encoding="utf-8") as source:
        scranton_payload = json.load(source)["payload"]
    created_window = demo.call(
        "POST",
        "/api/backtests/windows",
        scranton_payload,
        token=admin_token,
        expect=201,
    )
    window_id = created_window.get("window", {}).get("id")
    demo.evidence(
        before,
        (
            "backtest_windows",
            "id = ?",
            (window_id,),
            "id, city, start_year, end_year, "
            "json_array_length(historical_inputs_json) AS input_years, "
            "json_array_length(actual_outcomes_json) AS actual_years",
        ),
    )
    print(
        f"  {DIM}Only population and General Fund revenue are validation "
        f"metrics. The remaining starting values are labeled model inputs.{OFF}"
    )
    pause()

    # --------------------------------------------------------------- 12
    heading("Run the Scranton backtest — persist five years and validation")
    before = demo.counts()
    backtest = demo.call(
        "POST",
        "/api/backtests",
        {
            "windowId": window_id,
            "name": "Scranton 2020-2024 recorded demo",
        },
        token=admin_token,
        expect=201,
    )
    backtest_run_id = backtest.get("run", {}).get("id")
    demo.evidence(
        before,
        (
            "simulation_runs",
            "id = ?",
            (backtest_run_id,),
            "id, name, mode, status, start_year, current_year",
        ),
        (
            "simulation_years",
            "run_id = ?",
            (backtest_run_id,),
            "id, year_number, condition, event_id",
        ),
        (
            "year_allocations",
            "simulation_year_id IN "
            "(SELECT id FROM simulation_years WHERE run_id = ?)",
            (backtest_run_id,),
            "COUNT(*) AS allocation_rows",
        ),
        (
            "backtest_results",
            "run_id = ?",
            (backtest_run_id,),
            "id, run_id, window_id, direction_accuracy, "
            "mean_absolute_percentage_error",
        ),
    )
    comparison = backtest.get("validation", {}).get("comparison", {})
    print(
        f"  {BOLD}Validation: direction accuracy "
        f"{comparison.get('directionAccuracy')}%, MAPE "
        f"{comparison.get('meanAbsolutePercentageError')}%, coverage "
        f"{comparison.get('coverage')}%.{OFF}"
    )
    pause()

    # --------------------------------------------------------------- 13
    heading("Publish a new bible version — INSERT rule_sets + rule_coefficients")
    before = demo.counts()
    coins_before = demo.call("GET", "/api/simulate/start", expect=200, quiet=True).get("startCoins")
    print(f"  {BOLD}Wallet before: {coins_before} coins{OFF}")
    published = demo.call("POST", "/api/admin/rules", {
        "name": "v2 — revised tax take",
        "notes": "Recalculated from the 2025 adopted budget.",
        "changes": [{
            "key": "TAX_PER_10K", "value": 16.5,
            "sourceCitation": "City of Scranton 2025 adopted budget, total "
                              "revenue divided by 2020 Census population.",
            "sourceUrl": "https://scrantonpa.gov/"}],
        "activate": True}, token=admin_token, expect=201)
    new_id = published.get("ruleSet", {}).get("id")
    demo.evidence(
        before,
        ("rule_sets", "1=1", (), "id, version, name, is_active, created_by_id"),
        ("rule_coefficients", "rule_set_id = ? AND key = 'TAX_PER_10K'", (new_id,),
         "id, rule_set_id, key, value, substr(source_citation, 1, 46) AS source_citation"))
    coins_after = demo.call("GET", "/api/simulate/start", expect=200, quiet=True).get("startCoins")
    print(f"  {BOLD}Wallet after: {coins_after} coins{OFF}")
    print(f"  {DIM}The edit reached the engine. Version 1 was left untouched, "
          f"so runs played under it can still be reproduced exactly.{OFF}")
    pause()

    # --------------------------------------------------------------- 14
    heading("Publish without a citation — refused, no row created")
    before = demo.counts()
    demo.call("POST", "/api/admin/rules", {
        "name": "unsourced change",
        "changes": [{"key": "TAX_PER_10K", "value": 25}]},
        token=admin_token, expect=400)
    demo.evidence(before, ("rule_sets", "1=1", (), "id, version, name, is_active"),
                  why="The write was refused, so no unsourced version exists.")
    print(f"  {DIM}rule_coefficients.source_citation is NOT NULL in the schema "
          f"and the API enforces it too, so an unexplained number cannot exist.{OFF}")
    pause()

    # --------------------------------------------------------------- 15
    heading("Disable an event card — INSERT event_card_settings")
    before = demo.counts()
    deck_before = len(demo.call("GET", "/api/events", expect=200, quiet=True).get("deck", []))
    print(f"  {BOLD}Cards in the public deck: {deck_before}{OFF}")
    demo.call("PATCH", "/api/admin/events/flash_flood", {"enabled": False},
              token=admin_token, expect=200)
    demo.evidence(before, ("event_card_settings", "1=1", (),
                           "id, event_id, enabled, updated_by_id"))
    deck_after = len(demo.call("GET", "/api/events", expect=200, quiet=True).get("deck", []))
    print(f"  {BOLD}Cards in the public deck now: {deck_after}{OFF}")
    pause()

    # --------------------------------------------------------------- 16
    heading("Analytics — read-only, and the numbers match the tables")
    before = demo.counts()
    body = demo.call("GET", "/api/admin/analytics", token=admin_token, expect=200)
    demo.evidence(before, why="Analytics only counts what is already there.")
    print(f"  {BOLD}API says runs = {body.get('totals', {}).get('runs')}"
          f", players = {body.get('totals', {}).get('players')}{OFF}")
    demo.dump("simulation_runs", columns="COUNT(*) AS runs, "
                                         "COUNT(DISTINCT user_id) AS players")
    pause()

    # --------------------------------------------------------------- 17
    heading("Delete the run — cascade removes its years, allocations, results")
    before = demo.counts()
    demo.call("DELETE", f"/api/runs/{run_id}", token=player_token, expect=204)
    demo.evidence(
        before,
        ("simulation_runs", "id = ?", (run_id,), "id, name"),
        ("simulation_years", "run_id = ?", (run_id,), "id, year_number"),
        ("year_allocations", "1=1", (), "COUNT(*) AS remaining_rows"),
        ("year_results", "1=1", (), "COUNT(*) AS remaining_rows"))
    print(f"  {DIM}One DELETE removed four tables' worth of rows, through "
          f"ON DELETE CASCADE declared in the schema.{OFF}")

    print()
    rule("═")
    print(f"{BOLD}{STEP[0]} operations shown, each with its database evidence.{OFF}")
    rule("═")


if __name__ == "__main__":
    main()

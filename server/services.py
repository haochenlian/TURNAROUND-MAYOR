"""Database persistence helpers shared by Future Scenario and Backtest routes."""

from engine import rules as game_rules
from models import db, SimulationYear, YearAllocation, YearResult


def normalize_allocation(value):
    """Return an engine-order allocation list or a plain-English error."""
    if isinstance(value, dict):
        unknown = set(value) - set(game_rules.DEPARTMENTS)
        missing = set(game_rules.DEPARTMENTS) - set(value)
        if unknown:
            return None, f"Unknown department(s): {', '.join(sorted(unknown))}."
        if missing:
            return None, f"Missing department(s): {', '.join(sorted(missing))}."
        value = [value[name] for name in game_rules.DEPARTMENTS]

    if not isinstance(value, list) or len(value) != len(game_rules.DEPARTMENTS):
        return None, (
            "allocation must contain one value for each department: "
            + ", ".join(game_rules.DEPARTMENTS)
            + "."
        )
    if any(
        isinstance(coins, bool)
        or not isinstance(coins, int)
        or coins < 0
        or coins > game_rules.DEPT_COIN_MAX
        for coins in value
    ):
        return None, (
            f"Every allocation must be a whole number from 0 to "
            f"{game_rules.DEPT_COIN_MAX}."
        )
    return list(value), None


def normalize_decision(body, year_number=None):
    allocation, error = normalize_allocation(body.get("allocation"))
    if error:
        return None, error
    decision = {
        "condition": body.get("condition"),
        "allocation": allocation,
        "eventId": body.get("eventId"),
        "eventChoice": body.get("eventChoice"),
    }
    if year_number is not None:
        decision["yearNumber"] = year_number
    return decision, None


def persist_year(run, decision, report):
    """Persist one decision and the exact engine report in the current transaction."""
    year = SimulationYear(
        run=run,
        year_number=report["year"],
        condition=decision["condition"],
        event_id=decision.get("eventId"),
        event_choice=decision.get("eventChoice"),
    )
    db.session.add(year)
    db.session.flush()

    year.allocations = [
        YearAllocation(
            department=department,
            coins=decision["allocation"][index],
        )
        for index, department in enumerate(game_rules.DEPARTMENTS)
    ]
    year.result = YearResult(
        population=report["population"],
        satisfaction=report["satisfaction"],
        revenue=report["revenue"],
        debt=report["debt"],
        backlog=report["backlog"],
        next_wallet_coins=report["nextCoins"],
        takeover=report["takeover"],
        report_json=report,
    )
    return year

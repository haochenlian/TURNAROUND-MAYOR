"""Turnaround Mayor — deterministic Future Scenario engine.

Pure functions: same input -> same output. No randomness, no AI, no hidden
mechanics. Every constant lives in rules.py, which mirrors the game bible.
The Historical Backtest will reuse `settle_year` with recorded Scranton inputs
instead of user choices.

Public API:
    start_state()                       -> the Year 0 city
    settle_year(state, year, condition, allocation, event_id, choice) -> (state, report)
    simulate(years)                     -> full run + endings, for the API

`settle_year` never mutates its input, which is what lets attribution.py run it
eight times from an identical starting state.

Yearly settlement order:
    1. department curves -> service scores (works also moves the backlog)
    2. lag queues deliver (housing t+1, education t+2)
    3. the year's external condition applies
    4. the drawn event applies
    5. satisfaction (weighted, education excluded)
    6. population responds
    7. backlog blowout check
    8. revenue -> obligations -> next year's playable budget -> distress check
"""
import copy

from . import events as E
from . import rules as R


def clamp(value, low, high):
    return max(low, min(high, value))


def start_state():
    return {
        "year": 0,
        "population": float(R.START["population"]),
        "scores": dict(R.START["scores"]),
        "debt": R.START["debt"],
        "fixed_costs": R.START["fixed_costs"],
        "backlog": R.START["backlog"],
        "tax_base_mult": 1.0,
        "revenue_index": 1.0,        # compounds with each year's condition, no rebound
        "revenue_penalty": 0.0,      # $M/yr permanently given up (e.g. asset sale)
        "interest_rate": R.INTEREST_RATE,
        "housing_queue": {},         # deliver_year -> score points
        "education_queue": {},       # deliver_year -> coin deviation e
        "payments": {},              # year -> $M obligation added to fixed costs
        "distress_years": 0,
        "last_revenue": None,
        "coins": None,
        "takeover": False,
    }


def _revenue(state):
    gross = (state["population"] / 10_000) * R.TAX_PER_10K \
        * state["tax_base_mult"] * state["revenue_index"]
    return max(0.0, gross - state["revenue_penalty"])


def _coins_from(revenue, state, extra_obligation=0.0):
    discretionary = (revenue - state["fixed_costs"] - extra_obligation
                     - state["debt"] * state["interest_rate"])
    coins = int(clamp(round(discretionary / R.COIN_VALUE), R.WALLET_MIN, R.WALLET_MAX))
    return coins, discretionary


def state_from_overrides(overrides=None):
    """Build a complete engine state from documented historical starting values.

    The public backtest API accepts readable camelCase fields and this function
    merges them into the engine's full internal state. Supplying ``revenue``
    calibrates the opening tax-base multiplier so Year 1 starts from the
    published revenue value instead of silently using Ashford's default.
    """
    state = start_state()
    values = overrides or {}
    field_map = {
        "population": "population",
        "debt": "debt",
        "fixedCosts": "fixed_costs",
        "backlog": "backlog",
        "taxBaseMult": "tax_base_mult",
        "revenueIndex": "revenue_index",
        "revenuePenalty": "revenue_penalty",
        "interestRate": "interest_rate",
    }
    for public_name, internal_name in field_map.items():
        if public_name in values:
            state[internal_name] = float(values[public_name])

    if isinstance(values.get("scores"), dict):
        for department in R.DEPARTMENTS:
            if department in values["scores"]:
                state["scores"][department] = float(values["scores"][department])

    if "revenue" in values:
        opening_revenue = float(values["revenue"])
        revenue_before_tax_base = (
            (state["population"] / 10_000)
            * R.TAX_PER_10K
            * state["revenue_index"]
        )
        if revenue_before_tax_base > 0:
            state["tax_base_mult"] = (
                opening_revenue + state["revenue_penalty"]
            ) / revenue_before_tax_base
        state["last_revenue"] = opening_revenue
    else:
        state["last_revenue"] = _revenue(state)
    return state


def starting_coins(state=None):
    state = state_from_overrides() if state is None else copy.deepcopy(state)
    if state.get("last_revenue") is None:
        state["last_revenue"] = _revenue(state)
    return _coins_from(state["last_revenue"], state)[0]


def balanced_plan(coins):
    """The null budget used for attribution and the 'Use balanced plan' button."""
    base, extra = divmod(coins, len(R.DEPARTMENTS))
    return [base + (1 if i < extra else 0) for i in range(len(R.DEPARTMENTS))]


def settle_year(state, year_number, condition, allocation, event_id=None, choice_id=None):
    """Run one fiscal year. Returns (new_state, report). Does not mutate `state`."""
    s = copy.deepcopy(state)
    cond = R.CONDITIONS[condition]
    alloc = dict(zip(R.DEPARTMENTS, allocation))
    scores = s["scores"]
    notes = []
    prev_population = s["population"]
    prev_scores = dict(scores)
    prev_backlog = s["backlog"]

    # Every movement gets a reason attached to it. Nothing in the report may
    # change without the screen being able to say why.
    ledger = {department: [] for department in R.DEPARTMENTS}
    backlog_ledger = []

    def moved(department, amount, why):
        if amount:
            ledger[department].append({"amount": round(amount, 2), "why": why})

    def backlog_moved(amount, why):
        if amount:
            backlog_ledger.append({"amount": round(amount, 2), "why": why})

    # 1. Department curves ---------------------------------------------------
    d = alloc["safety"] - R.BASELINE_COINS_PER_DEPT
    change = d * (R.SAFETY_CUT if d < 0 else R.SAFETY_ADD)
    scores["safety"] += change
    moved("safety", change, f"{alloc['safety']} coins instead of the 3-coin plan")

    if alloc["transit"] <= R.TRANSIT_COLLAPSE_AT:
        scores["transit"] += R.TRANSIT_COLLAPSE_PENALTY
        moved("transit", R.TRANSIT_COLLAPSE_PENALTY,
              f"{alloc['transit']} coins is below the minimum service level — riders left")
        notes.append("Transit fell below its minimum service level; ridership collapsed.")
    else:
        change = (alloc["transit"] - R.BASELINE_COINS_PER_DEPT) * R.TRANSIT_PER_COIN
        scores["transit"] += change
        moved("transit", change, f"{alloc['transit']} coins instead of the 3-coin plan")

    change = (alloc["works"] - R.BASELINE_COINS_PER_DEPT) * R.WORKS_SCORE_PER_COIN
    scores["works"] += change
    moved("works", change, f"{alloc['works']} coins instead of the 3-coin plan")
    backlog_change = -(alloc["works"] - R.BASELINE_COINS_PER_DEPT) * R.WORKS_BACKLOG_PER_COIN
    s["backlog"] = max(0.0, s["backlog"] + backlog_change)
    backlog_moved(backlog_change,
                  f"{alloc['works']} coins on Public Works"
                  f"{' — repairs you skipped pile up' if backlog_change > 0 else ' — repairs got done'}")

    fade = (R.SCORE_BASELINE - scores["parks"]) * R.PARKS_FADE
    scores["parks"] += fade
    moved("parks", fade, "last year's gains faded — parks need upkeep to hold")
    p = alloc["parks"] - R.BASELINE_COINS_PER_DEPT
    change = p * (R.PARKS_ADD if p > 0 else R.PARKS_CUT)
    scores["parks"] += change
    moved("parks", change, f"{alloc['parks']} coins instead of the 3-coin plan")

    edu_e = alloc["education"] - R.BASELINE_COINS_PER_DEPT
    scores["education"] += edu_e * R.EDU_SCORE_NOW
    moved("education", edu_e * R.EDU_SCORE_NOW,
          f"{alloc['education']} coins — programs change straight away")

    # 2. Lag queues ----------------------------------------------------------
    delivered_housing = s["housing_queue"].pop(year_number, 0)
    if delivered_housing:
        scores["housing"] += delivered_housing
        moved("housing", delivered_housing,
              f"housing funded in Year {year_number - R.HOUSING_LAG} finished construction")
        notes.append("Housing projects funded earlier finished construction this year.")
    h = alloc["housing"] - R.BASELINE_COINS_PER_DEPT
    if h:
        key = year_number + R.HOUSING_LAG
        s["housing_queue"][key] = s["housing_queue"].get(key, 0) + h * R.HOUSING_PER_COIN

    matured_e = s["education_queue"].pop(year_number, 0)
    if matured_e:
        scores["education"] += matured_e * R.EDU_SCORE_LAGGED
        moved("education", matured_e * R.EDU_SCORE_LAGGED,
              f"education funded in Year {year_number - R.EDU_LAG} reached students")
        s["tax_base_mult"] += clamp(matured_e * R.EDU_TAXBASE_PER_COIN,
                                    -R.EDU_TAXBASE_CAP, R.EDU_TAXBASE_CAP)
        notes.append("Education funding from two years ago is now improving student support "
                     "and education outcomes." if matured_e > 0 else
                     "Education cuts from two years ago are now reducing student support "
                     "and education outcomes.")
        notes.append("A smaller citywide tax-base effect has also begun.")
    if edu_e:
        key = year_number + R.EDU_LAG
        s["education_queue"][key] = s["education_queue"].get(key, 0) + edu_e

    # 3. External condition --------------------------------------------------
    s["revenue_index"] *= cond["revenue_mult"]
    if cond["fixed_growth"]:
        s["fixed_costs"] *= (1 + cond["fixed_growth"])
    if cond["extra_backlog"]:
        s["backlog"] += cond["extra_backlog"]
        backlog_moved(cond["extra_backlog"], "climate stress made upkeep more expensive")

    # 4. Drawn event ---------------------------------------------------------
    effects, event_headline, event_detail = E.effects_for(event_id, choice_id, s, condition)
    event_sat = effects.get("satisfaction_delta", 0)
    cash_cost = effects.get("cash_cost", 0.0)          # hits this year's wallet
    s["debt"] += effects.get("debt_cost", 0.0)         # capital damage is financed
    year_revenue_mult = effects.get("revenue_mult", 1.0)
    for dept, delta in effects.get("score_deltas", {}).items():
        scores[dept] += delta
        moved(dept, delta, f"the event you drew: {event_headline}")
    if effects.get("backlog_delta"):
        backlog_moved(effects["backlog_delta"], f"the event you drew: {event_headline}")
    s["backlog"] = max(0.0, s["backlog"] + effects.get("backlog_delta", 0.0))
    s["debt"] = max(0.0, s["debt"] + effects.get("debt_delta", 0.0))
    s["revenue_penalty"] += effects.get("revenue_delta_perm", 0.0)
    if "interest_rate_set" in effects:
        s["interest_rate"] = effects["interest_rate_set"]
    if "payment_plan" in effects:
        amount, span = effects["payment_plan"]
        for offset in range(span):
            key = year_number + offset
            s["payments"][key] = s["payments"].get(key, 0.0) + amount
    if event_headline and not E.is_no_event(event_id):
        notes.append(event_headline + (f" {event_detail}" if event_detail else ""))

    for key in scores:
        scores[key] = clamp(scores[key], R.SCORE_MIN, R.SCORE_MAX)

    # 5. Satisfaction (education deliberately excluded) ----------------------
    satisfaction = sum(scores[dept] * w for dept, w in R.SATISFACTION_WEIGHTS.items())
    satisfaction += cond["sat_drift"] + event_sat
    satisfaction = clamp(satisfaction, 0, 100)

    # 6. Population ----------------------------------------------------------
    pop_change = clamp((satisfaction - R.SATISFACTION_NEUTRAL) * R.POP_PER_SAT_POINT,
                       -R.POP_CHANGE_CAP, R.POP_CHANGE_CAP) + cond["pop_bonus"]
    s["population"] *= (1 + pop_change)

    # 7. Backlog blowout (deterministic) -------------------------------------
    blowout = s["backlog"] >= R.BLOWOUT_THRESHOLD
    emergency_cost = 0.0
    if blowout:
        emergency_cost = R.BLOWOUT_CHUNK * R.BLOWOUT_COST_MULT
        s["backlog"] = max(0.0, s["backlog"] - R.BLOWOUT_CHUNK)
        scores["works"] = clamp(scores["works"] - R.BLOWOUT_WORKS_HIT, R.SCORE_MIN, R.SCORE_MAX)
        moved("works", -R.BLOWOUT_WORKS_HIT, "deferred maintenance failed and roads broke")
        backlog_moved(-R.BLOWOUT_CHUNK, "the failed section was finally repaired")
        # Emergency capital repair is bonded, like a real one: it lands on the balance
        # sheet and then squeezes the wallet through interest, year after year.
        s["debt"] += emergency_cost
        notes.append(f"Deferred maintenance failed: a ${emergency_cost:.0f}M emergency repair — "
                     f"four times the skipped upkeep — had to be financed.")

    # 8. Money ---------------------------------------------------------------
    revenue = _revenue(s) * year_revenue_mult
    s["last_revenue"] = revenue
    obligation = s["payments"].pop(year_number, 0.0)
    interest = s["debt"] * s["interest_rate"]
    next_coins, discretionary = _coins_from(revenue, s, obligation + cash_cost)

    floor = R.WALLET_MIN * R.COIN_VALUE
    borrowed = 0.0
    if discretionary < floor:
        borrowed = round(floor - discretionary, 2)
        s["debt"] += borrowed
        s["distress_years"] += 1
        notes.append(f"The city borrowed ${borrowed:.1f}M just to fund minimum services next year.")
    else:
        s["distress_years"] = 0

    if s["distress_years"] >= R.DISTRESS_YEARS_TO_TAKEOVER:
        s["takeover"] = True
        notes.append("A second straight year of borrowing for basic services. "
                     "The state has taken over Ashford's finances.")

    s["year"] = year_number
    s["coins"] = next_coins

    report = {
        "year": year_number,
        "condition": condition,
        "conditionLabel": cond["label"],
        "allocations": list(allocation),
        "event": {
            "id": event_id, "choice": choice_id,
            "headline": event_headline, "detail": event_detail,
            "isNoEvent": E.is_no_event(event_id),
        },
        "scores": {dept: round(scores[dept], 1) for dept in R.DEPARTMENTS},
        # Why every department moved, and by how much. The clamp difference is
        # recorded too, so the parts always reconcile with the printed score.
        "scoreChanges": {
            dept: {
                "from": round(prev_scores[dept], 1),
                "to": round(scores[dept], 1),
                "total": round(scores[dept] - prev_scores[dept], 1),
                "parts": ledger[dept] + (
                    [{"amount": round(scores[dept] - prev_scores[dept]
                                      - sum(part["amount"] for part in ledger[dept]), 2),
                      "why": "held at the limit of the 0-100 scale"}]
                    if abs(scores[dept] - prev_scores[dept]
                           - sum(part["amount"] for part in ledger[dept])) > 0.05 else []),
            }
            for dept in R.DEPARTMENTS
        },
        "backlogChange": {
            "from": round(prev_backlog, 2),
            "to": round(s["backlog"], 2),
            "total": round(s["backlog"] - prev_backlog, 2),
            "parts": backlog_ledger,
        },
        # What this year's money locked in for later, so nothing arrives unannounced.
        "queued": (
            [{"arrives": key, "detail": f"{'+' if value > 0 else ''}{value} points of housing "
                                       f"service in Year {key}"}
             for key, value in sorted(s["housing_queue"].items()) if value]
            + [{"arrives": key,
                "detail": f"{'+' if value > 0 else ''}{value * R.EDU_SCORE_LAGGED} points of "
                          f"education and "
                          f"{'+' if value > 0 else ''}"
                          f"{clamp(value * R.EDU_TAXBASE_PER_COIN, -R.EDU_TAXBASE_CAP, R.EDU_TAXBASE_CAP) * 100:.1f}% "
                          f"tax base in Year {key}"}
               for key, value in sorted(s["education_queue"].items()) if value]
            + [{"arrives": key, "detail": f"${value:.0f}M court-ordered payment in Year {key}"}
               for key, value in sorted(s["payments"].items()) if value]
        ),
        "satisfaction": round(satisfaction, 1),
        "population": int(round(s["population"])),
        "populationChangePct": round((s["population"] / prev_population - 1) * 100, 2),
        "taxBaseMult": round(s["tax_base_mult"], 4),
        "revenueIndex": round(s["revenue_index"], 4),
        "revenue": round(revenue, 2),
        "fixedCosts": round(s["fixed_costs"], 2),
        "obligation": round(obligation, 2),
        "cashCost": round(cash_cost, 2),
        "interest": round(interest, 2),
        "interestRate": s["interest_rate"],
        "discretionary": round(discretionary, 2),
        "nextCoins": next_coins,
        "debt": round(s["debt"], 2),
        "backlog": round(s["backlog"], 2),
        "blowout": blowout,
        "emergencyCost": emergency_cost,
        "borrowed": borrowed,
        "distressYears": s["distress_years"],
        "takeover": s["takeover"],
        "notes": notes,
    }
    return s, report


# --- Full run ---------------------------------------------------------------

def validate(years):
    if not isinstance(years, list) or len(years) > R.YEARS:
        return f"Expected a list of at most {R.YEARS} years."
    for index, entry in enumerate(years):
        if not isinstance(entry, dict):
            return f"Year {index + 1} must be an object."
        if entry.get("condition") not in R.CONDITIONS:
            return f"Year {index + 1} has an unknown condition."
        alloc = entry.get("allocation")
        if (not isinstance(alloc, list) or len(alloc) != len(R.DEPARTMENTS)
                or any((not isinstance(c, int)) or c < 0 or c > R.DEPT_COIN_MAX for c in alloc)):
            return (f"Year {index + 1} needs {len(R.DEPARTMENTS)} whole coin values "
                    f"between 0 and {R.DEPT_COIN_MAX}.")
        event_id = entry.get("eventId")
        if event_id and not E.is_no_event(event_id) and event_id not in E.BY_ID:
            return f"Year {index + 1} refers to an unknown event."
    return None


def simulate(years, with_attribution=True, initial_state=None):
    error = validate(years)
    if error:
        return {"error": error}

    from .attribution import attribute_year  # local import: avoids a cycle

    state = state_from_overrides(initial_state)
    coins = starting_coins(state)
    opening_coins = coins
    reports = []

    for index, entry in enumerate(years):
        year_number = index + 1
        alloc = entry["allocation"]
        if sum(alloc) != coins:
            return {"error": f"Year {year_number} must spend exactly {coins} coins "
                             f"(got {sum(alloc)}).",
                    "expectedCoins": coins, "year": year_number}
        condition = entry["condition"]
        event_id = entry.get("eventId")
        choice_id = entry.get("eventChoice")

        before = state
        state, report = settle_year(before, year_number, condition, alloc, event_id, choice_id)
        if with_attribution:
            report["attribution"] = attribute_year(
                before, year_number, condition, alloc, event_id, choice_id, coins)
        reports.append(report)
        coins = report["nextCoins"]
        if state["takeover"]:
            break

    finished = state["takeover"] or len(reports) == R.YEARS
    result = {
        "startCoins": opening_coins,
        "years": reports,
        "next": None if finished else {
            "year": len(reports) + 1,
            "coins": coins,
            "eligibleEvents": E.eligible_ids(state, R.NULL_CONDITION),
        },
        "final": _ending(reports, state) if finished and reports else None,
    }
    return result


def term_performance(last):
    """What the term actually delivered, visible inside five years.

    Nothing unrealized is smuggled in here: pending education effects belong to
    the Legacy rating, not to this one.
    """
    pop_change = clamp((last["population"] / R.START["population"] - 1) * 100,
                       -R.TERM_POP_CAP, R.TERM_POP_CAP)
    tax_change = clamp((last["taxBaseMult"] - 1) * 100,
                       -R.TERM_TAXBASE_CAP, R.TERM_TAXBASE_CAP)
    avg_score = sum(last["scores"].values()) / len(last["scores"])
    score = (last["satisfaction"] * R.TERM_W_SAT
             + avg_score * R.TERM_W_DEPTS
             + pop_change
             + tax_change
             - max(0.0, last["debt"] - R.TERM_DEBT_FREE) * R.TERM_DEBT_PENALTY)
    # A tiny epsilon keeps published one-decimal scores identical across
    # Python versions when a binary float lands immediately below x.x5.
    return round(score + 1e-9, 1), {
        "satisfaction": last["satisfaction"],
        "serviceAverage": round(avg_score, 1),
        "populationChangePct": round(pop_change, 2),
        "taxBaseChangePct": round(tax_change, 2),
        "debt": last["debt"],
    }


def long_term_legacy(last, state):
    """The city and the unmatured investments handed to the next administration.

    This rewards the condition the city is actually in — not how much money was
    spent on education.
    """
    pending_e = sum(state["education_queue"].values())
    pending_taxbase = sum(
        clamp(e * R.EDU_TAXBASE_PER_COIN, -R.EDU_TAXBASE_CAP, R.EDU_TAXBASE_CAP) * 100
        for e in state["education_queue"].values()
    )
    realized_taxbase = (state["tax_base_mult"] - 1) * 100

    score = (R.LEGACY_BASE
             + (last["scores"]["education"] - R.SCORE_BASELINE) * R.LEGACY_W_EDU_SCORE
             + pending_e * R.LEGACY_W_PENDING_EDU
             + (realized_taxbase + pending_taxbase) * R.LEGACY_W_TAXBASE
             - (state["backlog"] - R.START["backlog"]) * R.LEGACY_W_BACKLOG
             - max(0.0, state["debt"] - R.START["debt"]) * R.LEGACY_W_DEBT
             - max(0.0, state["fixed_costs"] - R.START["fixed_costs"]) * R.LEGACY_W_FIXED)
    return round(score + 1e-9, 1), {
        "educationCapacity": last["scores"]["education"],
        "pendingEducationCoins": round(pending_e, 2),
        "pendingTaxBasePct": round(pending_taxbase, 3),
        "realizedTaxBasePct": round(realized_taxbase, 3),
        "backlog": round(state["backlog"], 2),
        "debt": round(state["debt"], 2),
        "fixedCosts": round(state["fixed_costs"], 2),
    }


def _delayed_effects(state):
    """Plain-language list of what is still in the pipeline after Year 5."""
    items = []
    for deliver_year, e in sorted(state["education_queue"].items()):
        if not e:
            continue
        pct = clamp(e * R.EDU_TAXBASE_PER_COIN, -R.EDU_TAXBASE_CAP, R.EDU_TAXBASE_CAP) * 100
        items.append({
            "source": f"Education funding from Year {deliver_year - R.EDU_LAG}",
            "detail": (f"{'Improves' if e > 0 else 'Weakens'} student support and outcomes, and "
                       f"{'adds' if e > 0 else 'removes'} about {abs(pct):.1f}% of tax base"),
            "arrives": f"Year {deliver_year}",
        })
    for deliver_year, points in sorted(state["housing_queue"].items()):
        if points:
            items.append({
                "source": f"Housing funding from Year {deliver_year - R.HOUSING_LAG}",
                "detail": f"{'Adds' if points > 0 else 'Removes'} {abs(points)} points of housing service",
                "arrives": f"Year {deliver_year}",
            })
    for deliver_year, amount in sorted(state["payments"].items()):
        if amount:
            items.append({
                "source": "Court-ordered back pay",
                "detail": f"{money_str(amount)} still owed, charged to fixed costs",
                "arrives": f"Year {deliver_year}",
            })
    if state["backlog"] > R.START["backlog"]:
        items.append({
            "source": "Maintenance backlog",
            "detail": (f"{money_str(state['backlog'])} of deferred work, which costs about "
                       f"{money_str(state['backlog'] * R.BLOWOUT_COST_MULT)} once it fails"),
            "arrives": "Whenever it breaks",
        })
    return items


def money_str(value):
    return f"${value:.1f}M"


def one_thing_to_change(reports, state, term_good, legacy_good):
    """One concrete instruction, in the plainest words we can manage.

    A player who loses and cannot tell what to do differently just stops. This
    looks at what the run actually did and names the single biggest lever.
    """
    years = len(reports)
    avg = {department: sum(r["allocations"][index] for r in reports) / years
           for index, department in enumerate(R.DEPARTMENTS)}
    def coins_str(n):
        return f"{n:.0f} coin" + ("" if round(n) == 1 else "s")

    if state["takeover"]:
        return ("The city ran out of money two years in a row.",
                "Keep Public Safety and Public Works near 4 coins. "
                "People stay, taxes keep coming in, and the wallet stops shrinking.")

    if not legacy_good and avg["education"] < 3:
        return (f"Education got about {coins_str(avg['education'])} a year.",
                "Give Education 3 coins every year. It is the only thing that keeps "
                "paying after you leave, and it is what the second score measures.")

    if not legacy_good and state["backlog"] > R.START["backlog"]:
        return (f"You left {money_str(state['backlog'])} of repairs undone.",
                "Keep Public Works at 4 coins. Anything less and the unfixed work piles up, "
                "and the next mayor pays four times as much for it.")

    if not term_good and avg["safety"] < 4:
        return (f"Public Safety got about {coins_str(avg['safety'])} a year.",
                "Try 4 or 5 coins on Public Safety. Cutting it hurts far more than "
                "adding to it helps, and residents feel it straight away.")

    if not term_good and avg["transit"] <= 1.5:
        return ("Transit spent the run below its minimum.",
                "Never drop Transit below 2 coins. Under that, buses stop being useful "
                "at all and riders leave for good.")

    if not term_good:
        return ("Residents did not feel a recovery.",
                "Put 4 to 5 coins into Public Safety and Public Works, and take them "
                "from Parks and Housing. Those two are what people notice first.")

    if not legacy_good:
        return ("The city you handed over was weaker than the one you ran.",
                "Hold Education at 3 coins and Public Works at 4. Both cost you "
                "nothing visible now and are exactly what the second score looks at.")

    return ("You cleared both marks.",
            "Try the same city under Slowdown or High Inflation and see if the plan "
            "still holds.")


def _ending(reports, state):
    last = reports[-1]
    series = {
        "population": [r["population"] for r in reports],
        "satisfaction": [r["satisfaction"] for r in reports],
        "debt": [r["debt"] for r in reports],
        "coins": [r["nextCoins"] for r in reports],
    }
    path = [{"year": r["year"], "condition": r["conditionLabel"],
             "event": r["event"]["headline"]} for r in reports]
    term_score, term_detail = term_performance(last)
    legacy_score, legacy_detail = long_term_legacy(last, state)

    common = {
        "termScore": term_score,
        "termDetail": term_detail,
        "termPassMark": R.TERM_GOOD,
        "legacyScore": legacy_score,
        "legacyDetail": legacy_detail,
        "legacyPassMark": R.LEGACY_GOOD,
        "delayedEffects": _delayed_effects(state),
        "series": series,
        "assumptionPath": path,
        "scoreNote": ("The Term Score measures results visible within five years. The Legacy "
                      "Rating evaluates the conditions and delayed investments passed to the "
                      "next administration."),
    }

    if state["takeover"]:
        problem, fix = one_thing_to_change(reports, state, False, False)
        return {**common, "ending": "takeover", "title": "State Takeover",
                "termGood": False, "legacyGood": False,
                "advice": {"problem": problem, "fix": fix},
                "summary": (f"By Year {last['year']} the city could not fund basic services two "
                            "years running without borrowing. Pennsylvania stepped in, and the "
                            "budget stopped being yours to write.")}

    term_good = term_score >= R.TERM_GOOD
    legacy_good = legacy_score >= R.LEGACY_GOOD
    ending, title, summary = R.ENDINGS[(term_good, legacy_good)]
    problem, fix = one_thing_to_change(reports, state, term_good, legacy_good)
    return {**common, "ending": ending, "title": title,
            "termGood": term_good, "legacyGood": legacy_good, "summary": summary,
            "advice": {"problem": problem, "fix": fix}}

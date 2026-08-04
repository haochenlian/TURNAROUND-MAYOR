"""Turnaround Mayor — game bible constants (single source of truth in code).

Every value here mirrors docs/系数依据表-v0.md and
docs/Future-Scenario-设计方案-v1.md. Directions and curve shapes are sourced;
magnitudes are calibrated teaching values and are labeled as simplified
assumptions. Do NOT change a number here without updating the bible (and the
website copy that quotes it).

Money model (2026-07-26): Ashford is at Scranton's real order of magnitude, but
the player only controls the discretionary slice.

    Annual budget                          $113M   real: $113,170,111.88 (2025)
      personnel · health · pension · FICA   -$73M   real: $72,783,648.04 (64.3%)
      interest and debt service             -$11M   real: $10,629,020.93 (9.4%)
      rigid operations (utilities, fuel...) -$11M   simplified assumption
      -------------------------------------------
      discretionary                          $18M   = 18 coins = ~16%
"""

import threading
from contextlib import contextmanager

DEPARTMENTS = ["safety", "transit", "works", "parks", "housing", "education"]

# Held while module constants are swapped for an alternate rule version.
_SWAP_LOCK = threading.RLock()


def coin_preview(department, coins):
    """What one department's own score does at this coin count, vs the 3-coin plan.

    The play screen shows this live so the curve is learned by playing rather
    than by reading the methodology page. It reproduces the same arithmetic the
    engine uses, so the two can never drift apart — see simulate.settle_year.

    Returns (score_delta, plain_english_note). Delayed departments report the
    year their effect lands instead of a same-year number.
    """
    d = coins - BASELINE_COINS_PER_DEPT
    if department == "safety":
        delta = d * (SAFETY_CUT if d < 0 else SAFETY_ADD)
        return delta, ("cutting costs more than adding gains" if d < 0
                       else "each extra coin helps a little less" if d > 0 else None)
    if department == "transit":
        if coins <= TRANSIT_COLLAPSE_AT:
            return TRANSIT_COLLAPSE_PENALTY, "below the minimum — riders leave altogether"
        return d * TRANSIT_PER_COIN, None
    if department == "works":
        backlog = -d * WORKS_BACKLOG_PER_COIN
        note = (f"backlog grows ${abs(backlog):.0f}M" if backlog > 0
                else f"backlog falls ${abs(backlog):.0f}M" if backlog < 0
                else "backlog holds steady")
        return d * WORKS_SCORE_PER_COIN, note
    if department == "parks":
        delta = d * (PARKS_ADD if d > 0 else PARKS_CUT)
        return delta, "gains fade back each year unless you keep paying"
    if department == "housing":
        return 0, (f"{'+' if d > 0 else ''}{d * HOUSING_PER_COIN} points, but not until next year"
                   if d else "no change queued for next year")
    if department == "education":
        pct = max(-EDU_TAXBASE_CAP, min(EDU_TAXBASE_CAP, d * EDU_TAXBASE_PER_COIN)) * 100
        return d * EDU_SCORE_NOW, (
            f"in Year 3: {'+' if d > 0 else ''}{d * EDU_SCORE_LAGGED} points and "
            f"{'+' if pct > 0 else ''}{pct:.1f}% tax base, permanently" if d
            else "no long-term change queued")
    return 0, None


def coin_previews():
    """Every department at every legal coin count, for the client to display."""
    return {
        department: [
            {"coins": coins,
             "delta": coin_preview(department, coins)[0],
             "note": coin_preview(department, coins)[1]}
            for coins in range(DEPT_COIN_MAX + 1)
        ]
        for department in DEPARTMENTS
    }

COIN_VALUE = 1.0                     # $M per coin
BASELINE_COINS_PER_DEPT = 3          # the balanced reference plan (NOT a per-dept
                                     # "maintenance level": real Scranton spends
                                     # $28.9M on Police vs $2.0M on Parks)
WALLET_MIN, WALLET_MAX = 8, 26       # playable-budget clamp (coins)
DEPT_COIN_MAX = 8                    # per-department cap per year
YEARS = 5

START = {
    "population": 76_000,            # aligned to Scranton 2020 Census (76,328)
    "scores": {d: 52 for d in DEPARTMENTS},  # 50 = typical US small city
    "debt": 140.0,                   # $M — principal is a simplified assumption,
                                     # chosen so interest matches the real 9.4% share
    "fixed_costs": 84.0,             # $M/yr — personnel $73M + rigid operations $11M
    "backlog": 15.0,                 # $M inherited deferred maintenance
}

INTEREST_RATE = 0.08
TAX_PER_10K = 14.9                   # $M revenue per 10,000 residents
# Self-consistency: 7.6 * 14.9 - 84.0 - 0.08*140 = 18.04 ≈ 18 coins at start.

# --- Department curves (points on a 0-100 service score, vs the 3-coin reference) ---
SAFETY_CUT, SAFETY_ADD = 5, 3        # cut 1 coin = -5, add 1 coin = +3
TRANSIT_COLLAPSE_AT = 1
TRANSIT_COLLAPSE_PENALTY = -12
TRANSIT_PER_COIN = 3
WORKS_SCORE_PER_COIN = 2
WORKS_BACKLOG_PER_COIN = 1.0         # $M backlog added (below 3) / removed (above 3)
PARKS_FADE = 0.30                    # reverts 30% toward baseline each year first
PARKS_ADD, PARKS_CUT = 4, 3
HOUSING_PER_COIN = 3                 # lands the FOLLOWING year (t+1, "Year 2")
HOUSING_LAG = 1

# Education pathway (formal rule, 2026-07-26). e = education coins - 3.
#   same year : score += e * EDU_SCORE_NOW      (program coverage, staffing capacity)
#   year t+2  : score += e * EDU_SCORE_LAGGED   (student support and outcomes)
#   year t+2  : tax base += clamp(e * EDU_TAXBASE_PER_COIN, +/- EDU_TAXBASE_CAP)
# Education never enters resident satisfaction. NBER w20118 supports the long-term
# DIRECTION of the effect, NOT the two-year lag — that lag is a simplified setting
# so a long-run effect fits inside a five-year model.
EDU_SCORE_NOW = 1
EDU_SCORE_LAGGED = 2
EDU_TAXBASE_PER_COIN = 0.005
EDU_TAXBASE_CAP = 0.015
EDU_LAG = 2

SCORE_MIN, SCORE_MAX = 5, 95
SCORE_BASELINE = 52

# --- Shared-variable linkage (two-layer causality) ---
SATISFACTION_WEIGHTS = {             # education deliberately excluded (sums to 1.00)
    "safety": 0.30, "works": 0.25, "parks": 0.20, "transit": 0.15, "housing": 0.10,
}
SATISFACTION_NEUTRAL = 55
POP_PER_SAT_POINT = 0.002
POP_CHANGE_CAP = 0.015

# --- Deterministic backlog blowout (no randomness) ---
BLOWOUT_THRESHOLD = 20.0             # $M backlog
BLOWOUT_CHUNK = 5.0                  # oldest $5M of deferred work fails...
BLOWOUT_COST_MULT = 4                # ...at literally 4x -> $20M emergency repair
BLOWOUT_WORKS_HIT = 12

# --- Distress / state takeover (cash-flow rule, replaces the debt ratio) ---
# A "distress year" is one where the city cannot fund even the minimum playable
# budget without borrowing. Two consecutive distress years -> state takeover.
# This mirrors how PA Act 47 distress is actually assessed (operating deficits
# and cash flow), not a debt-to-revenue ratio.
DISTRESS_YEARS_TO_TAKEOVER = 2

# --- Annual external conditions (user picks one PER YEAR) ---
# Coefficients are ~4x smaller than a naive reading would suggest, because the
# discretionary wallet is only ~16% of revenue: a 1% revenue change moves the
# wallet ~4.2x harder than it did in the old small-city model. The amplification
# is real (thin discretionary margins are exactly why distressed cities are
# fragile); the coefficients are sized so the game stays playable.
CONDITIONS = {
    "baseline": {
        "label": "Baseline",
        "blurb": "No additional economic shock.",
        "revenue_mult": 1.00, "sat_drift": 0, "pop_bonus": 0.000,
        "fixed_growth": 0.000, "extra_backlog": 0.0,
    },
    "slowdown": {
        "label": "Slowdown",
        "blurb": "Lower revenue and more service pressure.",
        "revenue_mult": 0.99, "sat_drift": -1, "pop_bonus": 0.000,
        "fixed_growth": 0.000, "extra_backlog": 0.0,
    },
    "growth": {
        "label": "Regional Growth",
        "blurb": "Stronger jobs and local revenue.",
        "revenue_mult": 1.01, "sat_drift": 0, "pop_bonus": 0.003,
        "fixed_growth": 0.000, "extra_backlog": 0.0,
    },
    "inflation": {
        "label": "High Inflation",
        "blurb": "Higher fixed costs carry into future years.",
        "revenue_mult": 1.00, "sat_drift": 0, "pop_bonus": 0.000,
        "fixed_growth": 0.015, "extra_backlog": 0.0,
    },
    "climate": {
        "label": "Climate Stress",
        "blurb": "Harsher weather raises upkeep costs and flood risk.",
        "revenue_mult": 1.00, "sat_drift": 0, "pop_bonus": 0.000,
        "fixed_growth": 0.000, "extra_backlog": 1.0,
    },
}
NULL_CONDITION = "baseline"          # the "off" state for attribution

# --- Ending: two independent verdicts, never merged into one number ---
#
# A single score would have the system formally declare that defunding education
# is the optimal strategy. It is true that zeroing education can produce the best
# FIVE-YEAR result — but that same run cannot also be called a durable recovery.
#
#   Term Performance  what your term actually delivered, visible within 5 years
#   Long-Term Legacy  the city and the unmatured investments you hand over
#
# Nothing unrealized is smuggled into the Term Score, and Legacy rewards the
# city's real condition, not how much money was spent on education.
TERM_W_SAT, TERM_W_DEPTS = 0.4, 0.4
TERM_POP_CAP = 10
TERM_TAXBASE_CAP = 5                 # realized tax-base change %, capped
TERM_DEBT_FREE = 140.0
TERM_DEBT_PENALTY = 0.1

LEGACY_BASE = 50
LEGACY_W_EDU_SCORE = 0.6             # per point of Year 5 education service vs 52
LEGACY_W_PENDING_EDU = 3.0           # per coin-deviation still in the lag queue
LEGACY_W_TAXBASE = 3.0               # per % of tax base, realized and pending
LEGACY_W_BACKLOG = 1.0               # per $M above/below the inherited $15M
LEGACY_W_DEBT = 0.15                 # per $M above the inherited $140M
LEGACY_W_FIXED = 0.5                 # per $M of permanent fixed-cost growth

# Calibrated from a full 21,652-strategy sweep (baseline conditions, no events):
#   Term   min 8.8  p25 23.7  median 28.3  p75 36.3  p90 44.1  max 52.7
#   Legacy min -20.3 p25 11.8 median 44.0  p75 73.1  p90 93.1  max 137.3
# TERM_GOOD sits at the 80th percentile, LEGACY_GOOD just above the median, which
# makes every quadrant reachable: 5% Durable, 15% Short-Term Win, 40% Foundation
# Laid, 40% Failed. Thresholds were measured, not guessed.
TERM_GOOD = 38.7
LEGACY_GOOD = 50.0

ENDINGS = {
    (True, True): ("durable", "Durable Turnaround",
                   "You improved the city during your term and handed the next administration a "
                   "stronger position than the one you inherited."),
    (True, False): ("short-term", "Short-Term Win",
                    "You improved the city during your term, but left weaker education capacity "
                    "and fewer long-term gains for the next administration."),
    (False, True): ("foundation", "Foundation Laid",
                    "Voters did not feel a recovery in five years, but you leave behind capacity "
                    "and investments that mature after your term ends."),
    (False, False): ("failed", "Failed Turnaround",
                     "Five years of hard choices left the city no better off now, and no better "
                     "positioned for later."),
}

# How hard is this really? Measured, not claimed. `python -m engine.sweep` plays
# 400 random-but-legal budgets under a plain Baseline year with no events, so the
# figure describes the rules and not a run of bad luck. Shown to the player only
# AFTER a run ends — before, it would be an answer key.
ODDS_SAMPLE = 400
OUTCOME_ODDS = {
    "durable": 6.2,
    "short-term": 13.2,
    "foundation": 39.0,
    "failed": 41.2,
    "takeover": 0.2,
}

# The same four budgets a person might actually think of, played out. This is the
# part that matters: random play is a coin flip, deliberate play is not.
REFERENCE_RUNS = [
    {"label": "Split it evenly, 3 coins each", "plan": [3, 3, 3, 3, 3, 3],
     "term": 30.0, "legacy": 48.0, "ending": "failed"},
    {"label": "Protect safety, cut education to 0", "plan": [6, 5, 5, 1, 1, 0],
     "term": 51.2, "legacy": 13.2, "ending": "short-term"},
    {"label": "Steady, and never cut education", "plan": [4, 4, 4, 2, 1, 3],
     "term": 41.6, "legacy": 55.0, "ending": "durable"},
    {"label": "Safety + works, education held at 3", "plan": [5, 3, 4, 2, 1, 3],
     "term": 46.6, "legacy": 55.0, "ending": "durable"},
]

WINNING_RECIPE = (
    "Public Safety and Public Works get 4 to 5 coins each. Education never drops "
    "below 3. Parks and Housing get cut to 1 or 2. That is the whole trick."
)


# ---------------------------------------------------------------------------
# Editable coefficients — the surface the admin "bible editor" is allowed to touch.
#
# Only these. Not DEPARTMENTS, not ENDINGS, not the published odds: those are
# structure and measured output, and letting an admin type over them would make
# the game incoherent rather than differently balanced. Every entry names the
# unit so the admin form can label the field without hardcoding anything.
# ---------------------------------------------------------------------------
EDITABLE = {
    "INTEREST_RATE": "share of debt paid as interest each year",
    "TAX_PER_10K": "$M of tax collected per 10,000 residents",
    "SAFETY_CUT": "service points lost per coin cut below the 3-coin plan",
    "SAFETY_ADD": "service points gained per coin added above the 3-coin plan",
    "TRANSIT_COLLAPSE_AT": "coins at or below which transit collapses",
    "TRANSIT_COLLAPSE_PENALTY": "service points lost when transit collapses",
    "TRANSIT_PER_COIN": "service points per coin",
    "WORKS_SCORE_PER_COIN": "service points per coin",
    "WORKS_BACKLOG_PER_COIN": "$M of backlog cleared or added per coin",
    "PARKS_FADE": "share of the gap to baseline that fades back each year",
    "PARKS_ADD": "service points per coin added",
    "PARKS_CUT": "service points lost per coin cut",
    "HOUSING_PER_COIN": "service points per coin, delivered the next year",
    "HOUSING_LAG": "years before housing money is felt",
    "EDU_SCORE_NOW": "service points per coin, felt immediately",
    "EDU_SCORE_LAGGED": "service points per coin, felt after the lag",
    "EDU_TAXBASE_PER_COIN": "share of tax base gained per coin",
    "EDU_TAXBASE_CAP": "maximum share of tax base a single year can move",
    "EDU_LAG": "years before education outcomes appear",
    "SATISFACTION_NEUTRAL": "satisfaction level at which population holds steady",
    "POP_PER_SAT_POINT": "share of population moved per satisfaction point",
    "POP_CHANGE_CAP": "maximum share of population that can move in one year",
    "BLOWOUT_THRESHOLD": "$M of backlog at which deferred work starts failing",
    "BLOWOUT_CHUNK": "$M of the oldest deferred work that fails at once",
    "BLOWOUT_COST_MULT": "how many times more an emergency repair costs",
    "BLOWOUT_WORKS_HIT": "service points lost when deferred work fails",
    "DISTRESS_YEARS_TO_TAKEOVER": "consecutive shortfall years before the state steps in",
    "TERM_GOOD": "term score needed to pass",
    "LEGACY_GOOD": "legacy score needed to pass",
}


def defaults():
    """The coefficient values as written in this file. Version 1 of the bible."""
    return {key: globals()[key] for key in EDITABLE}


@contextmanager
def using(overrides):
    """Run the engine with a different rule version, then put it back.

    The engine reads these as module constants, which is what makes it a set of
    plain readable formulas rather than a config-passing maze. To let an admin
    publish a new version without unpicking that, the constants are swapped for
    the duration of one simulation and restored in a finally block. The lock
    means two requests can never see each other's values.

    Determinism is unchanged: a run is deterministic *given a rule version*, and
    the version id is recorded with the run so any result can be reproduced.
    """
    if not overrides:
        yield
        return
    unknown = set(overrides) - set(EDITABLE)
    if unknown:
        raise ValueError(f"Not editable: {', '.join(sorted(unknown))}")
    with _SWAP_LOCK:
        previous = {key: globals()[key] for key in overrides}
        globals().update(overrides)
        try:
            yield
        finally:
            globals().update(previous)

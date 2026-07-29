"""Turnaround Mayor — the event deck.

Three rules, all of them load-bearing:

1. FULLY DISCLOSED. The whole deck is shown to the user before a run starts.
   Nothing here is hidden, so `GET /api/events` serves this file's public view.

2. THE DRAW HAPPENS OUTSIDE THE ENGINE. The client draws from the eligible
   pool with a seeded RNG and passes the chosen card id in as an input. The
   engine stays a pure deterministic function, so the Historical Backtest can
   feed it the recorded history instead of a draw.

3. EVERY CARD IS BASED ON SOMETHING THAT ACTUALLY HAPPENED IN SCRANTON, with
   the real figure and source recorded next to the game effect.

Big financial cards are gated by `eligible(state)` so the run is not decided by
luck: a city only gets an asset-sale offer when it is distressed, only gets a
rating upgrade when its books are in order, and only gets federal rescue money
during a downturn or crisis.

Effect keys an event may use (all optional):
    debt_delta            $M added to (or removed from) debt
    backlog_delta         $M added to (or removed from) the maintenance backlog
    satisfaction_delta    points, applied to this year's satisfaction
    score_deltas          {department: points}
    revenue_mult          multiplies THIS YEAR's revenue only
    revenue_delta_perm    $M/yr removed from revenue permanently
    interest_rate_set     new interest rate, permanent
    cash_cost             $M paid out of THIS YEAR's operating budget
    debt_cost             $M of capital damage, financed (added to debt, not the wallet)
    payment_plan          (amount_per_year, years) added to fixed costs

On cash_cost vs debt_cost: cities pay for emergency capital repairs by borrowing,
not out of the operating budget. Routing capital damage through `debt_cost` keeps
the distress test honest — it should measure a structural operating shortfall
(which is what PA Act 47 actually looks at), not a one-off bonded repair.
"""

NO_EVENT = "no_event"


def _ratio(state, key="debt"):
    revenue = state.get("last_revenue") or 1.0
    return state[key] / revenue


# --- Eligibility gates ------------------------------------------------------

def _always(state, condition):
    return True


def _distressed(state, condition):
    """Cities sell major assets when the balance sheet forces their hand."""
    return _ratio(state) > 1.2


def _books_in_order(state, condition):
    """Rating upgrades reward sustained discipline, not a lucky year."""
    return (_ratio(state) < 1.2
            and state["distress_years"] == 0
            and state["interest_rate"] > 0.065
            and state["year"] >= 3)


def _downturn_or_crisis(state, condition):
    """Federal rescue money is not a random prize. It arrives in a crisis."""
    return condition in ("slowdown", "inflation", "climate")


def _has_backlog(state, condition):
    return state["backlog"] > 0


EVENTS = [
    {
        "id": "federal_rescue",
        "title": "Emergency Money from the Federal Government",
        "kind": "choice",
        "eligible": _downturn_or_crisis,
        "appears": "This card can appear during an economic slowdown, high inflation, "
                   "climate stress, or another public emergency.",
        "summary": "The federal government gives the city one-time emergency money. "
                   "You cannot add it to the normal yearly wallet. You must choose how to use it.",
        "impact": "You choose between helping residents now or improving the city's finances "
                  "and unfinished repairs.",
        "choice_prompt": "How should the city use the emergency money?",
        "real": "Scranton received $68.7M in American Rescue Plan Act funding. City Council "
                "directed $1.5M of it to grants for child care and educational programs.",
        "source": "City of Scranton — American Rescue Plan Act (ARPA)",
        "url": "https://scrantonpa.gov/arpa/",
        "choices": [
            {
                "id": "community",
                "label": "Help families now",
                "detail": "Resident satisfaction rises by 8 points this year. City debt and the "
                          "repair backlog do not change.",
                "effects": {"satisfaction_delta": 8},
            },
            {
                "id": "infrastructure",
                "label": "Repair the city and reduce debt",
                "detail": "The repair backlog falls by $8M and city debt falls by $20M. "
                          "There is no immediate satisfaction boost.",
                "effects": {"backlog_delta": -8.0, "debt_delta": -20.0},
            },
        ],
    },
    {
        "id": "sewer_sale",
        "title": "Sewer System Sale Offer",
        "kind": "choice",
        "eligible": _distressed,
        "appears": "This card can appear when the city has a lot of debt compared with its income.",
        "summary": "A private water company offers to buy the sewer system owned by the city. "
                   "The offer is only for the sewer system, not the whole city.",
        "impact": "Selling reduces debt now, but the city loses future income and residents may "
                  "pay higher sewer bills.",
        "choice_prompt": "Should the city sell its sewer system?",
        "real": "In 2016 Pennsylvania American Water acquired the Scranton Sewer Authority for "
                "$195M. The city expected to net $95M; costs reduced it to about $83M. A majority "
                "of the proceeds retired more than $40M of high-coupon debt and $22.9M went to "
                "the pension plans. S&P upgraded the city in August 2017.",
        "source": "PA PUC approval / Governing coverage of the sale",
        "url": "https://www.puc.pa.gov/press-release/2016/puc-grants-conditional-approval-for-sale-of-scranton-sewer-system-to-pennsylvania-american-water-company",
        "choices": [
            {
                "id": "sell",
                "label": "Sell it and reduce debt",
                "detail": "City debt falls by $40M now. Resident satisfaction falls by 4 points, "
                          "and city income falls by $2M every year after this.",
                "effects": {"debt_delta": -40.0, "revenue_delta_perm": 2.0,
                            "satisfaction_delta": -4},
            },
            {
                "id": "keep",
                "label": "Keep it and keep future income",
                "detail": "Nothing changes now. The city keeps the sewer system and the income "
                          "it produces, but debt does not fall.",
                "effects": {},
            },
        ],
    },
    {
        "id": "back_pay",
        "title": "Employee Back Pay Bill",
        "kind": "direct",
        "eligible": _always,
        "appears": "This card can appear in any year.",
        "summary": "A court says the city owes employees money that should have been paid earlier. "
                   "The city cannot refuse the bill.",
        "impact": "The city must pay $3M a year for 3 years. Future yearly wallets may be smaller, "
                  "and Public Safety loses 5 service points this year.",
        "real": "In 2011 the Pennsylvania Supreme Court ruled for Scranton's police and fire "
                "unions. A $21M judgment followed; the eventual settlement was close to $30M.",
        "source": "Scranton Police/Fire Unions Get $21M Judgment / WHYY on the settlement terms",
        "url": "https://whyy.org/articles/scranton-settles-on-payment-terms-for-2011-union-judgement/",
        # The obligation is a payment plan, NOT also a debt increase — debt only rises
        # if the city has to borrow to make a payment. The real settlement was ~$30M;
        # $3M/yr for three years keeps the same shape at a magnitude the 18-coin wallet
        # can survive (a simplified assumption, recorded in the bible).
        "effects": {"payment_plan": (3.0, 3), "score_deltas": {"safety": -5}},
    },
    {
        "id": "flash_flood",
        "title": "Major Flood",
        "kind": "conditional",
        "eligible": _always,
        "appears": "This card can appear in any year. You do not choose the result.",
        "summary": "A major storm hits the city. The model checks the repair backlog from your "
                   "earlier Public Works budgets.",
        "impact": "A smaller backlog limits the damage. A large backlog causes flooded streets, "
                  "$10M of new debt, and larger service and satisfaction losses.",
        "real": "On September 9, 2023 up to six inches of rain fell on Scranton in 90 minutes, "
                "causing more than $10M in damage to public and private property.",
        "source": "Clean-up underway after deadly flooding in Northeast Pa. — WVIA",
        "url": "https://www.wvia.org/news/local/2023-09-11/clean-up-underway-after-deadly-flooding-in-northeast-pa",
        "branches": {
            "disaster": {
                "label": "Streets flooded because the repair backlog is large",
                "detail": "City debt rises by $10M, satisfaction falls by 8 points, and "
                          "Public Works loses 10 service points.",
                "effects": {"satisfaction_delta": -8, "score_deltas": {"works": -10},
                            "debt_cost": 10.0},
            },
            "held": {
                "label": "The drainage held because the repair backlog is small",
                "detail": "The city avoids major damage. Satisfaction falls by only 2 points.",
                "effects": {"satisfaction_delta": -2},
            },
        },
    },
    {
        "id": "fema_grant",
        "title": "Help Paying for Flood Protection",
        "kind": "choice",
        "eligible": _has_backlog,
        "appears": "This card can appear when the city still has unfinished repair work.",
        "summary": "The federal government offers to pay part of a flood-protection project. "
                   "The city receives the help only if it also pays $1M.",
        "impact": "Accepting costs the city money now but reduces unfinished repairs and future "
                  "flood risk.",
        "choice_prompt": "Should the city pay $1M to receive the grant?",
        "real": "After the 2023 flood, Scranton pursued a FEMA BRIC grant of $2,717,213 to acquire "
                "and demolish 18 damaged properties and three vacant lots.",
        "source": "Scranton Makes Progress on Multiple Stormwater Projects — City of Scranton",
        "url": "https://scrantonpa.gov/scranton-makes-progress-on-multiple-stormwater-projects/",
        "choices": [
            {
                "id": "accept",
                "label": "Accept the grant",
                "detail": "The city pays $1M and the repair backlog falls by $3M.",
                "effects": {"cash_cost": 1.0, "backlog_delta": -3.0},
            },
            {
                "id": "decline",
                "label": "Turn down the grant",
                "detail": "The city pays nothing, but the repair backlog and flood risk do not improve.",
                "effects": {},
            },
        ],
    },
    {
        "id": "pandemic_shock",
        "title": "Health Emergency",
        "kind": "direct",
        "eligible": _always,
        "appears": "This card can appear in any year.",
        "summary": "A public health emergency closes some businesses and reduces work in the city.",
        "impact": "City income falls by 3.8% this year and satisfaction falls by 2 points. "
                  "The income loss does not continue automatically next year.",
        "real": "Scranton's COVID-related revenue shortfall for 2021 was about $4.4M, roughly 3.8% "
                "of the budget, concentrated in wage taxes, and was expected to recover.",
        "source": "City of Scranton 2021 Budget",
        "url": "https://legistarweb-production.s3.amazonaws.com/uploads/attachment/pdf/752455/Ordinance_-_2020_Budget_2021.pdf",
        "effects": {"revenue_mult": 0.962, "satisfaction_delta": -2},
    },
    {
        "id": "credit_upgrade",
        "title": "Lower Borrowing Costs",
        "kind": "direct",
        "eligible": _books_in_order,
        "appears": "This card can appear after several years of manageable debt and no financial emergency.",
        "summary": "The city has managed its finances well, so lenders charge less interest.",
        "impact": "The interest rate falls to 6.5% and satisfaction rises by 2 points. "
                  "Lower interest can leave more money in future yearly wallets.",
        "real": "Scranton exited Act 47 in January 2022. In 2023 S&P raised the city to investment "
                "grade for the first time in twelve years (BB+ to BBB-), and in March 2024 raised "
                "it two more notches to BBB+ with a positive outlook.",
        "source": "S&P Upgrades Scranton to Investment Grade Status",
        "url": "https://fox56.com/news/local/sp-upgrades-scranton-to-investment-grade-status",
        "effects": {"interest_rate_set": 0.065, "satisfaction_delta": 2},
    },
]

# Three quiet cards: not every year has a headline, and they lower the variance
# so the run is decided by budgeting rather than by the draw.
for _i in range(3):
    EVENTS.append({
        "id": f"{NO_EVENT}_{_i + 1}",
        "title": "Quiet Year",
        "kind": "none",
        "eligible": _always,
        "appears": "Any year.",
        "summary": "No major outside event happens. Only your budget and the economic condition "
                   "change the city this year.",
        "impact": "No additional event effect.",
        "real": "Most years in a city's record contain no single defining event.",
        "source": None,
        "url": None,
        "effects": {},
    })

BY_ID = {event["id"]: event for event in EVENTS}


def is_no_event(event_id):
    return event_id is None or event_id.startswith(NO_EVENT)


def public_deck():
    """What the disclosure panel shows before a run starts."""
    deck = []
    for event in EVENTS:
        if event["kind"] == "none":
            continue
        entry = {k: event[k] for k in ("id", "title", "kind", "appears", "summary",
                                       "real", "source", "url")}
        entry["impact"] = event.get("impact")
        entry["choicePrompt"] = event.get("choice_prompt")
        if "choices" in event:
            entry["choices"] = [{k: c[k] for k in ("id", "label", "detail")}
                                for c in event["choices"]]
        if "branches" in event:
            entry["branches"] = [{"id": k, "label": b["label"], "detail": b["detail"]}
                                 for k, b in event["branches"].items()]
        deck.append(entry)
    deck.append({"id": NO_EVENT, "title": "Quiet Year", "kind": "none",
                 "appears": "Any year.", "count": 3,
                 "summary": "Three cards mean that no major outside event happens that year.",
                 "impact": "No additional event effect.",
                 "choicePrompt": None,
                 "real": None, "source": None, "url": None})
    return deck


def eligible_ids(state, condition):
    """Which cards may be drawn this year, given the city's state."""
    return [e["id"] for e in EVENTS if e["eligible"](state, condition)]


def resolve_branch(event, state, condition):
    """Conditional cards pick their branch from the city's own history."""
    if event["id"] != "flash_flood":
        return None
    threshold = 20.0 if condition != "climate" else 15.0
    return "disaster" if state["backlog"] >= threshold else "held"


def effects_for(event_id, choice_id, state, condition):
    """Return (effects_dict, headline, detail) for a drawn card."""
    if is_no_event(event_id):
        return {}, "No major event this year.", None
    event = BY_ID.get(event_id)
    if event is None:
        return {}, None, None

    if "branches" in event:
        branch_id = resolve_branch(event, state, condition)
        branch = event["branches"][branch_id]
        return dict(branch["effects"]), f"{event['title']}: {branch['label']}", branch["detail"]

    if "choices" in event:
        chosen = next((c for c in event["choices"] if c["id"] == choice_id), event["choices"][0])
        return dict(chosen["effects"]), f"{event['title']}: {chosen['label']}", chosen["detail"]

    return dict(event.get("effects", {})), event["title"], event["summary"]

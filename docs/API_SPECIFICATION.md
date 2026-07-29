# Turnaround Mayor — API Specification

> Every request and response below was **recorded from a running instance**, not written by hand. Regenerate with:
>
> ```
> python scripts/capture_api_samples.py
> python scripts/build_api_spec.py
> ```
>
> Captured: 2026-07-29T20:46:46+00:00


## Conventions

- Base URL in development: `http://localhost:5001`
- When a request or response has a body, it is JSON (`Content-Type: application/json`). Successful `DELETE` operations return HTTP 204 with no response body
- Protected endpoints take `Authorization: Bearer <token>`; a token comes from register or login and is valid for seven days
- Application validation and authorization errors return `{"error": "<plain sentence>"}` with a 4xx status; some add fields such as `expectedCoins` or `editableKeys`. JWT library errors, such as a missing Authorization header, use its standard `{"msg": "..."}` shape
- Money is in millions of US dollars. One coin equals one million dollars
- Field names are camelCase in JSON and snake_case in the database


## Endpoint index

| # | Method | Path | Auth | Writes to database |
|---|---|---|---|---|
| 1 | `GET` | `/api/health` | public | — |
| 2 | `GET` | `/api/rules/active` | public | — |
| 3 | `GET` | `/api/events` | public | — |
| 4 | `GET` | `/api/simulate/start` | public | — |
| 5 | `POST` | `/api/auth/register` | public | `users` — one row inserted |
| 6 | `POST` | `/api/auth/login` | public | — |
| 7 | `GET` | `/api/auth/me` | token | — |
| 8 | `POST` | `/api/simulate` | public | — |
| 9 | `POST` | `/api/runs` | token | `simulation_runs` — one row inserted |
| 10 | `GET` | `/api/runs` | token | — |
| 11 | `POST` | `/api/runs/<id>/years` | token | `simulation_years` (1) + `year_allocations` (6) + `year_results` (1), and `simulation_runs.current_year` / `status` updated |
| 12 | `GET` | `/api/runs/<id>` | token | — |
| 13 | `PATCH` | `/api/runs/<id>` | token | `simulation_runs` — `name` and `updated_at` updated |
| 14 | `DELETE` | `/api/runs/<id>` | token | `simulation_runs` deleted; `simulation_years`, `year_allocations`, `year_results`, and an attached `backtest_results` row removed by cascade |
| 15 | `POST` | `/api/explain` | public | — |
| 16 | `GET` | `/api/admin/rules` | admin | — |
| 17 | `POST` | `/api/admin/rules` | admin | `rule_sets` — one row inserted, plus one `rule_coefficients` row per editable coefficient |
| 18 | `POST` | `/api/admin/rules/<id>/activate` | admin | `rule_sets.is_active` — cleared on all rows, set on one |
| 19 | `GET` | `/api/admin/rules/<id>` | admin | — |
| 20 | `DELETE` | `/api/admin/rules/<id>` | admin | `rule_sets` deleted; `rule_coefficients` removed by cascade |
| 21 | `GET` | `/api/admin/events` | admin | — |
| 22 | `PATCH` | `/api/admin/events/<event_id>` | admin | `event_card_settings` — one row inserted or updated |
| 23 | `GET` | `/api/admin/analytics` | admin | — |
| 24 | `GET` | `/api/backtests/windows` | public | — |
| 25 | `POST` | `/api/backtests/windows` | admin | `backtest_windows` — one row inserted |
| 26 | `GET` | `/api/backtests/windows/<id>` | public | — |
| 27 | `POST` | `/api/backtests` | token | `simulation_runs` (1) + `simulation_years` (5) + `year_allocations` (30) + `year_results` (5) + `backtest_results` (1) |
| 28 | `GET` | `/api/backtests/<id>` | token | — |
| 29 | `DELETE` | `/api/backtests/windows/<id>` | admin | `backtest_windows` — one unreferenced row deleted; a referenced window is rejected with 409 instead |

29 unique method-and-path endpoints are registered by Flask. Rows marked — are read-only by design. The recorded examples below include successful calls and selected validation/authorization errors.


---

## 1. Health and public reference data


### Health check

`GET /api/health` → **200**

No authentication.

Liveness probe. Touches no table.


**Request**

_Request body: none._


**Response**

```json
{
  "service": "turnaround-mayor-api",
  "status": "ok"
}
```


### Live rule version

`GET /api/rules/active` → **200**

No authentication.

The coefficients the game is currently played under, each with its citation. Public so the sourcing claim is checkable.


**Request**

_Request body: none._


**Response**

```json
{
  "ruleSet": {
    "coefficientCount": 29,
    "coefficients": [
      {
        "key": "BLOWOUT_CHUNK",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of the oldest deferred work that fails at once",
        "value": 5.0
      },
      {
        "key": "BLOWOUT_COST_MULT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "how many times more an emergency repair costs",
        "value": 4.0
      },
      {
        "key": "BLOWOUT_THRESHOLD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog at which deferred work starts failing",
        "value": 20.0
      },
      {
        "key": "BLOWOUT_WORKS_HIT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when deferred work fails",
        "value": 12.0
      },
      {
        "key": "DISTRESS_YEARS_TO_TAKEOVER",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "consecutive shortfall years before the state steps in",
        "value": 2.0
      },
      {
        "key": "EDU_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before education outcomes appear",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_LAGGED",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt after the lag",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_NOW",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt immediately",
        "value": 1.0
      },
      {
        "key": "EDU_TAXBASE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of tax base a single year can move",
        "value": 0.015
      },
      {
        "key": "EDU_TAXBASE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of tax base gained per coin",
        "value": 0.005
      },
      {
        "key": "HOUSING_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before housing money is felt",
        "value": 1.0
      },
      {
        "key": "HOUSING_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, delivered the next year",
        "value": 3.0
      },
      {
        "key": "INTEREST_RATE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of debt paid as interest each year",
        "value": 0.08
      },
      {
        "key": "LEGACY_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "legacy score needed to pass",
        "value": 50.0
      },
      {
        "key": "PARKS_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin added",
        "value": 4.0
      },
      {
        "key": "PARKS_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut",
        "value": 3.0
      },
      {
        "key": "PARKS_FADE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of the gap to baseline that fades back each year",
        "value": 0.3
      },
      {
        "key": "POP_CHANGE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of population that can move in one year",
        "value": 0.015
      },
      {
        "key": "POP_PER_SAT_POINT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of population moved per satisfaction point",
        "value": 0.002
      },
      {
        "key": "SAFETY_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points gained per coin added above the 3-coin plan",
        "value": 3.0
      },
      {
        "key": "SAFETY_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut below the 3-coin plan",
        "value": 5.0
      },
      {
        "key": "SATISFACTION_NEUTRAL",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "satisfaction level at which population holds steady",
        "value": 55.0
      },
      {
        "key": "TAX_PER_10K",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of tax collected per 10,000 residents",
        "value": 14.9
      },
      {
        "key": "TERM_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "term score needed to pass",
        "value": 38.7
      },
      {
        "key": "TRANSIT_COLLAPSE_AT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "coins at or below which transit collapses",
        "value": 1.0
      },
      {
        "key": "TRANSIT_COLLAPSE_PENALTY",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when transit collapses",
        "value": -12.0
      },
      {
        "key": "TRANSIT_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 3.0
      },
      {
        "key": "WORKS_BACKLOG_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog cleared or added per coin",
        "value": 1.0
      },
      {
        "key": "WORKS_SCORE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 2.0
      }
    ],
    "createdAt": "2026-07-29T20:46:45.782126",
    "createdById": null,
    "id": 1,
    "isActive": true,
    "name": "Baseline bible (as coded)",
    "notes": "Seeded automatically from engine/rules.py on first start.",
    "version": 1
  }
}
```


### Disclosed event deck

`GET /api/events` → **200**

No authentication.

Every card a player could draw, published before play starts. Reflects administrator enable/disable settings.


**Request**

_Request body: none._


**Response**

```json
{
  "deck": [
    {
      "appears": "This card can appear during an economic slowdown, high inflation, climate stress, or another public emergency.",
      "choicePrompt": "How should the city use the emergency money?",
      "choices": [
        {
          "detail": "Resident satisfaction rises by 8 points this year. City debt and the repair backlog do not change.",
          "id": "community",
          "label": "Help families now"
        },
        {
          "detail": "The repair backlog falls by $8M and city debt falls by $20M. There is no immediate satisfaction boost.",
          "id": "infrastructure",
          "label": "Repair the city and reduce debt"
        }
      ],
      "id": "federal_rescue",
      "impact": "You choose between helping residents now or improving the city's finances and unfinished repairs.",
      "kind": "choice",
      "real": "Scranton received $68.7M in American Rescue Plan Act funding. City Council directed $1.5M of it to grants for child care and educational programs.",
      "source": "City of Scranton — American Rescue Plan Act (ARPA)",
      "summary": "The federal government gives the city one-time emergency money. You cannot add it to the normal yearly wallet. You must choose how to use it.",
      "title": "Emergency Money from the Federal Government",
      "url": "https://scrantonpa.gov/arpa/"
    },
    {
      "appears": "This card can appear when the city has a lot of debt compared with its income.",
      "choicePrompt": "Should the city sell its sewer system?",
      "choices": [
        {
          "detail": "City debt falls by $40M now. Resident satisfaction falls by 4 points, and city income falls by $2M every year after this.",
          "id": "sell",
          "label": "Sell it and reduce debt"
        },
        {
          "detail": "Nothing changes now. The city keeps the sewer system and the income it produces, but debt does not fall.",
          "id": "keep",
          "label": "Keep it and keep future income"
        }
      ],
      "id": "sewer_sale",
      "impact": "Selling reduces debt now, but the city loses future income and residents may pay higher sewer bills.",
      "kind": "choice",
      "real": "In 2016 Pennsylvania American Water acquired the Scranton Sewer Authority for $195M. The city expected to net $95M; costs reduced it to about $83M. A majority of the proceeds retired more than $40M of high-coupon debt and $22.9M went to the pension plans. S&P upgraded the city in August 2017.",
      "source": "PA PUC approval / Governing coverage of the sale",
      "summary": "A private water company offers to buy the sewer system owned by the city. The offer is only for the sewer system, not the whole city.",
      "title": "Sewer System Sale Offer",
      "url": "https://www.puc.pa.gov/press-release/2016/puc-grants-conditional-approval-for-sale-of-scranton-sewer-system-to-pennsylvania-american-water-company"
    },
    {
      "appears": "This card can appear in any year.",
      "choicePrompt": null,
      "id": "back_pay",
      "impact": "The city must pay $3M a year for 3 years. Future yearly wallets may be smaller, and Public Safety loses 5 service points this year.",
      "kind": "direct",
      "real": "In 2011 the Pennsylvania Supreme Court ruled for Scranton's police and fire unions. A $21M judgment followed; the eventual settlement was close to $30M.",
      "source": "Scranton Police/Fire Unions Get $21M Judgment / WHYY on the settlement terms",
      "summary": "A court says the city owes employees money that should have been paid earlier. The city cannot refuse the bill.",
      "title": "Employee Back Pay Bill",
      "url": "https://whyy.org/articles/scranton-settles-on-payment-terms-for-2011-union-judgement/"
    },
    {
      "appears": "This card can appear in any year. You do not choose the result.",
      "branches": [
        {
          "detail": "City debt rises by $10M, satisfaction falls by 8 points, and Public Works loses 10 service points.",
          "id": "disaster",
          "label": "Streets flooded because the repair backlog is large"
        },
        {
          "detail": "The city avoids major damage. Satisfaction falls by only 2 points.",
          "id": "held",
          "label": "The drainage held because the repair backlog is small"
        }
      ],
      "choicePrompt": null,
      "id": "flash_flood",
      "impact": "A smaller backlog limits the damage. A large backlog causes flooded streets, $10M of new debt, and larger service and satisfaction losses.",
      "kind": "conditional",
      "real": "On September 9, 2023 up to six inches of rain fell on Scranton in 90 minutes, causing more than $10M in damage to public and private property.",
      "source": "Clean-up underway after deadly flooding in Northeast Pa. — WVIA",
      "summary": "A major storm hits the city. The model checks the repair backlog from your earlier Public Works budgets.",
      "title": "Major Flood",
      "url": "https://www.wvia.org/news/local/2023-09-11/clean-up-underway-after-deadly-flooding-in-northeast-pa"
    },
    {
      "appears": "This card can appear when the city still has unfinished repair work.",
      "choicePrompt": "Should the city pay $1M to receive the grant?",
      "choices": [
        {
          "detail": "The city pays $1M and the repair backlog falls by $3M.",
          "id": "accept",
          "label": "Accept the grant"
        },
        {
          "detail": "The city pays nothing, but the repair backlog and flood risk do not improve.",
          "id": "decline",
          "label": "Turn down the grant"
        }
      ],
      "id": "fema_grant",
      "impact": "Accepting costs the city money now but reduces unfinished repairs and future flood risk.",
      "kind": "choice",
      "real": "After the 2023 flood, Scranton pursued a FEMA BRIC grant of $2,717,213 to acquire and demolish 18 damaged properties and three vacant lots.",
      "source": "Scranton Makes Progress on Multiple Stormwater Projects — City of Scranton",
      "summary": "The federal government offers to pay part of a flood-protection project. The city receives the help only if it also pays $1M.",
      "title": "Help Paying for Flood Protection",
      "url": "https://scrantonpa.gov/scranton-makes-progress-on-multiple-stormwater-projects/"
    },
    {
      "appears": "This card can appear in any year.",
      "choicePrompt": null,
      "id": "pandemic_shock",
      "impact": "City income falls by 3.8% this year and satisfaction falls by 2 points. The income loss does not continue automatically next year.",
      "kind": "direct",
      "real": "Scranton's COVID-related revenue shortfall for 2021 was about $4.4M, roughly 3.8% of the budget, concentrated in wage taxes, and was expected to recover.",
      "source": "City of Scranton 2021 Budget",
      "summary": "A public health emergency closes some businesses and reduces work in the city.",
      "title": "Health Emergency",
      "url": "https://legistarweb-production.s3.amazonaws.com/uploads/attachment/pdf/752455/Ordinance_-_2020_Budget_2021.pdf"
    },
    {
      "appears": "This card can appear after several years of manageable debt and no financial emergency.",
      "choicePrompt": null,
      "id": "credit_upgrade",
      "impact": "The interest rate falls to 6.5% and satisfaction rises by 2 points. Lower interest can leave more money in future yearly wallets.",
      "kind": "direct",
      "real": "Scranton exited Act 47 in January 2022. In 2023 S&P raised the city to investment grade for the first time in twelve years (BB+ to BBB-), and in March 2024 raised it two more notches to BBB+ with a positive outlook.",
      "source": "S&P Upgrades Scranton to Investment Grade Status",
      "summary": "The city has managed its finances well, so lenders charge less interest.",
      "title": "Lower Borrowing Costs",
      "url": "https://fox56.com/news/local/sp-upgrades-scranton-to-investment-grade-status"
    },
    {
      "appears": "Any year.",
      "choicePrompt": null,
      "count": 3,
      "id": "no_event",
      "impact": "No additional event effect.",
      "kind": "none",
      "real": null,
      "source": null,
      "summary": "Three cards mean that no major outside event happens that year.",
      "title": "Quiet Year",
      "url": null
    }
  ]
}
```


### Year 1 setup

`GET /api/simulate/start` → **200**

No authentication.

Opening ledger, wallet size, department curves, and the cards eligible in Year 1.


**Request**

_Request body: none._


**Response**

```json
{
  "backlogRule": {
    "chunk": 5.0,
    "multiplier": 4,
    "perCoin": 1.0,
    "threshold": 20.0
  },
  "baselineCoins": 3,
  "coinPreviews": {
    "education": [
      {
        "coins": 0,
        "delta": -3,
        "note": "in Year 3: -6 points and -1.5% tax base, permanently"
      },
      {
        "coins": 1,
        "delta": -2,
        "note": "in Year 3: -4 points and -1.0% tax base, permanently"
      },
      {
        "coins": 2,
        "delta": -1,
        "note": "in Year 3: -2 points and -0.5% tax base, permanently"
      },
      {
        "coins": 3,
        "delta": 0,
        "note": "no long-term change queued"
      },
      {
        "coins": 4,
        "delta": 1,
        "note": "in Year 3: +2 points and +0.5% tax base, permanently"
      },
      {
        "coins": 5,
        "delta": 2,
        "note": "in Year 3: +4 points and +1.0% tax base, permanently"
      },
      {
        "coins": 6,
        "delta": 3,
        "note": "in Year 3: +6 points and +1.5% tax base, permanently"
      },
      {
        "coins": 7,
        "delta": 4,
        "note": "in Year 3: +8 points and +1.5% tax base, permanently"
      },
      {
        "coins": 8,
        "delta": 5,
        "note": "in Year 3: +10 points and +1.5% tax base, permanently"
      }
    ],
    "housing": [
      {
        "coins": 0,
        "delta": 0,
        "note": "-9 points, but not until next year"
      },
      {
        "coins": 1,
        "delta": 0,
        "note": "-6 points, but not until next year"
      },
      {
        "coins": 2,
        "delta": 0,
        "note": "-3 points, but not until next year"
      },
      {
        "coins": 3,
        "delta": 0,
        "note": "no change queued for next year"
      },
      {
        "coins": 4,
        "delta": 0,
        "note": "+3 points, but not until next year"
      },
      {
        "coins": 5,
        "delta": 0,
        "note": "+6 points, but not until next year"
      },
      {
        "coins": 6,
        "delta": 0,
        "note": "+9 points, but not until next year"
      },
      {
        "coins": 7,
        "delta": 0,
        "note": "+12 points, but not until next year"
      },
      {
        "coins": 8,
        "delta": 0,
        "note": "+15 points, but not until next year"
      }
    ],
    "parks": [
      {
        "coins": 0,
        "delta": -9,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 1,
        "delta": -6,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 2,
        "delta": -3,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 3,
        "delta": 0,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 4,
        "delta": 4,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 5,
        "delta": 8,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 6,
        "delta": 12,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 7,
        "delta": 16,
        "note": "gains fade back each year unless you keep paying"
      },
      {
        "coins": 8,
        "delta": 20,
        "note": "gains fade back each year unless you keep paying"
      }
    ],
    "safety": [
      {
        "coins": 0,
        "delta": -15,
        "note": "cutting costs more than adding gains"
      },
      {
        "coins": 1,
        "delta": -10,
        "note": "cutting costs more than adding gains"
      },
      {
        "coins": 2,
        "delta": -5,
        "note": "cutting costs more than adding gains"
      },
      {
        "coins": 3,
        "delta": 0,
        "note": null
      },
      {
        "coins": 4,
        "delta": 3,
        "note": "each extra coin helps a little less"
      },
      {
        "coins": 5,
        "delta": 6,
        "note": "each extra coin helps a little less"
      },
      {
        "coins": 6,
        "delta": 9,
        "note": "each extra coin helps a little less"
      },
      {
        "coins": 7,
        "delta": 12,
        "note": "each extra coin helps a little less"
      },
      {
        "coins": 8,
        "delta": 15,
        "note": "each extra coin helps a little less"
      }
    ],
    "transit": [
      {
        "coins": 0,
        "delta": -12,
        "note": "below the minimum — riders leave altogether"
      },
      {
        "coins": 1,
        "delta": -12,
        "note": "below the minimum — riders leave altogether"
      },
      {
        "coins": 2,
        "delta": -3,
        "note": null
      },
      {
        "coins": 3,
        "delta": 0,
        "note": null
      },
      {
        "coins": 4,
        "delta": 3,
        "note": null
      },
      {
        "coins": 5,
        "delta": 6,
        "note": null
      },
      {
        "coins": 6,
        "delta": 9,
        "note": null
      },
      {
        "coins": 7,
        "delta": 12,
        "note": null
      },
      {
        "coins": 8,
        "delta": 15,
        "note": null
      }
    ],
    "works": [
      {
        "coins": 0,
        "delta": -6,
        "note": "backlog grows $3M"
      },
      {
        "coins": 1,
        "delta": -4,
        "note": "backlog grows $2M"
      },
      {
        "coins": 2,
        "delta": -2,
        "note": "backlog grows $1M"
      },
      {
        "coins": 3,
        "delta": 0,
        "note": "backlog holds steady"
      },
      {
        "coins": 4,
        "delta": 2,
        "note": "backlog falls $1M"
      },
      {
        "coins": 5,
        "delta": 4,
        "note": "backlog falls $2M"
      },
      {
        "coins": 6,
        "delta": 6,
        "note": "backlog falls $3M"
      },
      {
        "coins": 7,
        "delta": 8,
        "note": "backlog falls $4M"
      },
      {
        "coins": 8,
        "delta": 10,
        "note": "backlog falls $5M"
      }
    ]
  },
  "coinValue": 1.0,
  "conditions": [
    {
      "blurb": "No additional economic shock.",
      "id": "baseline",
      "label": "Baseline"
    },
    {
      "blurb": "Lower revenue and more service pressure.",
      "id": "slowdown",
      "label": "Slowdown"
    },
    {
      "blurb": "Stronger jobs and local revenue.",
      "id": "growth",
      "label": "Regional Growth"
    },
    {
      "blurb": "Higher fixed costs carry into future years.",
      "id": "inflation",
      "label": "High Inflation"
    },
    {
      "blurb": "Harsher weather raises upkeep costs and flood risk.",
      "id": "climate",
      "label": "Climate Stress"
    }
  ],
  "departments": [
    "safety",
    "transit",
    "works",
    "parks",
    "housing",
    "education"
  ],
  "difficulty": {
    "legacyPassMark": 50.0,
    "odds": {
      "durable": 6.2,
      "failed": 41.2,
      "foundation": 39.0,
      "short-term": 13.2,
      "takeover": 0.2
    },
    "recipe": "Public Safety and Public Works get 4 to 5 coins each. Education never drops below 3. Parks and Housing get cut to 1 or 2. That is the whole trick.",
    "runs": [
      {
        "ending": "failed",
        "label": "Split it evenly, 3 coins each",
        "legacy": 48.0,
        "plan": [
          3,
          3,
          3,
          3,
          3,
          3
        ],
        "term": 29.9
      },
      {
        "ending": "short-term",
        "label": "Protect safety, cut education to 0",
        "legacy": 13.2,
        "plan": [
          6,
          5,
          5,
          1,
          1,
          0
        ],
        "term": 51.2
      },
      {
        "ending": "durable",
        "label": "Steady, and never cut education",
        "legacy": 55.0,
        "plan": [
          4,
          4,
          4,
          2,
          1,
          3
        ],
        "term": 41.6
      },
      {
        "ending": "durable",
        "label": "Safety + works, education held at 3",
        "legacy": 55.0,
        "plan": [
          5,
          3,
          4,
          2,
          1,
          3
        ],
        "term": 46.6
      }
    ],
    "sample": 400,
    "termPassMark": 38.7
  },
  "eligibleEvents": [
    "sewer_sale",
    "back_pay",
    "flash_flood",
    "fema_grant",
    "pandemic_shock",
    "no_event_1",
    "no_event_2",
    "no_event_3"
  ],
  "ledger": {
    "backlog": 15.0,
    "budget": 113.2,
    "debt": 140.0,
    "discretionary": 18.0,
    "fixedCosts": 84.0,
    "interest": 11.2,
    "population": 76000
  },
  "startCoins": 18,
  "years": 5
}
```


---

## 2. Authentication


### Register a player

`POST /api/auth/register` → **201**

No authentication.

Writes one row to users. The password is stored only as a hash.


**Database effect:** `users` — one row inserted


**Request**

```json
{
  "displayName": "Alex Rivera",
  "email": "alex@example.com",
  "password": "correct-horse-9"
}
```


**Response**

```json
{
  "token": "<JWT_TOKEN>",
  "user": {
    "displayName": "Alex Rivera",
    "email": "alex@example.com",
    "id": 1,
    "role": "player"
  }
}
```


### Register with a duplicate email

`POST /api/auth/register` → **409**

No authentication.

Rejected. No second row is inserted.


**Database effect:** none; this request was rejected before a successful write.


**Request**

```json
{
  "displayName": "Alex Again",
  "email": "alex@example.com",
  "password": "correct-horse-9"
}
```


**Response**

```json
{
  "error": "An account with this email already exists."
}
```


### Log in

`POST /api/auth/login` → **200**

No authentication.

Read-only. Returns a JWT valid for seven days.


**Request**

```json
{
  "email": "alex@example.com",
  "password": "correct-horse-9"
}
```


**Response**

```json
{
  "token": "<JWT_TOKEN>",
  "user": {
    "displayName": "Alex Rivera",
    "email": "alex@example.com",
    "id": 1,
    "role": "player"
  }
}
```


### Log in with the wrong password

`POST /api/auth/login` → **401**

No authentication.

Same message whether the email exists or not, so the endpoint cannot be used to discover registered addresses.


**Request**

```json
{
  "email": "alex@example.com",
  "password": "not-the-password"
}
```


**Response**

```json
{
  "error": "Invalid email or password."
}
```


### Who am I

`GET /api/auth/me` → **200**

Bearer token required.

Read-only.


**Request**

_Request body: none._


**Response**

```json
{
  "user": {
    "displayName": "Alex Rivera",
    "email": "alex@example.com",
    "id": 1,
    "role": "player"
  }
}
```


---

## 3. Guest simulation


### Simulate one year as a guest

`POST /api/simulate` → **200**

No authentication.

Stateless preview. Deterministic: the same body always returns the same report, and nothing is written to the database. Response trimmed in the document for length.


**Request**

```json
{
  "years": [
    {
      "condition": "baseline",
      "allocation": [
        4,
        4,
        4,
        2,
        1,
        3
      ],
      "eventId": "fema_grant",
      "eventChoice": null
    }
  ]
}
```


**Response**

```json
{
  "final": null,
  "next": {
    "coins": 17,
    "eligibleEvents": [
      "sewer_sale",
      "back_pay",
      "flash_flood",
      "fema_grant",
      "pandemic_shock",
      "no_event_1",
      "no_event_2",
      "no_event_3"
    ],
    "year": 2
  },
  "startCoins": 18,
  "years": [
    {
      "allocations": [
        4,
        4,
        4,
        2,
        1,
        3
      ],
      "attribution": {
        "backlog": {
          "actual": 11.0,
          "baseline": 15.0,
          "budget": -1.0,
          "condition": 0.0,
          "event": -3.0,
          "total": -4.0
        },
        "debt": {
          "actual": 140.0,
          "baseline": 140.0,
          "budget": 0.0,
          "condition": 0.0,
          "event": 0.0,
          "total": 0.0
        },
        "nextCoins": {
          "actual": 17.0,
          "baseline": 17.0,
          "budget": 1.0,
          "condition": 0.0,
          "event": -1.0,
          "total": 0.0
        },
        "population": {
          "actual": 75734.0,
          "baseline": 75544.0,
          "budget": 190.0,
          "condition": 0.0,
          "event": 0.0,
          "total": 190.0
        },
        "satisfaction": {
          "actual": 53.2,
          "baseline": 52.0,
          "budget": 1.2,
          "condition": 0.0,
          "event": 0.0,
          "total": 1.2
        }
      },
      "backlog": 11.0,
      "backlogChange": {
        "from": 15.0,
        "parts": [
          {
            "amount": -1.0,
            "why": "4 coins on Public Works — repairs got done"
          },
          {
            "amount": -3.0,
            "why": "the event you drew: Help Paying for Flood Protection: Accept the grant"
          }
        ],
        "to": 11.0,
        "total": -4.0
      },
      "blowout": false,
      "borrowed": 0.0,
      "cashCost": 1.0,
      "condition": "baseline",
      "conditionLabel": "Baseline",
      "debt": 140.0,
      "discretionary": 16.64,
      "distressYears": 0,
      "emergencyCost": 0.0,
      "event": {
        "choice": null,
        "detail": "The city pays $1M and the repair backlog falls by $3M.",
        "headline": "Help Paying for Flood Protection: Accept the grant",
        "id": "fema_grant",
        "isNoEvent": false
      },
      "fixedCosts": 84.0,
      "interest": 11.2,
      "interestRate": 0.08,
      "nextCoins": 17,
      "notes": [
        "Help Paying for Flood Protection: Accept the grant The city pays $1M and the repair backlog falls by $3M."
      ],
      "obligation": 0.0,
      "population": 75734,
      "populationChangePct": -0.35,
      "queued": [
        {
          "arrives": 2,
          "detail": "-6 points of housing service in Year 2"
        }
      ],
      "revenue": 112.84,
      "revenueIndex": 1.0,
      "satisfaction": 53.2,
      "scoreChanges": {
        "education": {
          "from": 52,
          "parts": [],
          "to": 52,
          "total": 0
        },
        "housing": {
          "from": 52,
          "parts": [],
          "to": 52,
          "total": 0
        },
        "parks": {
          "from": 52,
          "parts": [
            {
              "amount": -3,
              "why": "2 coins instead of the 3-coin plan"
            }
          ],
          "to": 49.0,
          "total": -3.0
        },
        "safety": {
          "from": 52,
          "parts": [
            {
              "amount": 3,
              "why": "4 coins instead of the 3-coin plan"
            }
          ],
          "to": 55,
          "total": 3
        },
        "transit": {
          "from": 52,
          "parts": [
            {
              "amount": 3,
              "why": "4 coins instead of the 3-coin plan"
            }
          ],
          "to": 55,
          "total": 3
        },
        "works": {
          "from": 52,
          "parts": [
            {
              "amount": 2,
              "why": "4 coins instead of the 3-coin plan"
            }
          ],
          "to": 54,
          "total": 2
        }
      },
      "scores": {
        "education": 52,
        "housing": 52,
        "parks": 49.0,
        "safety": 55,
        "transit": 55,
        "works": 54
      },
      "takeover": false,
      "taxBaseMult": 1.0,
      "year": 1
    }
  ]
}
```


### Simulate with the wrong coin total

`POST /api/simulate` → **400**

No authentication.

The response names the year and the exact number of coins that year had to spend.


**Request**

```json
{
  "years": [
    {
      "condition": "baseline",
      "allocation": [
        1,
        1,
        1,
        1,
        1,
        1
      ],
      "eventId": null
    }
  ]
}
```


**Response**

```json
{
  "error": "Year 1 must spend exactly 18 coins (got 6).",
  "expectedCoins": 18,
  "year": 1
}
```


---

## 4. Saved runs


### Create a saved run

`POST /api/runs` → **201**

Bearer token required.

Writes one simulation_runs row, stamped with the bible version in force at that moment.


**Database effect:** `simulation_runs` — one row inserted


**Request**

```json
{
  "name": "Five-year plan A",
  "mode": "future",
  "seed": 20260729
}
```


**Response**

```json
{
  "run": {
    "backtestResult": null,
    "createdAt": "2026-07-29T20:46:46.272470",
    "currentYear": 0,
    "id": 1,
    "mode": "future",
    "name": "Five-year plan A",
    "ruleSetId": 1,
    "seed": 20260729,
    "startYear": null,
    "status": "draft",
    "updatedAt": "2026-07-29T20:46:46.272475",
    "userId": 1,
    "years": []
  }
}
```


### List my runs

`GET /api/runs` → **200**

Bearer token required.

Only the caller's own runs.


**Request**

_Request body: none._


**Response**

```json
{
  "runs": [
    {
      "createdAt": "2026-07-29T20:46:46.272470",
      "currentYear": 0,
      "id": 1,
      "mode": "future",
      "name": "Five-year plan A",
      "ruleSetId": 1,
      "seed": 20260729,
      "startYear": null,
      "status": "draft",
      "updatedAt": "2026-07-29T20:46:46.272475",
      "userId": 1
    }
  ]
}
```


### Submit Year 1

`POST /api/runs/1/years` → **201**

Bearer token required.

One call writes four tables: simulation_years, six year_allocations rows, one year_results row, and updates simulation_runs.current_year. Response trimmed for length.


**Database effect:** `simulation_years` (1) + `year_allocations` (6) + `year_results` (1), and `simulation_runs.current_year` / `status` updated


**Request**

```json
{
  "yearNumber": 1,
  "condition": "baseline",
  "allocation": {
    "safety": 4,
    "transit": 4,
    "works": 4,
    "parks": 2,
    "housing": 1,
    "education": 3
  },
  "eventId": "fema_grant",
  "eventChoice": null
}
```


**Response**

```json
{
  "final": null,
  "next": {
    "coins": 17,
    "eligibleEvents": [
      "sewer_sale",
      "back_pay",
      "flash_flood",
      "fema_grant",
      "pandemic_shock",
      "no_event_1",
      "no_event_2",
      "no_event_3"
    ],
    "year": 2
  },
  "run": {
    "createdAt": "2026-07-29T20:46:46.272470",
    "currentYear": 1,
    "id": 1,
    "mode": "future",
    "name": "Five-year plan A",
    "ruleSetId": 1,
    "seed": 20260729,
    "startYear": null,
    "status": "draft",
    "updatedAt": "2026-07-29T20:46:46.309337",
    "userId": 1
  },
  "year": {
    "allocation": {
      "education": 3,
      "housing": 1,
      "parks": 2,
      "safety": 4,
      "transit": 4,
      "works": 4
    },
    "condition": "baseline",
    "eventChoice": null,
    "eventId": "fema_grant",
    "id": 1,
    "result": {
      "backlog": 11.0,
      "debt": 140.0,
      "nextWalletCoins": 17,
      "population": 75734,
      "report": {
        "allocations": [
          4,
          4,
          4,
          2,
          1,
          3
        ],
        "attribution": {
          "backlog": {
            "actual": 11.0,
            "baseline": 15.0,
            "budget": -1.0,
            "condition": 0.0,
            "event": -3.0,
            "total": -4.0
          },
          "debt": {
            "actual": 140.0,
            "baseline": 140.0,
            "budget": 0.0,
            "condition": 0.0,
            "event": 0.0,
            "total": 0.0
          },
          "nextCoins": {
            "actual": 17.0,
            "baseline": 17.0,
            "budget": 1.0,
            "condition": 0.0,
            "event": -1.0,
            "total": 0.0
          },
          "population": {
            "actual": 75734.0,
            "baseline": 75544.0,
            "budget": 190.0,
            "condition": 0.0,
            "event": 0.0,
            "total": 190.0
          },
          "satisfaction": {
            "actual": 53.2,
            "baseline": 52.0,
            "budget": 1.2,
            "condition": 0.0,
            "event": 0.0,
            "total": 1.2
          }
        },
        "backlog": 11.0,
        "backlogChange": {
          "from": 15.0,
          "parts": [
            {
              "amount": -1.0,
              "why": "4 coins on Public Works — repairs got done"
            },
            {
              "amount": -3.0,
              "why": "the event you drew: Help Paying for Flood Protection: Accept the grant"
            }
          ],
          "to": 11.0,
          "total": -4.0
        },
        "blowout": false,
        "borrowed": 0.0,
        "cashCost": 1.0,
        "condition": "baseline",
        "conditionLabel": "Baseline",
        "debt": 140.0,
        "discretionary": 16.64,
        "distressYears": 0,
        "emergencyCost": 0.0,
        "event": {
          "choice": null,
          "detail": "The city pays $1M and the repair backlog falls by $3M.",
          "headline": "Help Paying for Flood Protection: Accept the grant",
          "id": "fema_grant",
          "isNoEvent": false
        },
        "fixedCosts": 84.0,
        "interest": 11.2,
        "interestRate": 0.08,
        "nextCoins": 17,
        "notes": [
          "Help Paying for Flood Protection: Accept the grant The city pays $1M and the repair backlog falls by $3M."
        ],
        "obligation": 0.0,
        "population": 75734,
        "populationChangePct": -0.35,
        "queued": [
          {
            "arrives": 2,
            "detail": "-6 points of housing service in Year 2"
          }
        ],
        "revenue": 112.84,
        "revenueIndex": 1.0,
        "satisfaction": 53.2,
        "scoreChanges": {
          "education": {
            "from": 52,
            "parts": [],
            "to": 52,
            "total": 0
          },
          "housing": {
            "from": 52,
            "parts": [],
            "to": 52,
            "total": 0
          },
          "parks": {
            "from": 52,
            "parts": [
              {
                "amount": -3,
                "why": "2 coins instead of the 3-coin plan"
              }
            ],
            "to": 49.0,
            "total": -3.0
          },
          "safety": {
            "from": 52,
            "parts": [
              {
                "amount": 3,
                "why": "4 coins instead of the 3-coin plan"
              }
            ],
            "to": 55,
            "total": 3
          },
          "transit": {
            "from": 52,
            "parts": [
              {
                "amount": 3,
                "why": "4 coins instead of the 3-coin plan"
              }
            ],
            "to": 55,
            "total": 3
          },
          "works": {
            "from": 52,
            "parts": [
              {
                "amount": 2,
                "why": "4 coins instead of the 3-coin plan"
              }
            ],
            "to": 54,
            "total": 2
          }
        },
        "scores": {
          "education": 52,
          "housing": 52,
          "parks": 49.0,
          "safety": 55,
          "transit": 55,
          "works": 54
        },
        "takeover": false,
        "taxBaseMult": 1.0,
        "year": 1
      },
      "revenue": 112.84,
      "satisfaction": 53.2,
      "takeover": false
    },
    "submittedAt": "2026-07-29T20:46:46.295939",
    "yearNumber": 1
  }
}
```


### Submit a year out of order

`POST /api/runs/1/years` → **409**

Bearer token required.

Years must arrive in sequence. Nothing is written.


**Database effect:** none; this request was rejected before a successful write.


**Request**

```json
{
  "yearNumber": 5,
  "condition": "baseline",
  "allocation": [
    3,
    3,
    3,
    3,
    3,
    3
  ]
}
```


**Response**

```json
{
  "error": "The next submission must be Year 2."
}
```


### Read one run

`GET /api/runs/1` → **200**

Bearer token required.

Includes every settled year. Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "run": {
    "backtestResult": null,
    "createdAt": "2026-07-29T20:46:46.272470",
    "currentYear": 1,
    "id": 1,
    "mode": "future",
    "name": "Five-year plan A",
    "ruleSetId": 1,
    "seed": 20260729,
    "startYear": null,
    "status": "draft",
    "updatedAt": "2026-07-29T20:46:46.309337",
    "userId": 1,
    "years": [
      {
        "allocation": {
          "education": 3,
          "housing": 1,
          "parks": 2,
          "safety": 4,
          "transit": 4,
          "works": 4
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": "fema_grant",
        "id": 1,
        "result": {
          "backlog": 11.0,
          "debt": 140.0,
          "nextWalletCoins": 17,
          "population": 75734,
          "report": {
            "allocations": [
              4,
              4,
              4,
              2,
              1,
              3
            ],
            "attribution": {
              "backlog": {
                "actual": 11.0,
                "baseline": 15.0,
                "budget": -1.0,
                "condition": 0.0,
                "event": -3.0,
                "total": -4.0
              },
              "debt": {
                "actual": 140.0,
                "baseline": 140.0,
                "budget": 0.0,
                "condition": 0.0,
                "event": 0.0,
                "total": 0.0
              },
              "nextCoins": {
                "actual": 17.0,
                "baseline": 17.0,
                "budget": 1.0,
                "condition": 0.0,
                "event": -1.0,
                "total": 0.0
              },
              "population": {
                "actual": 75734.0,
                "baseline": 75544.0,
                "budget": 190.0,
                "condition": 0.0,
                "event": 0.0,
                "total": 190.0
              },
              "satisfaction": {
                "actual": 53.2,
                "baseline": 52.0,
                "budget": 1.2,
                "condition": 0.0,
                "event": 0.0,
                "total": 1.2
              }
            },
            "backlog": 11.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [
                {
                  "amount": -1.0,
                  "why": "4 coins on Public Works — repairs got done"
                },
                {
                  "amount": -3.0,
                  "why": "the event you drew: Help Paying for Flood Protection: Accept the grant"
                }
              ],
              "to": 11.0,
              "total": -4.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 1.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 16.64,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": "The city pays $1M and the repair backlog falls by $3M.",
              "headline": "Help Paying for Flood Protection: Accept the grant",
              "id": "fema_grant",
              "isNoEvent": false
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 17,
            "notes": [
              "Help Paying for Flood Protection: Accept the grant The city pays $1M and the repair backlog falls by $3M."
            ],
            "obligation": 0.0,
            "population": 75734,
            "populationChangePct": -0.35,
            "queued": [
              {
                "arrives": 2,
                "detail": "-6 points of housing service in Year 2"
              }
            ],
            "revenue": 112.84,
            "revenueIndex": 1.0,
            "satisfaction": 53.2,
            "scoreChanges": {
              "education": {
                "from": 52,
                "parts": [],
                "to": 52,
                "total": 0
              },
              "housing": {
                "from": 52,
                "parts": [],
                "to": 52,
                "total": 0
              },
              "parks": {
                "from": 52,
                "parts": [
                  {
                    "amount": -3,
                    "why": "2 coins instead of the 3-coin plan"
                  }
                ],
                "to": 49.0,
                "total": -3.0
              },
              "safety": {
                "from": 52,
                "parts": [
                  {
                    "amount": 3,
                    "why": "4 coins instead of the 3-coin plan"
                  }
                ],
                "to": 55,
                "total": 3
              },
              "transit": {
                "from": 52,
                "parts": [
                  {
                    "amount": 3,
                    "why": "4 coins instead of the 3-coin plan"
                  }
                ],
                "to": 55,
                "total": 3
              },
              "works": {
                "from": 52,
                "parts": [
                  {
                    "amount": 2,
                    "why": "4 coins instead of the 3-coin plan"
                  }
                ],
                "to": 54,
                "total": 2
              }
            },
            "scores": {
              "education": 52,
              "housing": 52,
              "parks": 49.0,
              "safety": 55,
              "transit": 55,
              "works": 54
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 1
          },
          "revenue": 112.84,
          "satisfaction": 53.2,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.295939",
        "yearNumber": 1
      }
    ]
  }
}
```


### Rename a run

`PATCH /api/runs/1` → **200**

Bearer token required.

Updates simulation_runs.name and updated_at.


**Database effect:** `simulation_runs` — `name` and `updated_at` updated


**Request**

```json
{
  "name": "Five-year plan A (revised)"
}
```


**Response**

```json
{
  "run": {
    "createdAt": "2026-07-29T20:46:46.272470",
    "currentYear": 1,
    "id": 1,
    "mode": "future",
    "name": "Five-year plan A (revised)",
    "ruleSetId": 1,
    "seed": 20260729,
    "startYear": null,
    "status": "draft",
    "updatedAt": "2026-07-29T20:46:46.330569",
    "userId": 1
  }
}
```


### Delete a run

`DELETE /api/runs/1` → **204**

Bearer token required.

Cascades: the run's years, allocations, and results are removed with it. Shown last so the earlier examples stay valid.


**Database effect:** `simulation_runs` deleted; `simulation_years`, `year_allocations`, `year_results`, and an attached `backtest_results` row removed by cascade


**Request**

_Request body: none._


**Response**

_Response body: none._


---

## 5. Plain-language explanations


### Explain the result in plain words

`POST /api/explain` → **200**

No authentication.

Answers with or without an OPENAI_API_KEY configured. `source` is "written" for the built-in answer and "ai" when a model reworded it. Writes nothing.


**Request**

```json
{
  "years": [
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        3,
        3,
        3
      ],
      "eventId": null,
      "eventChoice": null
    }
  ],
  "questionId": "money"
}
```


**Response**

```json
{
  "answer": "Play a full run first and I can walk you through it.",
  "questions": [
    {
      "id": "what_happened",
      "label": "What just happened?"
    },
    {
      "id": "money",
      "label": "Why did my coins change?"
    },
    {
      "id": "people",
      "label": "Did people come or go?"
    },
    {
      "id": "next_time",
      "label": "What should I do differently?"
    }
  ],
  "source": "written"
}
```


---

## 6. Administrator — bible editor


### Register an administrator

`POST /api/auth/register` → **201**

No authentication.

Role is promoted directly in the database; there is deliberately no API that grants administrator rights.


**Database effect:** `users` — one row inserted


**Request**

```json
{
  "displayName": "Site Administrator",
  "email": "admin@example.com",
  "password": "correct-horse-9"
}
```


**Response**

```json
{
  "token": "<JWT_TOKEN>",
  "user": {
    "displayName": "Site Administrator",
    "email": "admin@example.com",
    "id": 2,
    "role": "player"
  }
}
```


### Player token refused by the admin portal

`GET /api/admin/rules` → **403**

Administrator token required.

Role is checked on every administrator route.


**Request**

_Request body: none._


**Response**

```json
{
  "error": "Administrator access is required."
}
```


### List bible versions

`GET /api/admin/rules` → **200**

Administrator token required.

Also returns every editable coefficient with its unit and coded default, so the admin form needs no hardcoded list. Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "editableKeys": [
    {
      "default": 0.08,
      "key": "INTEREST_RATE",
      "unit": "share of debt paid as interest each year"
    },
    {
      "default": 14.9,
      "key": "TAX_PER_10K",
      "unit": "$M of tax collected per 10,000 residents"
    },
    {
      "default": 5,
      "key": "SAFETY_CUT",
      "unit": "service points lost per coin cut below the 3-coin plan"
    },
    {
      "default": 3,
      "key": "SAFETY_ADD",
      "unit": "service points gained per coin added above the 3-coin plan"
    },
    {
      "default": 1,
      "key": "TRANSIT_COLLAPSE_AT",
      "unit": "coins at or below which transit collapses"
    },
    {
      "default": -12,
      "key": "TRANSIT_COLLAPSE_PENALTY",
      "unit": "service points lost when transit collapses"
    },
    {
      "default": 3,
      "key": "TRANSIT_PER_COIN",
      "unit": "service points per coin"
    },
    {
      "default": 2,
      "key": "WORKS_SCORE_PER_COIN",
      "unit": "service points per coin"
    },
    {
      "default": 1.0,
      "key": "WORKS_BACKLOG_PER_COIN",
      "unit": "$M of backlog cleared or added per coin"
    },
    {
      "default": 0.3,
      "key": "PARKS_FADE",
      "unit": "share of the gap to baseline that fades back each year"
    },
    {
      "default": 4,
      "key": "PARKS_ADD",
      "unit": "service points per coin added"
    },
    {
      "default": 3,
      "key": "PARKS_CUT",
      "unit": "service points lost per coin cut"
    },
    {
      "default": 3,
      "key": "HOUSING_PER_COIN",
      "unit": "service points per coin, delivered the next year"
    },
    {
      "default": 1,
      "key": "HOUSING_LAG",
      "unit": "years before housing money is felt"
    },
    {
      "default": 1,
      "key": "EDU_SCORE_NOW",
      "unit": "service points per coin, felt immediately"
    },
    {
      "default": 2,
      "key": "EDU_SCORE_LAGGED",
      "unit": "service points per coin, felt after the lag"
    },
    {
      "default": 0.005,
      "key": "EDU_TAXBASE_PER_COIN",
      "unit": "share of tax base gained per coin"
    },
    {
      "default": 0.015,
      "key": "EDU_TAXBASE_CAP",
      "unit": "maximum share of tax base a single year can move"
    },
    {
      "default": 2,
      "key": "EDU_LAG",
      "unit": "years before education outcomes appear"
    },
    {
      "default": 55,
      "key": "SATISFACTION_NEUTRAL",
      "unit": "satisfaction level at which population holds steady"
    },
    {
      "default": 0.002,
      "key": "POP_PER_SAT_POINT",
      "unit": "share of population moved per satisfaction point"
    },
    {
      "default": 0.015,
      "key": "POP_CHANGE_CAP",
      "unit": "maximum share of population that can move in one year"
    },
    {
      "default": 20.0,
      "key": "BLOWOUT_THRESHOLD",
      "unit": "$M of backlog at which deferred work starts failing"
    },
    {
      "default": 5.0,
      "key": "BLOWOUT_CHUNK",
      "unit": "$M of the oldest deferred work that fails at once"
    },
    {
      "default": 4,
      "key": "BLOWOUT_COST_MULT",
      "unit": "how many times more an emergency repair costs"
    },
    {
      "default": 12,
      "key": "BLOWOUT_WORKS_HIT",
      "unit": "service points lost when deferred work fails"
    },
    {
      "default": 2,
      "key": "DISTRESS_YEARS_TO_TAKEOVER",
      "unit": "consecutive shortfall years before the state steps in"
    },
    {
      "default": 38.7,
      "key": "TERM_GOOD",
      "unit": "term score needed to pass"
    },
    {
      "default": 50.0,
      "key": "LEGACY_GOOD",
      "unit": "legacy score needed to pass"
    }
  ],
  "ruleSets": [
    {
      "coefficientCount": 29,
      "createdAt": "2026-07-29T20:46:45.782126",
      "createdById": null,
      "id": 1,
      "isActive": true,
      "name": "Baseline bible (as coded)",
      "notes": "Seeded automatically from engine/rules.py on first start.",
      "version": 1
    }
  ]
}
```


### Publish a new bible version

`POST /api/admin/rules` → **201**

Administrator token required.

Unchanged coefficients are copied forward with their existing citations. A changed one must supply a new citation or the request is refused. Response trimmed for length.


**Database effect:** `rule_sets` — one row inserted, plus one `rule_coefficients` row per editable coefficient


**Request**

```json
{
  "name": "v2 — revised tax take",
  "notes": "Recalculated from the 2025 adopted budget.",
  "changes": [
    {
      "key": "TAX_PER_10K",
      "value": 15.4,
      "sourceCitation": "City of Scranton 2025 adopted budget, total revenue divided by 2020 Census population (76,328).",
      "sourceUrl": "https://scrantonpa.gov/"
    }
  ],
  "activate": false
}
```


**Response**

```json
{
  "changedKeys": [
    "TAX_PER_10K"
  ],
  "ruleSet": {
    "coefficientCount": 29,
    "coefficients": [
      {
        "key": "BLOWOUT_CHUNK",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of the oldest deferred work that fails at once",
        "value": 5.0
      },
      {
        "key": "BLOWOUT_COST_MULT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "how many times more an emergency repair costs",
        "value": 4.0
      },
      {
        "key": "BLOWOUT_THRESHOLD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog at which deferred work starts failing",
        "value": 20.0
      },
      {
        "key": "BLOWOUT_WORKS_HIT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when deferred work fails",
        "value": 12.0
      },
      {
        "key": "DISTRESS_YEARS_TO_TAKEOVER",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "consecutive shortfall years before the state steps in",
        "value": 2.0
      },
      {
        "key": "EDU_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before education outcomes appear",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_LAGGED",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt after the lag",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_NOW",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt immediately",
        "value": 1.0
      },
      {
        "key": "EDU_TAXBASE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of tax base a single year can move",
        "value": 0.015
      },
      {
        "key": "EDU_TAXBASE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of tax base gained per coin",
        "value": 0.005
      },
      {
        "key": "HOUSING_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before housing money is felt",
        "value": 1.0
      },
      {
        "key": "HOUSING_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, delivered the next year",
        "value": 3.0
      },
      {
        "key": "INTEREST_RATE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of debt paid as interest each year",
        "value": 0.08
      },
      {
        "key": "LEGACY_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "legacy score needed to pass",
        "value": 50.0
      },
      {
        "key": "PARKS_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin added",
        "value": 4.0
      },
      {
        "key": "PARKS_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut",
        "value": 3.0
      },
      {
        "key": "PARKS_FADE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of the gap to baseline that fades back each year",
        "value": 0.3
      },
      {
        "key": "POP_CHANGE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of population that can move in one year",
        "value": 0.015
      },
      {
        "key": "POP_PER_SAT_POINT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of population moved per satisfaction point",
        "value": 0.002
      },
      {
        "key": "SAFETY_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points gained per coin added above the 3-coin plan",
        "value": 3.0
      },
      {
        "key": "SAFETY_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut below the 3-coin plan",
        "value": 5.0
      },
      {
        "key": "SATISFACTION_NEUTRAL",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "satisfaction level at which population holds steady",
        "value": 55.0
      },
      {
        "key": "TAX_PER_10K",
        "sourceCitation": "City of Scranton 2025 adopted budget, total revenue divided by 2020 Census population (76,328).",
        "sourceUrl": "https://scrantonpa.gov/",
        "unit": "$M of tax collected per 10,000 residents",
        "value": 15.4
      },
      {
        "key": "TERM_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "term score needed to pass",
        "value": 38.7
      },
      {
        "key": "TRANSIT_COLLAPSE_AT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "coins at or below which transit collapses",
        "value": 1.0
      },
      {
        "key": "TRANSIT_COLLAPSE_PENALTY",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when transit collapses",
        "value": -12.0
      },
      {
        "key": "TRANSIT_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 3.0
      },
      {
        "key": "WORKS_BACKLOG_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog cleared or added per coin",
        "value": 1.0
      },
      {
        "key": "WORKS_SCORE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 2.0
      }
    ],
    "createdAt": "2026-07-29T20:46:46.602175",
    "createdById": 2,
    "id": 2,
    "isActive": false,
    "name": "v2 — revised tax take",
    "notes": "Recalculated from the 2025 adopted budget.",
    "version": 2
  }
}
```


### Publish without a citation

`POST /api/admin/rules` → **400**

Administrator token required.

Refused. No rule_sets row is created.


**Database effect:** none; this request was rejected before a successful write.


**Request**

```json
{
  "name": "unsourced",
  "changes": [
    {
      "key": "TAX_PER_10K",
      "value": 20
    }
  ]
}
```


**Response**

```json
{
  "error": "changes[0] needs a sourceCitation of at least 10 characters. Every coefficient must state its basis."
}
```


### Activate a version

`POST /api/admin/rules/2/activate` → **200**

Administrator token required.

Exactly one version is active at a time. `appliedOverrides` lists what now differs from the code defaults. Response trimmed for length.


**Database effect:** `rule_sets.is_active` — cleared on all rows, set on one


**Request**

_Request body: none._


**Response**

```json
{
  "appliedOverrides": {
    "TAX_PER_10K": 15.4
  },
  "ruleSet": {
    "coefficientCount": 29,
    "coefficients": [
      {
        "key": "BLOWOUT_CHUNK",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of the oldest deferred work that fails at once",
        "value": 5.0
      },
      {
        "key": "BLOWOUT_COST_MULT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "how many times more an emergency repair costs",
        "value": 4.0
      },
      {
        "key": "BLOWOUT_THRESHOLD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog at which deferred work starts failing",
        "value": 20.0
      },
      {
        "key": "BLOWOUT_WORKS_HIT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when deferred work fails",
        "value": 12.0
      },
      {
        "key": "DISTRESS_YEARS_TO_TAKEOVER",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "consecutive shortfall years before the state steps in",
        "value": 2.0
      },
      {
        "key": "EDU_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before education outcomes appear",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_LAGGED",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt after the lag",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_NOW",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt immediately",
        "value": 1.0
      },
      {
        "key": "EDU_TAXBASE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of tax base a single year can move",
        "value": 0.015
      },
      {
        "key": "EDU_TAXBASE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of tax base gained per coin",
        "value": 0.005
      },
      {
        "key": "HOUSING_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before housing money is felt",
        "value": 1.0
      },
      {
        "key": "HOUSING_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, delivered the next year",
        "value": 3.0
      },
      {
        "key": "INTEREST_RATE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of debt paid as interest each year",
        "value": 0.08
      },
      {
        "key": "LEGACY_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "legacy score needed to pass",
        "value": 50.0
      },
      {
        "key": "PARKS_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin added",
        "value": 4.0
      },
      {
        "key": "PARKS_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut",
        "value": 3.0
      },
      {
        "key": "PARKS_FADE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of the gap to baseline that fades back each year",
        "value": 0.3
      },
      {
        "key": "POP_CHANGE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of population that can move in one year",
        "value": 0.015
      },
      {
        "key": "POP_PER_SAT_POINT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of population moved per satisfaction point",
        "value": 0.002
      },
      {
        "key": "SAFETY_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points gained per coin added above the 3-coin plan",
        "value": 3.0
      },
      {
        "key": "SAFETY_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut below the 3-coin plan",
        "value": 5.0
      },
      {
        "key": "SATISFACTION_NEUTRAL",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "satisfaction level at which population holds steady",
        "value": 55.0
      },
      {
        "key": "TAX_PER_10K",
        "sourceCitation": "City of Scranton 2025 adopted budget, total revenue divided by 2020 Census population (76,328).",
        "sourceUrl": "https://scrantonpa.gov/",
        "unit": "$M of tax collected per 10,000 residents",
        "value": 15.4
      },
      {
        "key": "TERM_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "term score needed to pass",
        "value": 38.7
      },
      {
        "key": "TRANSIT_COLLAPSE_AT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "coins at or below which transit collapses",
        "value": 1.0
      },
      {
        "key": "TRANSIT_COLLAPSE_PENALTY",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when transit collapses",
        "value": -12.0
      },
      {
        "key": "TRANSIT_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 3.0
      },
      {
        "key": "WORKS_BACKLOG_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog cleared or added per coin",
        "value": 1.0
      },
      {
        "key": "WORKS_SCORE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 2.0
      }
    ],
    "createdAt": "2026-07-29T20:46:46.602175",
    "createdById": 2,
    "id": 2,
    "isActive": true,
    "name": "v2 — revised tax take",
    "notes": "Recalculated from the 2025 adopted budget.",
    "version": 2
  }
}
```


### Read one version

`GET /api/admin/rules/2` → **200**

Administrator token required.

Every coefficient with its citation. Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "ruleSet": {
    "coefficientCount": 29,
    "coefficients": [
      {
        "key": "BLOWOUT_CHUNK",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of the oldest deferred work that fails at once",
        "value": 5.0
      },
      {
        "key": "BLOWOUT_COST_MULT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "how many times more an emergency repair costs",
        "value": 4.0
      },
      {
        "key": "BLOWOUT_THRESHOLD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog at which deferred work starts failing",
        "value": 20.0
      },
      {
        "key": "BLOWOUT_WORKS_HIT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when deferred work fails",
        "value": 12.0
      },
      {
        "key": "DISTRESS_YEARS_TO_TAKEOVER",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "consecutive shortfall years before the state steps in",
        "value": 2.0
      },
      {
        "key": "EDU_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before education outcomes appear",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_LAGGED",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt after the lag",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_NOW",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt immediately",
        "value": 1.0
      },
      {
        "key": "EDU_TAXBASE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of tax base a single year can move",
        "value": 0.015
      },
      {
        "key": "EDU_TAXBASE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of tax base gained per coin",
        "value": 0.005
      },
      {
        "key": "HOUSING_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before housing money is felt",
        "value": 1.0
      },
      {
        "key": "HOUSING_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, delivered the next year",
        "value": 3.0
      },
      {
        "key": "INTEREST_RATE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of debt paid as interest each year",
        "value": 0.08
      },
      {
        "key": "LEGACY_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "legacy score needed to pass",
        "value": 50.0
      },
      {
        "key": "PARKS_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin added",
        "value": 4.0
      },
      {
        "key": "PARKS_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut",
        "value": 3.0
      },
      {
        "key": "PARKS_FADE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of the gap to baseline that fades back each year",
        "value": 0.3
      },
      {
        "key": "POP_CHANGE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of population that can move in one year",
        "value": 0.015
      },
      {
        "key": "POP_PER_SAT_POINT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of population moved per satisfaction point",
        "value": 0.002
      },
      {
        "key": "SAFETY_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points gained per coin added above the 3-coin plan",
        "value": 3.0
      },
      {
        "key": "SAFETY_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut below the 3-coin plan",
        "value": 5.0
      },
      {
        "key": "SATISFACTION_NEUTRAL",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "satisfaction level at which population holds steady",
        "value": 55.0
      },
      {
        "key": "TAX_PER_10K",
        "sourceCitation": "City of Scranton 2025 adopted budget, total revenue divided by 2020 Census population (76,328).",
        "sourceUrl": "https://scrantonpa.gov/",
        "unit": "$M of tax collected per 10,000 residents",
        "value": 15.4
      },
      {
        "key": "TERM_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "term score needed to pass",
        "value": 38.7
      },
      {
        "key": "TRANSIT_COLLAPSE_AT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "coins at or below which transit collapses",
        "value": 1.0
      },
      {
        "key": "TRANSIT_COLLAPSE_PENALTY",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when transit collapses",
        "value": -12.0
      },
      {
        "key": "TRANSIT_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 3.0
      },
      {
        "key": "WORKS_BACKLOG_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog cleared or added per coin",
        "value": 1.0
      },
      {
        "key": "WORKS_SCORE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 2.0
      }
    ],
    "createdAt": "2026-07-29T20:46:46.602175",
    "createdById": 2,
    "id": 2,
    "isActive": true,
    "name": "v2 — revised tax take",
    "notes": "Recalculated from the 2025 adopted budget.",
    "version": 2
  }
}
```


### Publish a draft to withdraw

`POST /api/admin/rules` → **201**

Administrator token required.

Created but not activated. Response trimmed for length.


**Database effect:** `rule_sets` — one row inserted, plus one `rule_coefficients` row per editable coefficient


**Request**

```json
{
  "name": "v3 — draft, later withdrawn",
  "changes": [
    {
      "key": "TERM_GOOD",
      "value": 36.0,
      "sourceCitation": "Draft recalibration, withdrawn before activation."
    }
  ]
}
```


**Response**

```json
{
  "changedKeys": [
    "TERM_GOOD"
  ],
  "ruleSet": {
    "coefficientCount": 29,
    "coefficients": [
      {
        "key": "BLOWOUT_CHUNK",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of the oldest deferred work that fails at once",
        "value": 5.0
      },
      {
        "key": "BLOWOUT_COST_MULT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "how many times more an emergency repair costs",
        "value": 4.0
      },
      {
        "key": "BLOWOUT_THRESHOLD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog at which deferred work starts failing",
        "value": 20.0
      },
      {
        "key": "BLOWOUT_WORKS_HIT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when deferred work fails",
        "value": 12.0
      },
      {
        "key": "DISTRESS_YEARS_TO_TAKEOVER",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "consecutive shortfall years before the state steps in",
        "value": 2.0
      },
      {
        "key": "EDU_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before education outcomes appear",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_LAGGED",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt after the lag",
        "value": 2.0
      },
      {
        "key": "EDU_SCORE_NOW",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, felt immediately",
        "value": 1.0
      },
      {
        "key": "EDU_TAXBASE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of tax base a single year can move",
        "value": 0.015
      },
      {
        "key": "EDU_TAXBASE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of tax base gained per coin",
        "value": 0.005
      },
      {
        "key": "HOUSING_LAG",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "years before housing money is felt",
        "value": 1.0
      },
      {
        "key": "HOUSING_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin, delivered the next year",
        "value": 3.0
      },
      {
        "key": "INTEREST_RATE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of debt paid as interest each year",
        "value": 0.08
      },
      {
        "key": "LEGACY_GOOD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "legacy score needed to pass",
        "value": 50.0
      },
      {
        "key": "PARKS_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin added",
        "value": 4.0
      },
      {
        "key": "PARKS_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut",
        "value": 3.0
      },
      {
        "key": "PARKS_FADE",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of the gap to baseline that fades back each year",
        "value": 0.3
      },
      {
        "key": "POP_CHANGE_CAP",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "maximum share of population that can move in one year",
        "value": 0.015
      },
      {
        "key": "POP_PER_SAT_POINT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "share of population moved per satisfaction point",
        "value": 0.002
      },
      {
        "key": "SAFETY_ADD",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points gained per coin added above the 3-coin plan",
        "value": 3.0
      },
      {
        "key": "SAFETY_CUT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost per coin cut below the 3-coin plan",
        "value": 5.0
      },
      {
        "key": "SATISFACTION_NEUTRAL",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "satisfaction level at which population holds steady",
        "value": 55.0
      },
      {
        "key": "TAX_PER_10K",
        "sourceCitation": "City of Scranton 2025 adopted budget, total revenue divided by 2020 Census population (76,328).",
        "sourceUrl": "https://scrantonpa.gov/",
        "unit": "$M of tax collected per 10,000 residents",
        "value": 15.4
      },
      {
        "key": "TERM_GOOD",
        "sourceCitation": "Draft recalibration, withdrawn before activation.",
        "sourceUrl": null,
        "unit": "term score needed to pass",
        "value": 36.0
      },
      {
        "key": "TRANSIT_COLLAPSE_AT",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "coins at or below which transit collapses",
        "value": 1.0
      },
      {
        "key": "TRANSIT_COLLAPSE_PENALTY",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points lost when transit collapses",
        "value": -12.0
      },
      {
        "key": "TRANSIT_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 3.0
      },
      {
        "key": "WORKS_BACKLOG_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "$M of backlog cleared or added per coin",
        "value": 1.0
      },
      {
        "key": "WORKS_SCORE_PER_COIN",
        "sourceCitation": "Initial value from engine/rules.py; basis documented in docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md.",
        "sourceUrl": null,
        "unit": "service points per coin",
        "value": 2.0
      }
    ],
    "createdAt": "2026-07-29T20:46:46.626014",
    "createdById": 2,
    "id": 3,
    "isActive": false,
    "name": "v3 — draft, later withdrawn",
    "notes": null,
    "version": 3
  }
}
```


### Withdraw an unused version

`DELETE /api/admin/rules/3` → **200**

Administrator token required.

Only possible while a version is inactive and no run was played under it. The active version and any version with runs attached return 409, because deleting either would make past results unreproducible.


**Database effect:** `rule_sets` deleted; `rule_coefficients` removed by cascade


**Request**

_Request body: none._


**Response**

```json
{
  "deleted": true,
  "id": 3
}
```


---

## 7. Administrator — deck and analytics


### Deck with administrator settings

`GET /api/admin/events` → **200**

Administrator token required.

Card effects are code with tests behind them and are not editable here. Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "deck": [
    {
      "appears": "This card can appear during an economic slowdown, high inflation, climate stress, or another public emergency.",
      "choicePrompt": "How should the city use the emergency money?",
      "choices": [
        {
          "detail": "Resident satisfaction rises by 8 points this year. City debt and the repair backlog do not change.",
          "id": "community",
          "label": "Help families now"
        },
        {
          "detail": "The repair backlog falls by $8M and city debt falls by $20M. There is no immediate satisfaction boost.",
          "id": "infrastructure",
          "label": "Repair the city and reduce debt"
        }
      ],
      "enabled": true,
      "headlineOverride": null,
      "id": "federal_rescue",
      "impact": "You choose between helping residents now or improving the city's finances and unfinished repairs.",
      "kind": "choice",
      "real": "Scranton received $68.7M in American Rescue Plan Act funding. City Council directed $1.5M of it to grants for child care and educational programs.",
      "source": "City of Scranton — American Rescue Plan Act (ARPA)",
      "summary": "The federal government gives the city one-time emergency money. You cannot add it to the normal yearly wallet. You must choose how to use it.",
      "summaryOverride": null,
      "title": "Emergency Money from the Federal Government",
      "url": "https://scrantonpa.gov/arpa/"
    },
    {
      "appears": "This card can appear when the city has a lot of debt compared with its income.",
      "choicePrompt": "Should the city sell its sewer system?",
      "choices": [
        {
          "detail": "City debt falls by $40M now. Resident satisfaction falls by 4 points, and city income falls by $2M every year after this.",
          "id": "sell",
          "label": "Sell it and reduce debt"
        },
        {
          "detail": "Nothing changes now. The city keeps the sewer system and the income it produces, but debt does not fall.",
          "id": "keep",
          "label": "Keep it and keep future income"
        }
      ],
      "enabled": true,
      "headlineOverride": null,
      "id": "sewer_sale",
      "impact": "Selling reduces debt now, but the city loses future income and residents may pay higher sewer bills.",
      "kind": "choice",
      "real": "In 2016 Pennsylvania American Water acquired the Scranton Sewer Authority for $195M. The city expected to net $95M; costs reduced it to about $83M. A majority of the proceeds retired more than $40M of high-coupon debt and $22.9M went to the pension plans. S&P upgraded the city in August 2017.",
      "source": "PA PUC approval / Governing coverage of the sale",
      "summary": "A private water company offers to buy the sewer system owned by the city. The offer is only for the sewer system, not the whole city.",
      "summaryOverride": null,
      "title": "Sewer System Sale Offer",
      "url": "https://www.puc.pa.gov/press-release/2016/puc-grants-conditional-approval-for-sale-of-scranton-sewer-system-to-pennsylvania-american-water-company"
    },
    {
      "appears": "This card can appear in any year.",
      "choicePrompt": null,
      "enabled": true,
      "headlineOverride": null,
      "id": "back_pay",
      "impact": "The city must pay $3M a year for 3 years. Future yearly wallets may be smaller, and Public Safety loses 5 service points this year.",
      "kind": "direct",
      "real": "In 2011 the Pennsylvania Supreme Court ruled for Scranton's police and fire unions. A $21M judgment followed; the eventual settlement was close to $30M.",
      "source": "Scranton Police/Fire Unions Get $21M Judgment / WHYY on the settlement terms",
      "summary": "A court says the city owes employees money that should have been paid earlier. The city cannot refuse the bill.",
      "summaryOverride": null,
      "title": "Employee Back Pay Bill",
      "url": "https://whyy.org/articles/scranton-settles-on-payment-terms-for-2011-union-judgement/"
    },
    {
      "appears": "This card can appear in any year. You do not choose the result.",
      "branches": [
        {
          "detail": "City debt rises by $10M, satisfaction falls by 8 points, and Public Works loses 10 service points.",
          "id": "disaster",
          "label": "Streets flooded because the repair backlog is large"
        },
        {
          "detail": "The city avoids major damage. Satisfaction falls by only 2 points.",
          "id": "held",
          "label": "The drainage held because the repair backlog is small"
        }
      ],
      "choicePrompt": null,
      "enabled": true,
      "headlineOverride": null,
      "id": "flash_flood",
      "impact": "A smaller backlog limits the damage. A large backlog causes flooded streets, $10M of new debt, and larger service and satisfaction losses.",
      "kind": "conditional",
      "real": "On September 9, 2023 up to six inches of rain fell on Scranton in 90 minutes, causing more than $10M in damage to public and private property.",
      "source": "Clean-up underway after deadly flooding in Northeast Pa. — WVIA",
      "summary": "A major storm hits the city. The model checks the repair backlog from your earlier Public Works budgets.",
      "summaryOverride": null,
      "title": "Major Flood",
      "url": "https://www.wvia.org/news/local/2023-09-11/clean-up-underway-after-deadly-flooding-in-northeast-pa"
    },
    {
      "appears": "This card can appear when the city still has unfinished repair work.",
      "choicePrompt": "Should the city pay $1M to receive the grant?",
      "choices": [
        {
          "detail": "The city pays $1M and the repair backlog falls by $3M.",
          "id": "accept",
          "label": "Accept the grant"
        },
        {
          "detail": "The city pays nothing, but the repair backlog and flood risk do not improve.",
          "id": "decline",
          "label": "Turn down the grant"
        }
      ],
      "enabled": true,
      "headlineOverride": null,
      "id": "fema_grant",
      "impact": "Accepting costs the city money now but reduces unfinished repairs and future flood risk.",
      "kind": "choice",
      "real": "After the 2023 flood, Scranton pursued a FEMA BRIC grant of $2,717,213 to acquire and demolish 18 damaged properties and three vacant lots.",
      "source": "Scranton Makes Progress on Multiple Stormwater Projects — City of Scranton",
      "summary": "The federal government offers to pay part of a flood-protection project. The city receives the help only if it also pays $1M.",
      "summaryOverride": null,
      "title": "Help Paying for Flood Protection",
      "url": "https://scrantonpa.gov/scranton-makes-progress-on-multiple-stormwater-projects/"
    },
    {
      "appears": "This card can appear in any year.",
      "choicePrompt": null,
      "enabled": true,
      "headlineOverride": null,
      "id": "pandemic_shock",
      "impact": "City income falls by 3.8% this year and satisfaction falls by 2 points. The income loss does not continue automatically next year.",
      "kind": "direct",
      "real": "Scranton's COVID-related revenue shortfall for 2021 was about $4.4M, roughly 3.8% of the budget, concentrated in wage taxes, and was expected to recover.",
      "source": "City of Scranton 2021 Budget",
      "summary": "A public health emergency closes some businesses and reduces work in the city.",
      "summaryOverride": null,
      "title": "Health Emergency",
      "url": "https://legistarweb-production.s3.amazonaws.com/uploads/attachment/pdf/752455/Ordinance_-_2020_Budget_2021.pdf"
    },
    {
      "appears": "This card can appear after several years of manageable debt and no financial emergency.",
      "choicePrompt": null,
      "enabled": true,
      "headlineOverride": null,
      "id": "credit_upgrade",
      "impact": "The interest rate falls to 6.5% and satisfaction rises by 2 points. Lower interest can leave more money in future yearly wallets.",
      "kind": "direct",
      "real": "Scranton exited Act 47 in January 2022. In 2023 S&P raised the city to investment grade for the first time in twelve years (BB+ to BBB-), and in March 2024 raised it two more notches to BBB+ with a positive outlook.",
      "source": "S&P Upgrades Scranton to Investment Grade Status",
      "summary": "The city has managed its finances well, so lenders charge less interest.",
      "summaryOverride": null,
      "title": "Lower Borrowing Costs",
      "url": "https://fox56.com/news/local/sp-upgrades-scranton-to-investment-grade-status"
    },
    {
      "appears": "Any year.",
      "choicePrompt": null,
      "count": 3,
      "enabled": true,
      "headlineOverride": null,
      "id": "no_event",
      "impact": "No additional event effect.",
      "kind": "none",
      "real": null,
      "source": null,
      "summary": "Three cards mean that no major outside event happens that year.",
      "summaryOverride": null,
      "title": "Quiet Year",
      "url": null
    }
  ],
  "editableFields": [
    "enabled",
    "headline",
    "summary"
  ],
  "note": "Card effects are code with tests behind them and are not editable through the API."
}
```


### Disable an event card

`PATCH /api/admin/events/flash_flood` → **200**

Administrator token required.

Writes event_card_settings. The card immediately stops appearing in GET /api/events and in the eligible pool.


**Database effect:** `event_card_settings` — one row inserted or updated


**Request**

```json
{
  "enabled": false
}
```


**Response**

```json
{
  "setting": {
    "enabled": false,
    "eventId": "flash_flood",
    "headlineOverride": null,
    "summaryOverride": null,
    "updatedAt": "2026-07-29T20:46:46.657800",
    "updatedById": 2
  }
}
```


### Analytics

`GET /api/admin/analytics` → **200**

Administrator token required.

Runs played, how they ended, and the year unfinished runs stopped on.


**Request**

_Request body: none._


**Response**

```json
{
  "abandonedAtYear": {
    "1": 1
  },
  "activeRuleSet": {
    "coefficientCount": 29,
    "createdAt": "2026-07-29T20:46:46.602175",
    "createdById": 2,
    "id": 2,
    "isActive": true,
    "name": "v2 — revised tax take",
    "notes": "Recalculated from the 2025 adopted budget.",
    "version": 2
  },
  "publishedOdds": {
    "note": "Measured by `python -m engine.sweep` against the coded defaults. Regenerate after changing coefficients.",
    "odds": {
      "durable": 6.2,
      "failed": 41.2,
      "foundation": 39.0,
      "short-term": 13.2,
      "takeover": 0.2
    },
    "sample": 400
  },
  "runsByMode": {
    "future": 1
  },
  "runsByStatus": {
    "draft": 1
  },
  "totals": {
    "players": 1,
    "runs": 1,
    "yearsSettled": 1
  }
}
```


---

## 8. Historical backtesting


### List historical windows

`GET /api/backtests/windows` → **200**

No authentication.

Public. Empty until an administrator uploads one.


**Request**

_Request body: none._


**Response**

```json
{
  "windows": []
}
```


### Upload a window as a player

`POST /api/backtests/windows` → **403**

Administrator token required.

Historical data is administrator-only, so a player cannot invent city history and then validate against it.


**Database effect:** none; this request was rejected before a successful write.


**Request**

```json
{
  "name": "attempted upload"
}
```


**Response**

```json
{
  "error": "Administrator access is required."
}
```


### Upload a historical window

`POST /api/backtests/windows` → **201**

Administrator token required.

A documented five-year input/output dataset. Administrator only, so a player cannot invent city history and then validate the model against it. Response trimmed for length.


**Database effect:** `backtest_windows` — one row inserted


**Request**

```json
{
  "name": "Documentation fixture window (not real city data)",
  "city": "Test City",
  "startYear": 2019,
  "endYear": 2023,
  "sourceUrl": "https://example.test/documented-source",
  "sourceNotes": "Synthetic window generated for the API documentation.",
  "initialState": {
    "population": 76000.0,
    "revenue": 113.24,
    "debt": 140.0,
    "fixedCosts": 84.0,
    "backlog": 15.0,
    "interestRate": 0.08,
    "scores": {
      "safety": 52,
      "transit": 52,
      "works": 52,
      "parks": 52,
      "housing": 52,
      "education": 52
    }
  },
  "historicalInputs": [
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        3,
        3,
        3
      ],
      "eventId": null,
      "eventChoice": null
    },
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        3,
        3,
        2
      ],
      "eventId": null,
      "eventChoice": null
    },
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        3,
        3,
        2
      ],
      "eventId": null,
      "eventChoice": null
    },
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        3,
        2,
        2
      ],
      "eventId": null,
      "eventChoice": null
    },
    {
      "condition": "baseline",
      "allocation": [
        3,
        3,
        3,
        2,
        2,
        2
      ],
      "eventId": null,
      "eventChoice": null
    }
  ],
  "actualOutcomes": [
    {
      "population": 75544,
      "revenue": 112.56,
      "debt": 140.0,
      "backlog": 15.0
    },
    {
      "population": 75091,
      "revenue": 111.89,
      "debt": 140.0,
      "backlog": 15.0
    },
    {
      "population": 74640,
      "revenue": 111.21,
      "debt": 140.0,
      "backlog": 15.0
    },
    {
      "population": 74192,
      "revenue": 109.99,
      "debt": 140.0,
      "backlog": 15.0
    },
    {
      "population": 73614,
      "revenue": 108.59,
      "debt": 140.0,
      "backlog": 15.0
    }
  ]
}
```


**Response**

```json
{
  "window": {
    "actualOutcomes": [
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 75544,
        "revenue": 112.56,
        "yearNumber": 1
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 75091,
        "revenue": 111.89,
        "yearNumber": 2
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 74640,
        "revenue": 111.21,
        "yearNumber": 3
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 74192,
        "revenue": 109.99,
        "yearNumber": 4
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 73614,
        "revenue": 108.59,
        "yearNumber": 5
      }
    ],
    "city": "Test City",
    "createdAt": "2026-07-29T20:46:46.685154",
    "endYear": 2023,
    "historicalInputs": [
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          3
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          2,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          2,
          2,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      }
    ],
    "id": 1,
    "initialState": {
      "backlog": 15.0,
      "debt": 140.0,
      "fixedCosts": 84.0,
      "interestRate": 0.08,
      "population": 76000.0,
      "revenue": 113.24,
      "scores": {
        "education": 52,
        "housing": 52,
        "parks": 52,
        "safety": 52,
        "transit": 52,
        "works": 52
      }
    },
    "name": "Documentation fixture window (not real city data)",
    "sourceNotes": "Synthetic window generated for the API documentation.",
    "sourceUrl": "https://example.test/documented-source",
    "startYear": 2019,
    "validationMetrics": [
      "backlog",
      "debt",
      "population",
      "revenue"
    ]
  }
}
```


### Read one window

`GET /api/backtests/windows/1` → **200**

No authentication.

Includes the inputs, the recorded outcomes, and which metrics can be scored. Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "window": {
    "actualOutcomes": [
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 75544,
        "revenue": 112.56,
        "yearNumber": 1
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 75091,
        "revenue": 111.89,
        "yearNumber": 2
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 74640,
        "revenue": 111.21,
        "yearNumber": 3
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 74192,
        "revenue": 109.99,
        "yearNumber": 4
      },
      {
        "backlog": 15.0,
        "debt": 140.0,
        "population": 73614,
        "revenue": 108.59,
        "yearNumber": 5
      }
    ],
    "city": "Test City",
    "createdAt": "2026-07-29T20:46:46.685154",
    "endYear": 2023,
    "historicalInputs": [
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          3
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          3,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          3,
          2,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      },
      {
        "allocation": [
          3,
          3,
          3,
          2,
          2,
          2
        ],
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null
      }
    ],
    "id": 1,
    "initialState": {
      "backlog": 15.0,
      "debt": 140.0,
      "fixedCosts": 84.0,
      "interestRate": 0.08,
      "population": 76000.0,
      "revenue": 113.24,
      "scores": {
        "education": 52,
        "housing": 52,
        "parks": 52,
        "safety": 52,
        "transit": 52,
        "works": 52
      }
    },
    "name": "Documentation fixture window (not real city data)",
    "sourceNotes": "Synthetic window generated for the API documentation.",
    "sourceUrl": "https://example.test/documented-source",
    "startYear": 2019,
    "validationMetrics": [
      "backlog",
      "debt",
      "population",
      "revenue"
    ]
  }
}
```


### Run a backtest

`POST /api/backtests` → **201**

Bearer token required.

Replays recorded historical decisions through the engine and compares the model to what actually happened. Reports direction hit rate and mean absolute percentage error — honest accuracy, not a claim of prediction. Response trimmed for length.


**Database effect:** `simulation_runs` (1) + `simulation_years` (5) + `year_allocations` (30) + `year_results` (5) + `backtest_results` (1)


**Request**

```json
{
  "windowId": 1,
  "name": "Model check against 2019-2023"
}
```


**Response**

```json
{
  "run": {
    "backtestResult": {
      "comparison": {
        "coverage": 100.0,
        "directionAccuracy": 100.0,
        "meanAbsolutePercentageError": 0.0,
        "metricDefinitions": {
          "coverage": "Percent of the five-year window completed by the model.",
          "directionAccuracy": "Percent of annual metric movements whose direction matches the published result.",
          "meanAbsolutePercentageError": "Average absolute percentage difference between modeled and published values."
        },
        "rows": [
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 75544.0,
                "directionMatch": true,
                "modeled": 75544.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 112.56,
                "directionMatch": true,
                "modeled": 112.56,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 1
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 75091.0,
                "directionMatch": true,
                "modeled": 75091.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 111.89,
                "directionMatch": true,
                "modeled": 111.89,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 2
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 74640.0,
                "directionMatch": true,
                "modeled": 74640.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 111.21,
                "directionMatch": true,
                "modeled": 111.21,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 3
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 74192.0,
                "directionMatch": true,
                "modeled": 74192.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 109.99,
                "directionMatch": true,
                "modeled": 109.99,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 4
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 73614.0,
                "directionMatch": true,
                "modeled": 73614.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 108.59,
                "directionMatch": true,
                "modeled": 108.59,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 5
          }
        ],
        "validationMetrics": [
          "population",
          "revenue",
          "debt",
          "backlog"
        ]
      },
      "createdAt": "2026-07-29T20:46:46.724763",
      "directionAccuracy": 100.0,
      "id": 1,
      "meanAbsolutePercentageError": 0.0,
      "runId": 2,
      "windowId": 1
    },
    "createdAt": "2026-07-29T20:46:46.694874",
    "currentYear": 5,
    "id": 2,
    "mode": "backtest",
    "name": "Model check against 2019-2023",
    "ruleSetId": null,
    "seed": null,
    "startYear": 2019,
    "status": "completed",
    "updatedAt": "2026-07-29T20:46:46.694881",
    "userId": 1,
    "years": [
      {
        "allocation": {
          "education": 3,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 2,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 17,
          "population": 75544,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              3
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 17.36,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 17,
            "notes": [],
            "obligation": 0.0,
            "population": 75544,
            "populationChangePct": -0.6,
            "queued": [],
            "revenue": 112.56,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 52.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 1
          },
          "revenue": 112.56,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.696190",
        "yearNumber": 1
      },
      {
        "allocation": {
          "education": 2,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 3,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 17,
          "population": 75091,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 16.69,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 17,
            "notes": [],
            "obligation": 0.0,
            "population": 75091,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 4,
                "detail": "-2 points of education and -0.5% tax base in Year 4"
              }
            ],
            "revenue": 111.89,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  }
                ],
                "to": 51.0,
                "total": -1.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 51.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 2
          },
          "revenue": 111.89,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.700000",
        "yearNumber": 2
      },
      {
        "allocation": {
          "education": 2,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 4,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 16,
          "population": 74640,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 16.01,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 16,
            "notes": [],
            "obligation": 0.0,
            "population": 74640,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 4,
                "detail": "-2 points of education and -0.5% tax base in Year 4"
              },
              {
                "arrives": 5,
                "detail": "-2 points of education and -0.5% tax base in Year 5"
              }
            ],
            "revenue": 111.21,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 51.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  }
                ],
                "to": 50.0,
                "total": -1.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 50.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 3
          },
          "revenue": 111.21,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.704891",
        "yearNumber": 3
      },
      {
        "allocation": {
          "education": 2,
          "housing": 2,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 5,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 15,
          "population": 74192,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              2,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 14.79,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 15,
            "notes": [
              "Education cuts from two years ago are now reducing student support and education outcomes.",
              "A smaller citywide tax-base effect has also begun."
            ],
            "obligation": 0.0,
            "population": 74192,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 5,
                "detail": "-3 points of housing service in Year 5"
              },
              {
                "arrives": 5,
                "detail": "-2 points of education and -0.5% tax base in Year 5"
              },
              {
                "arrives": 6,
                "detail": "-2 points of education and -0.5% tax base in Year 6"
              }
            ],
            "revenue": 109.99,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 50.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  },
                  {
                    "amount": -2,
                    "why": "education funded in Year 2 reached students"
                  }
                ],
                "to": 47.0,
                "total": -3.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 47.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 0.995,
            "year": 4
          },
          "revenue": 109.99,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.712283",
        "yearNumber": 4
      },
      {
        "allocation": {
          "education": 2,
          "housing": 2,
          "parks": 2,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 6,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 13,
          "population": 73614,
          "report": {
            "allocations": [
              3,
              3,
              3,
              2,
              2,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 13.39,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 13,
            "notes": [
              "Housing projects funded earlier finished construction this year.",
              "Education cuts from two years ago are now reducing student support and education outcomes.",
              "A smaller citywide tax-base effect has also begun."
            ],
            "obligation": 0.0,
            "population": 73614,
            "populationChangePct": -0.78,
            "queued": [
              {
                "arrives": 6,
                "detail": "-3 points of housing service in Year 6"
              },
              {
                "arrives": 6,
                "detail": "-2 points of education and -0.5% tax base in Year 6"
              },
              {
                "arrives": 7,
                "detail": "-2 points of education and -0.5% tax base in Year 7"
              }
            ],
            "revenue": 108.59,
            "revenueIndex": 1.0,
            "satisfaction": 51.1,
            "scoreChanges": {
              "education": {
                "from": 47.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  },
                  {
                    "amount": -2,
                    "why": "education funded in Year 3 reached students"
                  }
                ],
                "to": 44.0,
                "total": -3.0
              },
              "housing": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -3,
                    "why": "housing funded in Year 4 finished construction"
                  }
                ],
                "to": 49.0,
                "total": -3.0
              },
              "parks": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -3,
                    "why": "2 coins instead of the 3-coin plan"
                  }
                ],
                "to": 49.0,
                "total": -3.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 44.0,
              "housing": 49.0,
              "parks": 49.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 0.99,
            "year": 5
          },
          "revenue": 108.59,
          "satisfaction": 51.1,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.718099",
        "yearNumber": 5
      }
    ]
  },
  "validation": {
    "comparison": {
      "coverage": 100.0,
      "directionAccuracy": 100.0,
      "meanAbsolutePercentageError": 0.0,
      "metricDefinitions": {
        "coverage": "Percent of the five-year window completed by the model.",
        "directionAccuracy": "Percent of annual metric movements whose direction matches the published result.",
        "meanAbsolutePercentageError": "Average absolute percentage difference between modeled and published values."
      },
      "rows": [
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 75544.0,
              "directionMatch": true,
              "modeled": 75544.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 112.56,
              "directionMatch": true,
              "modeled": 112.56,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 1
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 75091.0,
              "directionMatch": true,
              "modeled": 75091.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 111.89,
              "directionMatch": true,
              "modeled": 111.89,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 2
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 74640.0,
              "directionMatch": true,
              "modeled": 74640.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 111.21,
              "directionMatch": true,
              "modeled": 111.21,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 3
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 74192.0,
              "directionMatch": true,
              "modeled": 74192.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 109.99,
              "directionMatch": true,
              "modeled": 109.99,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 4
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 73614.0,
              "directionMatch": true,
              "modeled": 73614.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 108.59,
              "directionMatch": true,
              "modeled": 108.59,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 5
        }
      ],
      "validationMetrics": [
        "population",
        "revenue",
        "debt",
        "backlog"
      ]
    },
    "createdAt": "2026-07-29T20:46:46.724763",
    "directionAccuracy": 100.0,
    "id": 1,
    "meanAbsolutePercentageError": 0.0,
    "runId": 2,
    "windowId": 1
  },
  "window": {
    "city": "Test City",
    "createdAt": "2026-07-29T20:46:46.685154",
    "endYear": 2023,
    "id": 1,
    "name": "Documentation fixture window (not real city data)",
    "sourceNotes": "Synthetic window generated for the API documentation.",
    "sourceUrl": "https://example.test/documented-source",
    "startYear": 2019
  }
}
```


### Read a backtest result

`GET /api/backtests/2` → **200**

Bearer token required.

Response trimmed for length.


**Request**

_Request body: none._


**Response**

```json
{
  "run": {
    "backtestResult": {
      "comparison": {
        "coverage": 100.0,
        "directionAccuracy": 100.0,
        "meanAbsolutePercentageError": 0.0,
        "metricDefinitions": {
          "coverage": "Percent of the five-year window completed by the model.",
          "directionAccuracy": "Percent of annual metric movements whose direction matches the published result.",
          "meanAbsolutePercentageError": "Average absolute percentage difference between modeled and published values."
        },
        "rows": [
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 75544.0,
                "directionMatch": true,
                "modeled": 75544.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 112.56,
                "directionMatch": true,
                "modeled": 112.56,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 1
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 75091.0,
                "directionMatch": true,
                "modeled": 75091.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 111.89,
                "directionMatch": true,
                "modeled": 111.89,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 2
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 74640.0,
                "directionMatch": true,
                "modeled": 74640.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 111.21,
                "directionMatch": true,
                "modeled": 111.21,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 3
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 74192.0,
                "directionMatch": true,
                "modeled": 74192.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 109.99,
                "directionMatch": true,
                "modeled": 109.99,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 4
          },
          {
            "metrics": {
              "backlog": {
                "absoluteError": 0.0,
                "actual": 15.0,
                "directionMatch": true,
                "modeled": 15.0,
                "percentageError": 0.0
              },
              "debt": {
                "absoluteError": 0.0,
                "actual": 140.0,
                "directionMatch": true,
                "modeled": 140.0,
                "percentageError": 0.0
              },
              "population": {
                "absoluteError": 0.0,
                "actual": 73614.0,
                "directionMatch": true,
                "modeled": 73614.0,
                "percentageError": 0.0
              },
              "revenue": {
                "absoluteError": 0.0,
                "actual": 108.59,
                "directionMatch": true,
                "modeled": 108.59,
                "percentageError": 0.0
              }
            },
            "modeled": true,
            "yearNumber": 5
          }
        ],
        "validationMetrics": [
          "population",
          "revenue",
          "debt",
          "backlog"
        ]
      },
      "createdAt": "2026-07-29T20:46:46.724763",
      "directionAccuracy": 100.0,
      "id": 1,
      "meanAbsolutePercentageError": 0.0,
      "runId": 2,
      "windowId": 1
    },
    "createdAt": "2026-07-29T20:46:46.694874",
    "currentYear": 5,
    "id": 2,
    "mode": "backtest",
    "name": "Model check against 2019-2023",
    "ruleSetId": null,
    "seed": null,
    "startYear": 2019,
    "status": "completed",
    "updatedAt": "2026-07-29T20:46:46.694881",
    "userId": 1,
    "years": [
      {
        "allocation": {
          "education": 3,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 2,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 17,
          "population": 75544,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              3
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 17.36,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 17,
            "notes": [],
            "obligation": 0.0,
            "population": 75544,
            "populationChangePct": -0.6,
            "queued": [],
            "revenue": 112.56,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 52.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 1
          },
          "revenue": 112.56,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.696190",
        "yearNumber": 1
      },
      {
        "allocation": {
          "education": 2,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 3,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 17,
          "population": 75091,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 16.69,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 17,
            "notes": [],
            "obligation": 0.0,
            "population": 75091,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 4,
                "detail": "-2 points of education and -0.5% tax base in Year 4"
              }
            ],
            "revenue": 111.89,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  }
                ],
                "to": 51.0,
                "total": -1.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 51.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 2
          },
          "revenue": 111.89,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.700000",
        "yearNumber": 2
      },
      {
        "allocation": {
          "education": 2,
          "housing": 3,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 4,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 16,
          "population": 74640,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              3,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 16.01,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 16,
            "notes": [],
            "obligation": 0.0,
            "population": 74640,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 4,
                "detail": "-2 points of education and -0.5% tax base in Year 4"
              },
              {
                "arrives": 5,
                "detail": "-2 points of education and -0.5% tax base in Year 5"
              }
            ],
            "revenue": 111.21,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 51.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  }
                ],
                "to": 50.0,
                "total": -1.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 50.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 1.0,
            "year": 3
          },
          "revenue": 111.21,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.704891",
        "yearNumber": 3
      },
      {
        "allocation": {
          "education": 2,
          "housing": 2,
          "parks": 3,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 5,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 15,
          "population": 74192,
          "report": {
            "allocations": [
              3,
              3,
              3,
              3,
              2,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 14.79,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 15,
            "notes": [
              "Education cuts from two years ago are now reducing student support and education outcomes.",
              "A smaller citywide tax-base effect has also begun."
            ],
            "obligation": 0.0,
            "population": 74192,
            "populationChangePct": -0.6,
            "queued": [
              {
                "arrives": 5,
                "detail": "-3 points of housing service in Year 5"
              },
              {
                "arrives": 5,
                "detail": "-2 points of education and -0.5% tax base in Year 5"
              },
              {
                "arrives": 6,
                "detail": "-2 points of education and -0.5% tax base in Year 6"
              }
            ],
            "revenue": 109.99,
            "revenueIndex": 1.0,
            "satisfaction": 52.0,
            "scoreChanges": {
              "education": {
                "from": 50.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  },
                  {
                    "amount": -2,
                    "why": "education funded in Year 2 reached students"
                  }
                ],
                "to": 47.0,
                "total": -3.0
              },
              "housing": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "parks": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 47.0,
              "housing": 52.0,
              "parks": 52.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 0.995,
            "year": 4
          },
          "revenue": 109.99,
          "satisfaction": 52.0,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.712283",
        "yearNumber": 4
      },
      {
        "allocation": {
          "education": 2,
          "housing": 2,
          "parks": 2,
          "safety": 3,
          "transit": 3,
          "works": 3
        },
        "condition": "baseline",
        "eventChoice": null,
        "eventId": null,
        "id": 6,
        "result": {
          "backlog": 15.0,
          "debt": 140.0,
          "nextWalletCoins": 13,
          "population": 73614,
          "report": {
            "allocations": [
              3,
              3,
              3,
              2,
              2,
              2
            ],
            "backlog": 15.0,
            "backlogChange": {
              "from": 15.0,
              "parts": [],
              "to": 15.0,
              "total": 0.0
            },
            "blowout": false,
            "borrowed": 0.0,
            "cashCost": 0.0,
            "condition": "baseline",
            "conditionLabel": "Baseline",
            "debt": 140.0,
            "discretionary": 13.39,
            "distressYears": 0,
            "emergencyCost": 0.0,
            "event": {
              "choice": null,
              "detail": null,
              "headline": "No major event this year.",
              "id": null,
              "isNoEvent": true
            },
            "fixedCosts": 84.0,
            "interest": 11.2,
            "interestRate": 0.08,
            "nextCoins": 13,
            "notes": [
              "Housing projects funded earlier finished construction this year.",
              "Education cuts from two years ago are now reducing student support and education outcomes.",
              "A smaller citywide tax-base effect has also begun."
            ],
            "obligation": 0.0,
            "population": 73614,
            "populationChangePct": -0.78,
            "queued": [
              {
                "arrives": 6,
                "detail": "-3 points of housing service in Year 6"
              },
              {
                "arrives": 6,
                "detail": "-2 points of education and -0.5% tax base in Year 6"
              },
              {
                "arrives": 7,
                "detail": "-2 points of education and -0.5% tax base in Year 7"
              }
            ],
            "revenue": 108.59,
            "revenueIndex": 1.0,
            "satisfaction": 51.1,
            "scoreChanges": {
              "education": {
                "from": 47.0,
                "parts": [
                  {
                    "amount": -1,
                    "why": "2 coins — programs change straight away"
                  },
                  {
                    "amount": -2,
                    "why": "education funded in Year 3 reached students"
                  }
                ],
                "to": 44.0,
                "total": -3.0
              },
              "housing": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -3,
                    "why": "housing funded in Year 4 finished construction"
                  }
                ],
                "to": 49.0,
                "total": -3.0
              },
              "parks": {
                "from": 52.0,
                "parts": [
                  {
                    "amount": -3,
                    "why": "2 coins instead of the 3-coin plan"
                  }
                ],
                "to": 49.0,
                "total": -3.0
              },
              "safety": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "transit": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              },
              "works": {
                "from": 52.0,
                "parts": [],
                "to": 52.0,
                "total": 0.0
              }
            },
            "scores": {
              "education": 44.0,
              "housing": 49.0,
              "parks": 49.0,
              "safety": 52.0,
              "transit": 52.0,
              "works": 52.0
            },
            "takeover": false,
            "taxBaseMult": 0.99,
            "year": 5
          },
          "revenue": 108.59,
          "satisfaction": 51.1,
          "takeover": false
        },
        "submittedAt": "2026-07-29T20:46:46.718099",
        "yearNumber": 5
      }
    ]
  },
  "validation": {
    "comparison": {
      "coverage": 100.0,
      "directionAccuracy": 100.0,
      "meanAbsolutePercentageError": 0.0,
      "metricDefinitions": {
        "coverage": "Percent of the five-year window completed by the model.",
        "directionAccuracy": "Percent of annual metric movements whose direction matches the published result.",
        "meanAbsolutePercentageError": "Average absolute percentage difference between modeled and published values."
      },
      "rows": [
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 75544.0,
              "directionMatch": true,
              "modeled": 75544.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 112.56,
              "directionMatch": true,
              "modeled": 112.56,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 1
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 75091.0,
              "directionMatch": true,
              "modeled": 75091.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 111.89,
              "directionMatch": true,
              "modeled": 111.89,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 2
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 74640.0,
              "directionMatch": true,
              "modeled": 74640.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 111.21,
              "directionMatch": true,
              "modeled": 111.21,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 3
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 74192.0,
              "directionMatch": true,
              "modeled": 74192.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 109.99,
              "directionMatch": true,
              "modeled": 109.99,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 4
        },
        {
          "metrics": {
            "backlog": {
              "absoluteError": 0.0,
              "actual": 15.0,
              "directionMatch": true,
              "modeled": 15.0,
              "percentageError": 0.0
            },
            "debt": {
              "absoluteError": 0.0,
              "actual": 140.0,
              "directionMatch": true,
              "modeled": 140.0,
              "percentageError": 0.0
            },
            "population": {
              "absoluteError": 0.0,
              "actual": 73614.0,
              "directionMatch": true,
              "modeled": 73614.0,
              "percentageError": 0.0
            },
            "revenue": {
              "absoluteError": 0.0,
              "actual": 108.59,
              "directionMatch": true,
              "modeled": 108.59,
              "percentageError": 0.0
            }
          },
          "modeled": true,
          "yearNumber": 5
        }
      ],
      "validationMetrics": [
        "population",
        "revenue",
        "debt",
        "backlog"
      ]
    },
    "createdAt": "2026-07-29T20:46:46.724763",
    "directionAccuracy": 100.0,
    "id": 1,
    "meanAbsolutePercentageError": 0.0,
    "runId": 2,
    "windowId": 1
  },
  "window": {
    "city": "Test City",
    "createdAt": "2026-07-29T20:46:46.685154",
    "endYear": 2023,
    "id": 1,
    "name": "Documentation fixture window (not real city data)",
    "sourceNotes": "Synthetic window generated for the API documentation.",
    "sourceUrl": "https://example.test/documented-source",
    "startYear": 2019
  }
}
```


### Delete a window that has results

`DELETE /api/backtests/windows/1` → **409**

Administrator token required.

Refused while validation runs still reference it, so a published accuracy figure can never point at data that no longer exists.


**Database effect:** none; this request was rejected before a successful write.


**Request**

_Request body: none._


**Response**

```json
{
  "error": "This window has saved validation runs and cannot be deleted. Delete those runs first."
}
```


### Delete the backtest run

`DELETE /api/runs/2` → **204**

Bearer token required.

Removes the run and its backtest_results row by cascade.


**Database effect:** `simulation_runs` deleted; `simulation_years`, `year_allocations`, `year_results`, and an attached `backtest_results` row removed by cascade


**Request**

_Request body: none._


**Response**

_Response body: none._


### Delete a window

`DELETE /api/backtests/windows/1` → **204**

Administrator token required.

Succeeds now that nothing references it.


**Database effect:** `backtest_windows` — one unreferenced row deleted; a referenced window is rejected with 409 instead


**Request**

_Request body: none._


**Response**

_Response body: none._


---

## Notes on two deliberate design choices


### Guest endpoints do not write to the database

`POST /api/simulate` and `POST /api/explain` are stateless. The client resends the full year history and receives the full report back. This is not an omission: it lets anyone try the simulator without an account, and it keeps the engine a pure function, which is what makes the Historical Backtest meaningful. Anything a player wants to keep goes through `POST /api/runs/<id>/years`, which does write.


### Event card effects are not editable through the API

An administrator can enable, disable, and reword a card. An administrator cannot change what a card does. Card effects are code with unit tests behind them; exposing them as editable data would mean shipping untested game mechanics through a web form.

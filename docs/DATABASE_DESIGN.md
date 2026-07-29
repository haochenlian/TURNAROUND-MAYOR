# Turnaround Mayor Database Design

> Status: technical design aligned with the SQLAlchemy models in `server/models.py`.

## 1. Purpose

The database supports four backend responsibilities:

1. create and authenticate user accounts;
2. save each user's Future Scenario or Historical Backtest;
3. save every yearly input and the result produced by the simulation engine; and
4. save documented historical windows and the measured backtest result.

The application uses SQLite during local development. The same SQLAlchemy models
can use PostgreSQL in production through the `DATABASE_URL` environment variable.

## 2. Entity-relationship diagram

```mermaid
erDiagram
    USERS ||--o{ SIMULATION_RUNS : owns
    SIMULATION_RUNS ||--o{ SIMULATION_YEARS : contains
    SIMULATION_YEARS ||--|{ YEAR_ALLOCATIONS : divides_budget
    SIMULATION_YEARS ||--|| YEAR_RESULTS : produces
    BACKTEST_WINDOWS ||--o{ BACKTEST_RESULTS : validates_against
    SIMULATION_RUNS ||--o| BACKTEST_RESULTS : produces
    RULE_SETS ||--|{ RULE_COEFFICIENTS : contains
    RULE_SETS ||--o{ SIMULATION_RUNS : played_under
    USERS ||--o{ RULE_SETS : publishes
    USERS ||--o{ EVENT_CARD_SETTINGS : configures

    USERS {
        integer id PK
        string email UK
        string display_name
        string password_hash
        string role
        datetime created_at
    }

    SIMULATION_RUNS {
        integer id PK
        integer user_id FK
        string name
        string mode
        string status
        integer start_year
        integer seed
        integer current_year
        integer rule_set_id FK
        datetime created_at
        datetime updated_at
    }

    RULE_SETS {
        integer id PK
        integer version UK
        string name
        text notes
        boolean is_active
        integer created_by_id FK
        datetime created_at
    }

    RULE_COEFFICIENTS {
        integer id PK
        integer rule_set_id FK
        string key
        float value
        string unit
        text source_citation
        string source_url
    }

    EVENT_CARD_SETTINGS {
        integer id PK
        string event_id UK
        boolean enabled
        string headline_override
        text summary_override
        integer updated_by_id FK
        datetime updated_at
    }

    SIMULATION_YEARS {
        integer id PK
        integer run_id FK
        integer year_number
        string condition
        string event_id
        string event_choice
        datetime submitted_at
    }

    YEAR_ALLOCATIONS {
        integer id PK
        integer simulation_year_id FK
        string department
        integer coins
    }

    YEAR_RESULTS {
        integer id PK
        integer simulation_year_id FK
        integer population
        float satisfaction
        float revenue
        float debt
        float backlog
        integer next_wallet_coins
        boolean takeover
        json report_json
    }

    BACKTEST_WINDOWS {
        integer id PK
        string name
        string city
        integer start_year
        integer end_year
        string source_url
        text source_notes
        json initial_state_json
        json historical_inputs_json
        json actual_outcomes_json
        datetime created_at
    }

    BACKTEST_RESULTS {
        integer id PK
        integer run_id FK
        integer window_id FK
        float direction_accuracy
        float mean_absolute_percentage_error
        json comparison_json
        datetime created_at
    }
```

## 3. Tables

### 3.1 `users`

Stores account and authorization data.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `email` | String(255) | Yes | Unique and indexed; normalized to lowercase by the API |
| `display_name` | String(80) | Yes | Name shown in the application |
| `password_hash` | String(255) | Yes | Werkzeug password hash; the raw password is never stored |
| `role` | String(20) | Yes | Defaults to `player`; supports `player` and `admin` |
| `created_at` | DateTime | Yes | UTC account creation time |

Deleting a user deletes that user's saved runs and their dependent yearly data.

### 3.2 `simulation_runs`

Stores one saved Future Scenario or Historical Backtest.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `user_id` | Integer | Yes | Foreign key to `users.id`; indexed |
| `name` | String(120) | Yes | User-facing run name |
| `mode` | String(20) | Yes | Check constraint: `future` or `backtest` |
| `status` | String(20) | Yes | Check constraint: `draft`, `completed`, or `takeover` |
| `start_year` | Integer | No | Historical starting year when applicable |
| `seed` | Integer | No | Replays the disclosed event draw |
| `current_year` | Integer | Yes | Last persisted year; starts at 0 |
| `created_at` | DateTime | Yes | UTC creation time |
| `updated_at` | DateTime | Yes | UTC time of the last update |

A run belongs to exactly one user. Ownership is checked on every protected run
endpoint so one user cannot read or change another user's run.

### 3.3 `simulation_years`

Stores the condition and event input for one fiscal year.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `run_id` | Integer | Yes | Foreign key to `simulation_runs.id`; indexed |
| `year_number` | Integer | Yes | Check constraint: 1 through 5 |
| `condition` | String(40) | Yes | Example: `baseline`, `slowdown`, `growth`, `inflation`, or `climate` |
| `event_id` | String(80) | No | Drawn event identifier |
| `event_choice` | String(80) | No | User choice for an event that requires a decision |
| `submitted_at` | DateTime | Yes | UTC submission time |

The pair (`run_id`, `year_number`) is unique. A year cannot be submitted twice
for the same run.

### 3.4 `year_allocations`

Normalizes the six department allocations so they can be queried individually.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `simulation_year_id` | Integer | Yes | Foreign key to `simulation_years.id`; indexed |
| `department` | String(40) | Yes | One of the six engine department identifiers |
| `coins` | Integer | Yes | Check constraint: zero or greater |

The pair (`simulation_year_id`, `department`) is unique. The API additionally
checks that all six required departments are present, that each value is a
whole number within the engine limit, and that their sum equals the wallet for
that year.

### 3.5 `year_results`

Stores the queryable headline result plus the complete engine report.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `simulation_year_id` | Integer | Yes | Unique foreign key to `simulation_years.id`; indexed |
| `population` | Integer | Yes | Population after settlement |
| `satisfaction` | Float | Yes | City satisfaction score |
| `revenue` | Float | Yes | Revenue in millions of dollars |
| `debt` | Float | Yes | Debt in millions of dollars |
| `backlog` | Float | Yes | Maintenance backlog in millions of dollars |
| `next_wallet_coins` | Integer | Yes | Available coins for the following year |
| `takeover` | Boolean | Yes | Whether state takeover has been triggered |
| `report_json` | JSON | Yes | Complete deterministic report from the engine |

The one-to-one relationship guarantees that one submitted year has one stored
result. Important values are separate columns for ordinary database queries;
the full report remains available without duplicating dozens of columns.

### 3.6 `backtest_windows`

Stores a documented historical five-year input/output dataset.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `name` | String(160) | Yes | Human-readable window name |
| `city` | String(100) | Yes | Reference city, currently Scranton |
| `start_year` | Integer | Yes | First historical year |
| `end_year` | Integer | Yes | Last historical year; must be greater than `start_year` |
| `source_url` | String(1000) | Yes | Public source for the window |
| `source_notes` | Text | No | Scope and known data limitations |
| `initial_state_json` | JSON | Yes | Model state at the beginning of the window |
| `historical_inputs_json` | JSON | Yes | Recorded yearly budgets, conditions, and outside factors |
| `actual_outcomes_json` | JSON | Yes | Published outcomes used for comparison |
| `created_at` | DateTime | Yes | UTC creation time |

The tuple (`city`, `start_year`, `end_year`) is unique. A historical window is
not silently invented by the simulation; its source must be recorded.

### 3.7 `backtest_results`

Stores the validation result for a saved backtest run.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `run_id` | Integer | Yes | Unique foreign key to `simulation_runs.id`; indexed |
| `window_id` | Integer | Yes | Foreign key to `backtest_windows.id`; indexed |
| `direction_accuracy` | Float | Yes | Share of evaluated metrics moving in the correct direction |
| `mean_absolute_percentage_error` | Float | Yes | Average percentage error across supported metrics |
| `comparison_json` | JSON | Yes | Metric-by-metric modeled-versus-actual values and errors |
| `created_at` | DateTime | Yes | UTC calculation time |

One backtest run has at most one result. Many runs may use the same documented
historical window.

### 3.8 `rule_sets`

One published version of the game bible — the coefficients that decide what a
coin buys.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `version` | Integer | Yes | Unique, starts at 1; `CHECK (version >= 1)` |
| `name` | String(160) | Yes | Human label, e.g. "v2 — revised tax take" |
| `notes` | Text | No | Why this version was published |
| `is_active` | Boolean | Yes | Exactly one row is true at any moment; indexed |
| `created_by_id` | Integer | No | Foreign key to `users.id`, `ON DELETE SET NULL` |
| `created_at` | DateTime | Yes | UTC publication time |

Version 1 is seeded automatically from `engine/rules.py` at first boot, so the
code stays the single source of truth for the starting values.

**Versions are never edited in place.** Changing a coefficient publishes a new
row and leaves the old one intact. This is what makes any past result
reproducible: `simulation_runs.rule_set_id` records which version a run was
played under, and the engine is re-run under exactly those coefficients. If
versions were overwritten, every result already shown to a player would
silently become unreproducible.

### 3.9 `rule_coefficients`

One number in the bible, and the reason it holds that value.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `rule_set_id` | Integer | Yes | Foreign key to `rule_sets.id`, cascade delete; indexed |
| `key` | String(60) | Yes | Coefficient name; unique per rule set |
| `value` | Float | Yes | The number the engine uses |
| `unit` | String(200) | No | Plain-English unit, for the admin form label |
| `source_citation` | Text | **Yes** | Why this value; enforced NOT NULL |
| `source_url` | String(1000) | No | Link to the source where one exists |

`source_citation` is deliberately NOT NULL. The project's defence is that every
coefficient has a stated basis, and a schema that permitted an unexplained
number would quietly undo that. The API enforces the same rule at a minimum of
ten characters.

Only coefficients listed in `engine/rules.EDITABLE` may appear here. Structural
values — the department list, the ending definitions, the measured odds — are
not editable, because typing over them would make the game incoherent rather
than differently balanced.

### 3.10 `event_card_settings`

Administrator control over the disclosed event deck.

| Column | Type | Required | Rule or purpose |
|---|---|---:|---|
| `id` | Integer | Yes | Primary key |
| `event_id` | String(80) | Yes | Unique; must match a card defined in `engine/events.py` |
| `enabled` | Boolean | Yes | A disabled card is removed from the deck and from every draw |
| `headline_override` | String(200) | No | Replacement headline |
| `summary_override` | Text | No | Replacement description |
| `updated_by_id` | Integer | No | Foreign key to `users.id`, `ON DELETE SET NULL` |
| `updated_at` | DateTime | Yes | UTC, refreshed on update |

A row exists only for cards an administrator has touched; an absent row means
default behaviour. What an administrator may change is availability and
wording. What an administrator may **not** change is what a card does — card
effects are code with unit tests behind them, and exposing them as editable
data would mean shipping untested game mechanics through a web form.

## 4. Referential behavior

- `users` → `simulation_runs`: one-to-many
- `simulation_runs` → `simulation_years`: one-to-many
- `simulation_years` → `year_allocations`: one-to-many
- `simulation_years` → `year_results`: one-to-one
- `backtest_windows` → `backtest_results`: one-to-many
- `simulation_runs` → `backtest_results`: one-to-zero-or-one
- `rule_sets` → `rule_coefficients`: one-to-many, cascade delete
- `rule_sets` → `simulation_runs`: one-to-many, `ON DELETE SET NULL`
- `users` → `rule_sets`: one-to-many, `ON DELETE SET NULL`
- `users` → `event_card_settings`: one-to-many, `ON DELETE SET NULL`

Deleting a user removes their runs but leaves the bible versions they published
in place, with `created_by_id` set to null. A rule version outlives the account
that created it because runs depend on it for reproducibility.

Two deletions are refused rather than cascaded: the active rule set (the game
would have no rules) and any rule set a run was played under (the run would
become unreproducible). Both return HTTP 409 with a plain explanation.

SQLAlchemy relationships use `delete-orphan` cascading for dependent run data.
Deleting a run therefore removes its years, allocations, yearly results, and
backtest result as one database operation.

## 5. Transaction boundaries

Each API write is committed as one transaction:

- registration inserts one `users` row;
- run creation inserts one `simulation_runs` row;
- yearly submission inserts the `simulation_years` row, six
  `year_allocations` rows, and one `year_results` row, then updates the parent
  run;
- backtest execution inserts its run and result together;
- publishing a bible version inserts one `rule_sets` row plus one
  `rule_coefficients` row per editable coefficient, in one transaction; a
  change missing its citation aborts before anything is written;
- activating a version clears `is_active` on every row and sets it on one, so
  the "exactly one active" invariant never breaks part-way;
- run deletion cascades to all owned dependent records.

If validation or simulation fails, the transaction is not committed. This
prevents a partially saved year.

## 6. Security and privacy

- passwords are stored only as hashes;
- JWT secrets and production database URLs are environment variables;
- protected records are always filtered by both record ID and authenticated
  user ID;
- the local SQLite file and `.env` secrets must not be committed to GitHub;
- full historical source metadata is retained so the backtest remains auditable;
- administrator rights are granted only by a direct database update — there is
  deliberately no API that promotes an account, so no request can escalate its
  own privileges;
- every administrator route re-reads the caller's role from the database on
  each request rather than trusting a claim inside the token.

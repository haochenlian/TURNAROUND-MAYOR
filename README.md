# Turnaround Mayor

Turnaround Mayor is a civic budget simulation project. It helps users explore a simple question: **How could today’s budget choices affect a city over the next five years?**

The project uses public data from Scranton, Pennsylvania as a reference. Users manage Ashford, a fictional city, so the application can explain difficult city-budget choices without claiming to predict Scranton’s real future.

> **Current milestone:** Milestone 2 backend is complete. The project has 29
> REST API endpoints, 10 integrated database tables, a playable five-year
> engine, saved runs, administrator functions, and a Scranton 2020–2024
> Historical Backtest. The current automated suite contains 93 passing tests.

## The problem

City budgets are difficult for many people to understand. A decision that saves money today may create higher repair costs or weaker public services later. Reports often show numbers, but they do not make the tradeoffs easy to explore.

Turnaround Mayor turns those tradeoffs into an understandable web experience. It separates:

- choices the user controls, such as department budgets;
- conditions already carried by the city, such as debt and maintenance backlog; and
- outside factors, such as inflation, employment, grants, and climate stress.

## Two planned modes

### Future Scenario (playable now)

The user takes office in fictional Ashford, selects an economic condition, and plays five fiscal years **one year at a time**: place 18 coins across six departments, pass the budget (no undo, like a real budget), read that year's city report, then plan the next year with a wallet that grew or shrank based on the results. A run ends with one of four outcomes, from City Revival to State Takeover.

All numbers come from one deterministic Python engine (`server/engine/`) whose
constants mirror the documented game bible. The user chooses an economic
condition each year and draws from a fully disclosed event deck. Given the
same rule version and inputs, the same run can be reproduced.

This mode is a teaching scenario. It is not an official forecast for Scranton or any other real city.

### Historical Backtest (backend complete)

The user starts from a documented Scranton year. The application runs the same model with recorded historical conditions, then compares the model’s results with published results from five years later.

The verified 2020–2024 window compares modeled and published population and
General Fund revenue. It reports direction accuracy, mean absolute percentage
error, and coverage. It does not treat every historical change as the result
of the city budget.

## What the current homepage includes

- A clear introduction to the business problem and the two project modes
- Scranton reference data and links to public sources
- Six fictional budget departments and their different funding behaviors
- The playable Future Scenario: an 18-coin budget where 1 coin represents $1
  million of Ashford's fictional discretionary budget
- The five-part yearly city report: population and tax base, revenue and budget, debt and fixed costs, department results, and repair risk
- A transparent methodology section showing the general rule and research source behind each department
- Plain-language definitions for important budget terms
- Registration, sign-in, sign-out, and saved login sessions

## Technology

- **Frontend:** React 18, Vite, and Phosphor Icons
- **Backend:** Python, Flask, Flask-JWT-Extended, and Flask-SQLAlchemy
- **Local database:** SQLite
- **Production-ready database option:** PostgreSQL through `DATABASE_URL`
- **Authentication:** JWT access tokens and hashed passwords

No external API key is required. The optional explanation layer can use an
OpenAI key stored only on the server, but it has tested written fallback
answers and works without the key.

## Project structure

```text
turnaround-mayor/
├── client/                 # React and Vite frontend
│   └── src/
│       ├── App.jsx             # Pages, content, and interactions
│       ├── FutureScenario.jsx  # The playable 5-year run (render only, no formulas)
│       ├── departments.js      # Shared department metadata
│       ├── api.js              # Calls to the Flask API
│       └── styles.css          # Responsive visual design
├── server/                 # Flask backend
│   ├── app.py              # Application setup and API routes (incl. /api/simulate)
│   ├── auth.py             # Register, login, and current-user routes
│   ├── runs.py             # Saved Future Scenario routes
│   ├── backtests.py        # Historical windows and validation routes
│   ├── admin.py            # Rule, event, and analytics routes
│   ├── models.py           # 10 SQLAlchemy database tables
│   ├── config.py           # Database and JWT configuration
│   ├── data/
│   │   └── scranton_2020_2024.json
│   └── engine/             # Deterministic simulation engine
│       ├── rules.py        # Every constant, mirroring the game bible
│       ├── simulate.py     # Pure yearly settlement function
│       └── test_engine.py  # Unit tests (python -m unittest engine.test_engine)
├── scripts/                # Start, import, test, API-doc, and demo scripts
└── docs/                   # API, database, test, data, and video documentation
```

## Run the project locally

### Requirements

- Node.js 18 or newer
- Python 3.11 or newer
- npm

### 1. Clone the repository

```bash
git clone https://github.com/haochenlian/TURNAROUND-MAYOR.git
cd TURNAROUND-MAYOR
```

### 2. Set up the backend

```bash
cd server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..
```

On Windows PowerShell, activate the environment with:

```powershell
server\venv\Scripts\Activate.ps1
```

### 3. Install the frontend packages

```bash
cd client
npm install
cd ..
```

### 4. Start both services

```bash
./scripts/start-dev.sh
```

Then open [http://localhost:5173](http://localhost:5173). The Flask API runs on port `5001`, and Vite forwards `/api` requests to it.

## Accounts and database

Registration and sign-in use the Flask API, not a frontend-only demo. Passwords are hashed before storage. In local development, SQLAlchemy creates `server/dev.db` automatically.

The local database is excluded from Git and should never be uploaded. Each developer receives a separate empty database when running the project for the first time.

Available authentication routes:

```text
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
```

## Milestone 2 backend deliverables

- [API specification with sample JSON](docs/API_SPECIFICATION.md)
- [Database design and ER diagram](docs/DATABASE_DESIGN.md)
- [Implemented API test cases](docs/API_TEST_CASES.md)
- [Latest generated test results](docs/API_TEST_RESULTS.md)
- [Scranton backtest data and sources](docs/SCRANTON_BACKTEST_DATA.md)
- [Postman collection](docs/Turnaround-Mayor.postman_collection.json)
- [6–10 minute recording script](docs/录屏稿-Milestone2.md)

Run all 93 tests and regenerate the result document:

```bash
server/venv/bin/python scripts/run_tests_and_report.py
```

Show REST calls followed by direct database evidence:

```bash
server/venv/bin/python scripts/demo_db_evidence.py
```

## Environment variables

The project works locally without an `.env` file. Production should set stronger values:

| Variable | Purpose | Local default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL or another SQLAlchemy database connection | Local SQLite database |
| `JWT_SECRET_KEY` | Signs login tokens | Development-only value |

Do not commit real passwords, database URLs, secret keys, or `.env` files.

## Data and model limits

Scranton is the project’s single reference city, and Ashford is fictional. Scranton’s public records provide context for both project modes, but Ashford’s six departments and 18-coin wallet are simplified teaching choices rather than Scranton’s real legal structure or discretionary budget.

Research supports the **direction, timing, or general shape** of each rule. It
does not prove that one fictional coin causes an exact result. The Historical
Backtest measures how closely the model matches published population and
General Fund revenue and reports where it does not match.

Main public references:

- [U.S. Census Bureau — Scranton QuickFacts](https://www.census.gov/quickfacts/fact/table/scrantoncitypennsylvania/PST045225)
- [City of Scranton — Operating Budgets](https://scrantonpa.gov/your-government/ba/city-operating-budgets/)
- [Pennsylvania DCED — Scranton Act 47 termination record](https://dced.pa.gov/download/Scranton-City-Act-47-Departmental-Order-of-Termination/?wpdmdl=113421)

Additional research references are shown inside the homepage methodology section and recorded in `docs/`.

## Development roadmap

1. ~~Finish the deterministic five-year simulation engine.~~ ✅
2. ~~Connect all six department choices to annual city outcomes.~~ ✅
3. ~~Build the complete Future Scenario report.~~ ✅
4. ~~Add per-year economic conditions and a disclosed event deck.~~ ✅
5. ~~Clean and normalize a five-year Scranton historical dataset.~~ ✅
6. ~~Build the Historical Backtest backend and accuracy comparison.~~ ✅
7. ~~Add saved scenarios and administrator APIs.~~ ✅
8. Complete the Historical Backtest frontend and prepare deployment.

## Project information

This is an academic capstone project created by **Haochen (Howard) Lian** for Northwestern University’s MSIT program.

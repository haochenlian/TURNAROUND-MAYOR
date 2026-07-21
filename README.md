[README.md](https://github.com/user-attachments/files/30211267/README.md)
# Turnaround Mayor

Turnaround Mayor is a civic budget simulation project. It helps users explore a simple question: **How could today’s budget choices affect a city over the next five years?**

The project uses public data from Scranton, Pennsylvania as a reference. Users manage Ashford, a fictional city, so the application can explain difficult city-budget choices without claiming to predict Scranton’s real future.

> **Current milestone:** Future Scenario is fully playable — a deterministic five-year simulation engine (12 passing unit tests) drives a year-by-year, animated budget run. The homepage, methodology section, and account system are complete. The Historical Backtest is the next major development stage.

## The problem

City budgets are difficult for many people to understand. A decision that saves money today may create higher repair costs or weaker public services later. Reports often show numbers, but they do not make the tradeoffs easy to explore.

Turnaround Mayor turns those tradeoffs into an understandable web experience. It separates:

- choices the user controls, such as department budgets;
- conditions already carried by the city, such as debt and maintenance backlog; and
- outside factors, such as inflation, employment, grants, and climate stress.

## Two planned modes

### Future Scenario (playable now)

The user takes office in fictional Ashford, selects an economic condition, and plays five fiscal years **one year at a time**: place 18 coins across six departments, pass the budget (no undo, like a real budget), read that year's city report, then plan the next year with a wallet that grew or shrank based on the results. A run ends with one of four outcomes, from City Revival to State Takeover.

All numbers come from one deterministic Python engine (`server/engine/`) whose constants mirror the documented game bible. Same choices always produce the same result — there is no hidden randomness.

Planned next (from faculty review): choosing the economic condition each year instead of once per run, and a fully disclosed event deck drawn by the user, with every event based on a documented episode from Scranton's real record.

This mode is a teaching scenario. It is not an official forecast for Scranton or any other real city.

### Historical Backtest

The user starts from a documented Scranton year. The application runs the same model with recorded historical conditions, then compares the model’s results with published results from five years later.

The comparison will show the model’s error and limits. It will not treat every historical change as the result of the city budget.

## What the current homepage includes

- A clear introduction to the business problem and the two project modes
- Scranton reference data and links to public sources
- Six fictional budget departments and their different funding behaviors
- The playable Future Scenario: an 18-coin budget (1 coin = $1 million of Ashford’s fictional budget), year-by-year animated reports, and four endings
- The five-part yearly city report: population and tax base, revenue and budget, debt and fixed costs, department results, and repair risk
- A transparent methodology section showing the general rule and research source behind each department
- Plain-language definitions for important budget terms
- Registration, sign-in, sign-out, and saved login sessions

## Technology

- **Frontend:** React 18, Vite, and Phosphor Icons
- **Backend:** Python, Flask, Flask-JWT-Extended, and Flask-SQLAlchemy
- **Local database:** SQLite
- **Planned production database:** PostgreSQL through `DATABASE_URL`
- **Authentication:** JWT access tokens and hashed passwords

No external API key is required for the current version. The present website and account system run locally without OpenAI or another paid service.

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
│   ├── models.py           # Database models
│   ├── config.py           # Database and JWT configuration
│   └── engine/             # Deterministic simulation engine
│       ├── rules.py        # Every constant, mirroring the game bible
│       ├── simulate.py     # Pure yearly settlement function
│       └── test_engine.py  # Unit tests (python -m unittest engine.test_engine)
├── scripts/
│   └── start-dev.sh        # Starts the backend and frontend
└── docs/                   # Project rules, research notes, and schedule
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

## Environment variables

The project works locally without an `.env` file. Production should set stronger values:

| Variable | Purpose | Local default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL or another SQLAlchemy database connection | Local SQLite database |
| `JWT_SECRET_KEY` | Signs login tokens | Development-only value |

Do not commit real passwords, database URLs, secret keys, or `.env` files.

## Data and model limits

Scranton is the project’s single reference city, and Ashford is fictional. Scranton’s public records provide context for both project modes, but Ashford’s six departments and 18-coin wallet are simplified teaching choices rather than Scranton’s real legal structure or discretionary budget.

Research supports the **direction, timing, or general shape** of each rule. It does not prove that one fictional coin causes an exact result. The planned Historical Backtest will be used to measure how closely the complete model matches published outcomes and to show where it does not match.

Main public references:

- [U.S. Census Bureau — Scranton QuickFacts](https://www.census.gov/quickfacts/fact/table/scrantoncitypennsylvania/PST045225)
- [City of Scranton — Operating Budgets](https://scrantonpa.gov/your-government/ba/city-operating-budgets/)
- [Pennsylvania DCED — Scranton Act 47 termination record](https://dced.pa.gov/download/Scranton-City-Act-47-Departmental-Order-of-Termination/?wpdmdl=113421)

Additional research references are shown inside the homepage methodology section and recorded in `docs/`.

## Development roadmap

1. ~~Finish the deterministic five-year simulation engine.~~ ✅
2. ~~Connect all six department choices to annual city outcomes.~~ ✅
3. ~~Build the complete Future Scenario report.~~ ✅
4. Per-year economic conditions and a disclosed, user-drawn event deck based on Scranton's documented record.
5. Clean and normalize a five-year Scranton historical dataset.
6. Build the Historical Backtest and model-versus-actual comparison (direction hit rate plus honest error).
7. Add saved scenarios and basic administrator data management.
8. Test the model, document its limits, and prepare the production deployment.

## Project information

This is an academic capstone project created by **Haochen (Howard) Lian** for Northwestern University’s MSIT program.

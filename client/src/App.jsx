import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  Buildings,
  ChartLineUp,
  CurrencyDollar,
  Database,
  FileText,
  Info,
  SlidersHorizontal,
  TrendDown,
  UsersThree,
  Warning,
  X,
} from "@phosphor-icons/react";
import { api, getToken, setToken } from "./api.js";
import { DEPARTMENTS } from "./departments.js";
import FutureScenario from "./FutureScenario.jsx";

const TERMS = [
  ["Discretionary budget", "Money left after fixed bills and required payments. This is the amount users can allocate."],
  ["Economic scenario", "A future condition selected by the user, such as baseline growth or an economic slowdown."],
  ["Outside factor", "A condition the city does not control, such as inflation, a grant, or a major storm. Future scenarios state it as an assumption; backtests use the historical record."],
  ["Tax base", "The people, property, and business activity that generate city tax revenue. It helps determine next year's budget."],
  ["Historical backtest", "Run the model from a past starting point, then compare its results with what actually happened."],
  ["Proxy measure", "A substitute used when the exact outcome is not published, such as paving activity instead of a road-condition score."],
  ["Maintenance backlog", "Repairs that have been delayed. The list and the future cost can grow over time."],
  ["Civic outcome", "A result residents experience, such as service access, population change, fiscal health, or infrastructure risk."],
  ["Calibration", "The process of choosing model values that produce reasonable behavior while documenting every assumption."],
  ["Scenario, not forecast", "A structured way to explore what could happen under stated assumptions; it is not a promise about a real city."],
];

const ASSUMPTION_DETAILS = {
  safety: {
    outcome: "Emergency response and public-safety service",
    summary: "More funding may improve public-safety service, but each additional coin has a smaller effect than the one before it. In this simplified model, cutting one coin costs about 5 points on a 0–100 service score, while adding one gains about 3.",
    source: "Chalfin & McCrary, The Effect of Police on Crime",
    url: "https://www.nber.org/papers/w18815",
    values: ["Lower budget · 0 coins · 15 points below the starting level", "Starting plan · 3 coins · current service level", "Higher budget · 6 coins · 9 points above the starting level"],
  },
  transit: {
    outcome: "Bus frequency, access, and reliability",
    summary: "Transit needs a minimum level of funding to remain useful. Below that level, service may become too limited for many riders.",
    source: "Transportation Research Board, TCRP Report 95, Chapter 9",
    url: "https://www.trb.org/publications/tcrp/tcrp_rpt_95c9.pdf",
    values: ["Lower budget · 0–1 coins · below the useful minimum", "Starting plan · 3 coins · current service level", "Higher budget · 4+ coins · more frequent and reliable"],
  },
  works: {
    outcome: "Maintenance backlog and future repair costs",
    summary: "Lower funding delays repairs and increases the maintenance backlog. Higher funding can reduce unfinished work and future repair costs.",
    source: "Federal Highway Administration, Pavement Preservation",
    url: "https://www.fhwa.dot.gov/asset/if08008/amo_05.cfm",
    values: ["Lower budget · 2 coins · backlog grows by $5M", "Starting plan · 3 coins · no new backlog added", "Higher budget · 4 coins · backlog falls by $5M"],
  },
  parks: {
    outcome: "Park access, use, and resident satisfaction",
    summary: "More Parks funding may improve access and satisfaction quickly, but part of the improvement may fade if the funding is not continued.",
    source: "Association of Park Renovation With Park Use in New York City",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC11007573/",
    values: ["Lower budget · 2 coins · park service gets worse", "Starting plan · 3 coins · current service level", "Higher budget · 4 coins · quick gain; part may fade"],
  },
  housing: {
    outcome: "Housing projects and residents served",
    summary: "Housing funding takes time to produce results because projects must be approved and built before residents receive the benefit.",
    source: "U.S. Census Bureau, Survey of Construction: Length of Time",
    url: "https://www.census.gov/construction/nrc/data/time.html",
    values: ["Lower budget · 2 coins · fewer projects begin", "Starting plan · 3 coins · current project level", "Higher budget · 4 coins · added results begin in Year 2"],
  },
  education: {
    outcome: "Student support, education outcomes, and a smaller tax-base effect",
    summary: "Education investment has delayed benefits. Funding changes the programs a school can run this year, but student support and education outcomes move later. In this simplified five-year model, funding changes begin to affect results in Year 3. Research supports the long-term direction of the effect, not this exact timing.",
    source: "Jackson, Johnson & Persico, The Effect of School Finance Reforms on Spending, Achievement, and Adult Outcomes (NBER w20118)",
    url: "https://www.nber.org/papers/w20118",
    values: ["Lower budget · 2 coins · fewer programs now, weaker outcomes in Year 3", "Starting plan · 3 coins · current program level", "Higher budget · 4 coins · small change now, the larger effect arrives in Year 3"],
  },
};

function useReveal(refreshKey) {
  useEffect(() => {
    const elements = document.querySelectorAll(".reveal");
    const observer = new IntersectionObserver(
      (entries) => entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add("on")),
      // threshold 0 + 底部 10% 提前量：元素一进视口立即点亮，快速滚动不再出现大片暗区
      { threshold: 0, rootMargin: "0px 0px -10% 0px" },
    );
    elements.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, [refreshKey]);
}

function useReducedMotion() {
  const [reduced, setReduced] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );

  useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreference = (event) => setReduced(event.matches);
    preference.addEventListener("change", updatePreference);
    return () => preference.removeEventListener("change", updatePreference);
  }, []);

  return reduced;
}

function MethodologyPreview() {
  const [selected, setSelected] = useState("safety");
  const detail = ASSUMPTION_DETAILS[selected];
  const department = DEPARTMENTS.find((item) => item.id === selected);
  const SelectedIcon = department.Icon;
  const comparisonLabels = ["Less funding", "Starting point", "More funding"];
  return (
    <div className="method-preview">
      <div className="method-tabs" role="tablist" aria-label="Department assumptions">
        {DEPARTMENTS.map((department) => {
          const Icon = department.Icon;
          return (
            <button
              role="tab"
              aria-selected={selected === department.id}
              className={selected === department.id ? "selected" : ""}
              key={department.id}
              onClick={() => setSelected(department.id)}
              title={department.name}
            >
              <Icon size={21} weight="light" />
              <span>{department.name}</span>
            </button>
          );
        })}
      </div>
      <div className="assumption-detail">
        <div className="assumption-heading">
          <div className="assumption-icon" style={{ color: department.accent, background: department.tint }}>
            <SelectedIcon size={30} weight="light" aria-hidden="true" />
          </div>
          <div>
            <span className="panel-kicker">SELECTED DEPARTMENT</span>
            <h3>{department.name}</h3>
            <p>{department.mechanism}</p>
          </div>
        </div>

        <div className="assumption-facts">
          <div>
            <span>What may change first</span>
            <strong>{detail.outcome}</strong>
          </div>
          <div>
            <span>When the effect appears</span>
            <strong>{department.timing}</strong>
          </div>
        </div>

        <p className="assumption-summary">{detail.summary}</p>
        <span className="assumption-example-label">SIMPLE EXAMPLE · 3 COINS IS THE STARTING POINT</span>
        <ul className="assumption-comparison">
          {detail.values.map((value, index) => (
            <li key={value}>
              <span>{comparisonLabels[index]}</span>
              <p>{value}</p>
            </li>
          ))}
        </ul>
        <div className="source-note">
          <Info size={18} />
          <div>
            <strong>What the source does — and does not — tell us</strong>
            <p>
              The research supports this general pattern, not the exact coin numbers or this exact timing. The coin values and the year an effect appears are simplified settings for fictional Ashford, and will be tested in the Scranton backtest. Source: {" "}
              <a href={detail.url} target="_blank" rel="noreferrer">{detail.source}</a>.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function ModeChoiceSection({ onFuture, onBacktest }) {
  return (
    <section className="section mode-choice-section" id="choose-mode">
      <div className="section-heading reveal">
        <p className="eyebrow">CHOOSE A MODE</p>
        <h2>Choose what to test.</h2>
        <p>Both modes use Scranton public data and the same model rules. Choose whether you want to explore the future or check the model against the past.</p>
      </div>

      <div className="mode-choice-grid reveal">
        <article className="mode-choice-card future">
          <div className="mode-card-top">
            <ChartLineUp size={34} weight="duotone" aria-hidden="true" />
          </div>
          <p className="panel-kicker">WHAT COULD HAPPEN NEXT?</p>
          <h3>Future Scenario</h3>
          <p>Use recent Scranton public data as a starting point for fictional Ashford. Divide the budget and see possible results over the next 5 years.</p>
          <ul>
            <li>Choose six department budgets</li>
            <li>Test an outside economic condition</li>
            <li>Read a fictional 5-year city report</li>
          </ul>
          <button className="primary-button" onClick={onFuture}>Open Future Scenario <ArrowRight size={17} /></button>
        </article>

        <article className="mode-choice-card backtest">
          <div className="mode-card-top">
            <FileText size={34} weight="duotone" aria-hidden="true" />
          </div>
          <p className="panel-kicker">HOW WELL DOES THE MODEL MATCH THE PAST?</p>
          <h3>Historical Backtest</h3>
          <p>Start with Scranton data from 5 years ago. Run the same model, then compare its results with what really happened.</p>
          <ul>
            <li>Load a published historical starting point</li>
            <li>Include recorded outside factors</li>
            <li>Compare modeled and actual results</li>
          </ul>
          <button className="secondary-button" onClick={onBacktest}>Open Historical Backtest <ArrowRight size={17} /></button>
        </article>
      </div>
    </section>
  );
}

function HistoricalBacktestPage({ onHome }) {
  return (
    <main className="mode-route-page">
      <section className="mode-route-hero">
        <div className="page-width mode-route-inner">
          <p className="eyebrow">HISTORICAL BACKTEST · PLANNED MODE</p>
          <h1>Compare the model with what actually happened.</h1>
          <p>Choose a past Scranton starting year, load the recorded outside conditions, and compare the model's 5-year results with published outcomes.</p>
          <div className="mode-route-actions">
            <button className="secondary-button" onClick={onHome}>Back to Home</button>
          </div>
          <div className="backtest-preview-grid">
            <article><span>01</span><h3>Choose a past starting point</h3><p>Use a documented Scranton year and its published budget.</p></article>
            <article><span>02</span><h3>Run the same model</h3><p>Keep budget rules and outside factors separate.</p></article>
            <article><span>03</span><h3>Compare the difference</h3><p>Show modeled results, actual results, and the error.</p></article>
          </div>
        </div>
      </section>
    </main>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [showAuth, setShowAuth] = useState(false);
  const [pathname, setPathname] = useState(() => window.location.pathname.replace(/\/+$/, "") || "/");
  const reducedMotion = useReducedMotion();

  useReveal(pathname);

  useEffect(() => {
    if (getToken()) {
      api.me().then((result) => setUser(result.user)).catch(() => setToken(null));
    }
  }, []);

  useEffect(() => {
    const handlePopState = () => setPathname(window.location.pathname.replace(/\/+$/, "") || "/");
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  useEffect(() => {
    document.body.classList.toggle("home-warm", pathname === "/");
    return () => document.body.classList.remove("home-warm");
  }, [pathname]);

  function navigate(nextPath) {
    if (window.location.pathname !== nextPath) window.history.pushState({}, "", nextPath);
    setPathname(nextPath);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function openHomeSection(id) {
    if (pathname !== "/") {
      window.history.pushState({}, "", "/");
      setPathname("/");
      window.setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 0);
      return;
    }
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
  }

  return (
    <div className="app-shell">
      <header className="site-nav">
        <div className="nav-inner">
          <button className="brand" onClick={() => navigate("/")} aria-label="Go to home page">
            <span className="brand-mark" aria-hidden="true" />
            <span>TURNAROUND MAYOR</span>
          </button>
          <nav className="nav-links" aria-label="Main navigation">
            <button onClick={() => navigate("/future-scenario")}>Future Scenario</button>
            <button onClick={() => navigate("/historical-backtest")}>Historical Backtest</button>
            <button onClick={() => openHomeSection("scranton-benchmark")}>Scranton Data</button>
            <button onClick={() => openHomeSection("methodology")}>Methodology</button>
          </nav>
          <div className="nav-actions">
            {user ? (
              <button className="sign-in" onClick={() => { setToken(null); setUser(null); }}>Sign out</button>
            ) : (
              <button className="sign-in" onClick={() => setShowAuth(true)}>Sign in</button>
            )}
          </div>
        </div>
      </header>

      {pathname === "/" ? (
        <>
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-stage">
          <div className="hero-media" aria-hidden="true">
            {/* No poster image: it flashed the old still frame on every reload. */}
            <video
              src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260403_050628_c4e32401-fab4-4a27-b7a8-6e9291cd5959.mp4"
              autoPlay={!reducedMotion}
              muted
              loop
              playsInline
              preload="auto"
            />
          </div>

          <div className="hero-main page-width">
            <div className="hero-copy">
              <p className="eyebrow">CIVIC BUDGET SCENARIO + VALIDATION SIMULATOR</p>
              <h1 id="hero-title">Explore the future. Check the past.</h1>
              <p className="hero-lede">
                Turnaround Mayor uses Scranton public data in two ways. Test what a future budget could do for fictional Ashford, or run the same model on Scranton's past and compare it with what really happened.
              </p>
              <div className="hero-actions">
                <button className="primary-button light" onClick={() => navigate("/future-scenario")}>Open Future Scenario</button>
                <button className="secondary-button" onClick={() => navigate("/historical-backtest")}>Open Historical Backtest</button>
              </div>
              <p className="trust-line">
                <span /> One Scranton data foundation · two clearly separated modes
              </p>
            </div>

            <aside className="current-scenario hero-mode-summary" aria-label="Two simulation modes">
              <p className="panel-kicker">TWO SIMULATION MODES</p>
              <h2>Choose what you want to learn.</h2>
              <div className="hero-mode-list">
                <div>
                  <ChartLineUp size={25} weight="duotone" aria-hidden="true" />
                  <span><strong>Future Scenario</strong><small>What could happen over the next 5 years?</small></span>
                </div>
                <div>
                  <FileText size={25} weight="duotone" aria-hidden="true" />
                  <span><strong>Historical Backtest</strong><small>How well does the model match the past?</small></span>
                </div>
              </div>
              <p className="preview-disclaimer">
                Both modes use Scranton public data and the same documented model rules.
              </p>
            </aside>
          </div>
        </div>

      </section>

      <ModeChoiceSection
        onFuture={() => navigate("/future-scenario")}
        onBacktest={() => navigate("/historical-backtest")}
      />

      <section className="section benchmark-section" id="scranton-benchmark">
        <div className="split-heading reveal">
          <div>
            <p className="eyebrow">REAL-WORLD REFERENCE</p>
            <h2>One reference city.<br />Two simulation modes.</h2>
          </div>
          <div className="split-copy">
            <p>
              Scranton supports both sides of the project: historical records for the backtest and recent public data for the future-scenario baseline.
            </p>
            <p>
              Ashford remains fictional. Its shared wallet and six game departments simplify real government boundaries, so the simulator does not claim to reproduce Scranton's exact budget or authority structure.
            </p>
          </div>
        </div>

        <div className="benchmark-grid reveal">
          <article className="benchmark-stat">
            <span className="panel-kicker">POPULATION CONTEXT</span>
            <strong>76,328</strong>
            <p>Scranton population in the 2020 Census, close to Ashford's intended scale.</p>
            <a href="https://www.census.gov/quickfacts/fact/table/scrantoncitypennsylvania/PST045225" target="_blank" rel="noreferrer">U.S. Census QuickFacts <ArrowRight size={14} /></a>
          </article>
          <article className="benchmark-stat">
            <span className="panel-kicker">RECOVERY ARC</span>
            <strong>1992–2022</strong>
            <p>Scranton entered Pennsylvania's Act 47 program on January 10, 1992 and exited on January 25, 2022.</p>
            <a href="https://dced.pa.gov/local-government/act-47-financial-distress/" target="_blank" rel="noreferrer">Pennsylvania DCED <ArrowRight size={14} /></a>
          </article>
          <article className="benchmark-stat">
            <span className="panel-kicker">FINANCIAL RECORDS</span>
            <strong>2004–2026</strong>
            <p>The city publishes an operating budget for every year from 2004 through 2026.</p>
            <a href="https://scrantonpa.gov/your-government/ba/city-operating-budgets/" target="_blank" rel="noreferrer">City of Scranton budgets <ArrowRight size={14} /></a>
          </article>
          <article className="benchmark-stat boundary">
            <span className="panel-kicker">MODEL BOUNDARY</span>
            <strong>Track outside factors</strong>
            <p>Federal aid, asset-sale proceeds, lawsuits, and Act 47 rules can change city finances. The backtest records them separately from user budget choices.</p>
            <a href="https://dced.pa.gov/download/Scranton-City-Act-47-Departmental-Order-of-Termination/?wpdmdl=113421" target="_blank" rel="noreferrer">Read the exit record <ArrowRight size={14} /></a>
          </article>
        </div>
      </section>

      <section className="section department-section" id="departments">
        <div className="section-heading reveal">
          <p className="eyebrow">SIX DEPARTMENTS · ONE FICTIONAL WALLET</p>
          <h2>Each department works differently.</h2>
          <p>Each department changes its own results first. They share one wallet and connect through satisfaction, population, the tax base, and next year's budget. These are simplified game departments, not Scranton's legal department structure.</p>
        </div>
        <div className="department-grid">
          {DEPARTMENTS.map((department, index) => {
            const Icon = department.Icon;
            return (
              <article
                className="department-card reveal"
                style={{
                  transitionDelay: `${index * 60}ms`,
                  "--department-accent": department.accent,
                  "--department-tint": department.tint,
                }}
                key={department.id}
              >
                <div className="department-top">
                  <span className="department-icon" aria-hidden="true">
                    <Icon size={38} weight="duotone" />
                  </span>
                  <span>DEPT. {department.num}</span>
                </div>
                <h3>{department.name}</h3>
                <p className="mechanism">{department.mechanism}</p>
                <p>{department.description}</p>
                <div className="timing-note">{department.timing}</div>
              </article>
            );
          })}
        </div>
      </section>

      <section className="section outcomes-section" id="outcomes">
        <div className="section-heading reveal">
          <p className="eyebrow">CIVIC OUTCOMES</p>
          <h2>A report about the city, not only the budget.</h2>
          <p>The complete 5-year report will organize model outputs into five groups that a civic body can discuss.</p>
        </div>
        <div className="outcome-cards reveal">
          {[
            [UsersThree, "Population & tax base", "Resident change and the people, property, and business activity that support future tax revenue."],
            [CurrencyDollar, "Revenue & next budget", "Revenue change and the amount available for the next fiscal year."],
            [TrendDown, "Debt & fixed costs", "Debt, interest, and required costs that reduce the money users can allocate."],
            [Buildings, "Service delivery", "Access, quality, and stability across the six departments."],
            [Warning, "Repair backlog & risk", "Delayed maintenance and future repair exposure before a crisis."],
          ].map(([Icon, title, copy]) => (
            <article key={title}>
              <Icon size={32} weight="light" />
              <h3>{title}</h3>
              <p>{copy}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section factors-section">
        <div className="section-heading reveal">
          <p className="eyebrow">WHAT SHAPES THE SIMULATION</p>
          <h2>Controls, city conditions, and outside forces stay separate.</h2>
        </div>
        <div className="factor-grid reveal">
          <article>
            <SlidersHorizontal size={28} weight="light" />
            <span className="panel-kicker">USER-CONTROLLED</span>
            <h3>Choices the user makes</h3>
            <ul>
              <li>Six department budgets</li>
              <li>One shared fictional $90M wallet (18 coins × $5M)</li>
              <li>One economic scenario for comparison</li>
            </ul>
          </article>
          <article>
            <Database size={28} weight="light" />
            <span className="panel-kicker">INTERNAL FACTORS</span>
            <h3>State carried by the city</h3>
            <ul>
              <li>Debt and required payments</li>
              <li>Population and tax base</li>
              <li>Service levels and maintenance backlog</li>
            </ul>
          </article>
          <article>
            <TrendDown size={28} weight="light" />
            <span className="panel-kicker">EXTERNAL FACTORS</span>
            <h3>Conditions the city cannot control</h3>
            <ul>
              <li>Inflation and regional employment</li>
              <li>Interest rates and grants</li>
              <li>Major shocks recorded separately from budget choices</li>
            </ul>
          </article>
        </div>
      </section>

      <section className="section methodology-section" id="methodology">
        <div className="split-heading reveal">
          <div>
            <p className="eyebrow">HOW EACH DEPARTMENT IS CALCULATED</p>
            <h2>One department at a time.</h2>
          </div>
          <div className="split-copy">
            <p>
              Choose one department below. This panel compares that department's own results when its budget moves below or above the 3-coin starting point.
            </p>
            <p className="methodology-boundary">
              <strong>No department directly changes another.</strong>
              The full simulation later combines all six results through shared city outcomes. Sources guide the pattern; the coin numbers are simplified.
            </p>
          </div>
        </div>
        <div className="reveal"><MethodologyPreview /></div>
      </section>

      <section className="section terms-section" id="key-terms">
        <div className="section-heading reveal">
          <p className="eyebrow">KEYWORDS</p>
          <h2>Key terms used in the simulator.</h2>
        </div>
        <div className="term-list reveal">
          {TERMS.map(([term, definition]) => (
            <div className="term-row" key={term}>
              <strong>{term}</strong>
              <p>{definition}</p>
            </div>
          ))}
        </div>
      </section>
        </>
      ) : pathname === "/future-scenario" ? (
        <main className="mode-route-page future-route-page">
          <FutureScenario />
        </main>
      ) : pathname === "/historical-backtest" ? (
        <HistoricalBacktestPage onHome={() => navigate("/")} />
      ) : (
        <main className="mode-route-page">
          <section className="mode-route-hero">
            <div className="page-width mode-route-inner">
              <p className="eyebrow">PAGE NOT FOUND</p>
              <h1>This page does not exist.</h1>
              <button className="secondary-button" onClick={() => navigate("/")}>Back to Home</button>
            </div>
          </section>
        </main>
      )}

      <footer className="site-footer">
        <div className="page-width footer-inner">
          <div>
            <span className="brand footer-brand"><span className="brand-mark" /> TURNAROUND MAYOR</span>
            <p>A civic budget scenario and validation simulator.</p>
            <p className="motion-credit">
              Moving city background from the <a href="https://motionsites.ai/backgrounds" target="_blank" rel="noreferrer">MotionSites free library</a>.
            </p>
          </div>
          <div className="footer-actions">
            <button className="secondary-button" onClick={() => navigate("/historical-backtest")}>Historical Backtest</button>
            <button className="primary-button" onClick={() => navigate("/future-scenario")}>Future Scenario <ArrowRight size={17} /></button>
          </div>
        </div>
      </footer>

      {showAuth && (
        <AuthModal
          onClose={() => setShowAuth(false)}
          onAuthed={(authenticatedUser) => { setUser(authenticatedUser); setShowAuth(false); }}
        />
      )}
    </div>
  );
}

function AuthModal({ onClose, onAuthed }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = mode === "login"
        ? await api.login(email, password)
        : await api.register(email, password, name);
      setToken(result.token);
      onAuthed(result.user);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="auth-title" onClick={(event) => event.stopPropagation()}>
        <button className="modal-close" onClick={onClose} aria-label="Close sign-in dialog"><X size={19} /></button>
        <p className="panel-kicker">ACCOUNT</p>
        <h2 id="auth-title">{mode === "login" ? "Sign in" : "Create account"}</h2>
        {error && <div className="form-error">{error}</div>}
        <form onSubmit={submit}>
          {mode === "register" && (
            <label>Display name<input value={name} onChange={(event) => setName(event.target.value)} required /></label>
          )}
          <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <label>Password<input type="password" minLength="8" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          <button className="primary-button modal-submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Register"}</button>
        </form>
        <p className="modal-swap">
          {mode === "login" ? "No account yet?" : "Already have an account?"}{" "}
          <button onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
            {mode === "login" ? "Register" : "Sign in"}
          </button>
        </p>
      </div>
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";
import {
  ArrowRight,
  Books,
  Buildings,
  ChartLineUp,
  Check,
  CurrencyDollar,
  Database,
  FileText,
  HandHeart,
  Info,
  Minus,
  Plus,
  Siren,
  SlidersHorizontal,
  Train,
  TreeEvergreen,
  TrendDown,
  UsersThree,
  Warning,
  Wrench,
  X,
} from "@phosphor-icons/react";
import { api, getToken, setToken } from "./api.js";

const DEPARTMENTS = [
  {
    id: "safety",
    num: "01",
    Icon: Siren,
    accent: "#ff7b70",
    tint: "rgba(255, 123, 112, 0.13)",
    name: "Public Safety",
    mechanism: "Fast response · diminishing returns",
    description: "Police, fire, and emergency response.",
    timing: "Changes can appear quickly, but each extra coin helps less than the one before it.",
  },
  {
    id: "transit",
    num: "02",
    Icon: Train,
    accent: "#64c5ff",
    tint: "rgba(100, 197, 255, 0.13)",
    name: "Transit",
    mechanism: "Minimum service threshold",
    description: "Bus access, frequency, and reliability.",
    timing: "Service can lose usefulness when funding falls below a practical minimum.",
  },
  {
    id: "works",
    num: "03",
    Icon: Wrench,
    accent: "#f5b940",
    tint: "rgba(245, 185, 64, 0.13)",
    name: "Public Works",
    mechanism: "Maintenance compounds",
    description: "Roads, bridges, drainage, and snow removal.",
    timing: "Deferred work grows into a larger maintenance backlog and higher future repair exposure.",
  },
  {
    id: "parks",
    num: "04",
    Icon: TreeEvergreen,
    accent: "#76d56b",
    tint: "rgba(118, 213, 107, 0.13)",
    name: "Parks & Recreation",
    mechanism: "Immediate benefit · fades",
    description: "Parks, playgrounds, and community spaces.",
    timing: "Visible improvements arrive quickly but need continued upkeep to last.",
  },
  {
    id: "housing",
    num: "05",
    Icon: HandHeart,
    accent: "#df92ff",
    tint: "rgba(223, 146, 255, 0.13)",
    name: "Housing & Social Services",
    mechanism: "Delayed delivery",
    description: "Housing support and help for residents in crisis.",
    timing: "Projects take time to approve and build, so the largest effects arrive later.",
  },
  {
    id: "education",
    num: "06",
    Icon: Books,
    accent: "#9aa8ff",
    tint: "rgba(154, 168, 255, 0.13)",
    name: "Education",
    mechanism: "Long-term payoff",
    description: "Schools and after-school programs.",
    timing: "Benefits are slow to appear and carry into later years of the scenario.",
  },
];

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
    summary: "More funding may improve public-safety service, but each additional coin has a smaller effect than the one before it.",
    source: "Chalfin & McCrary, The Effect of Police on Crime",
    url: "https://www.nber.org/papers/w18815",
    values: ["Lower budget · 0 coins · 16 points below the starting level", "Starting plan · 3 coins · current service level", "Higher budget · 6 coins · 9 points above the starting level"],
  },
  transit: {
    summary: "Transit needs a minimum level of funding to remain useful. Below that level, service may become too limited for many riders.",
    source: "Transportation Research Board, TCRP Report 95, Chapter 9",
    url: "https://www.trb.org/publications/tcrp/tcrp_rpt_95c9.pdf",
    values: ["Lower budget · 0–1 coins · below the useful minimum", "Starting plan · 3 coins · current service level", "Higher budget · 4+ coins · more frequent and reliable"],
  },
  works: {
    summary: "Lower funding delays repairs and increases the maintenance backlog. Higher funding can reduce unfinished work and future repair costs.",
    source: "Federal Highway Administration, Pavement Preservation",
    url: "https://www.fhwa.dot.gov/asset/if08008/amo_05.cfm",
    values: ["Lower budget · 2 coins · backlog grows by $1M", "Starting plan · 3 coins · no new backlog added", "Higher budget · 4 coins · backlog falls by $1M"],
  },
  parks: {
    summary: "More Parks funding may improve access and satisfaction quickly, but part of the improvement may fade if the funding is not continued.",
    source: "Association of Park Renovation With Park Use in New York City",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC11007573/",
    values: ["Lower budget · 2 coins · park service gets worse", "Starting plan · 3 coins · current service level", "Higher budget · 4 coins · quick gain; part may fade"],
  },
  housing: {
    summary: "Housing funding takes time to produce results because projects must be approved and built before residents receive the benefit.",
    source: "U.S. Census Bureau, Survey of Construction: Length of Time",
    url: "https://www.census.gov/construction/nrc/data/time.html",
    values: ["Lower budget · 2 coins · fewer projects begin", "Starting plan · 3 coins · current project level", "Higher budget · 4 coins · added results begin in Year 2"],
  },
  education: {
    summary: "Education is a long-term investment. Changes made today affect future programs and the tax base later, rather than immediately.",
    source: "Jackson, Johnson & Persico, The Effect of School Finance Reforms",
    url: "https://www.nber.org/papers/w20118",
    values: ["Lower budget · 2 coins · fewer programs affect future results", "Starting plan · 3 coins · current program level", "Higher budget · 4 coins · added effect begins in Year 3"],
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

function OutcomePreview({ condition = "baseline", allocations }) {
  const groups = useMemo(() => {
    const balance = condition === "growth" ? 5 : condition === "slowdown" ? -6 : condition === "inflation" ? -3 : 0;
    const serviceEffects = [
      (Math.sqrt(allocations[0] + 1) - 2) * 6,
      allocations[1] <= 1 ? -12 : (allocations[1] - 3) * 3,
      (allocations[2] - 3) * 3.5,
      Math.sign(allocations[3] - 3) * (Math.sqrt(Math.abs(allocations[3] - 3) + 1) - 1) * 5,
      (allocations[4] - 3) * 1.8,
      (allocations[5] - 3) * 1.2,
    ];
    const serviceScore = Math.round(Math.max(35, Math.min(88, 68 + serviceEffects.reduce((sum, value) => sum + value, 0) + balance * 0.35)));
    const population = -4.8 + (allocations[4] - 3) * 0.45 + (allocations[5] - 3) * 0.35 + balance * 0.12;
    const taxBase = population * 0.45 + (allocations[5] - 3) * 1.6 + balance * 0.18;
    const revenue = -1.2 + taxBase * 0.65 + balance * 0.45;
    const backlogChange = 3 - allocations[2];
    const repairExposureChange = backlogChange >= 0 ? backlogChange * 4 : backlogChange * 2;
    const debt = 11.5 + Math.max(0, -revenue) * 0.35 + Math.max(0, repairExposureChange) * 0.45 - Math.max(0, revenue) * 0.15;
    const nextBudget = 18 * (1 + revenue / 100);
    const signed = (value) => `${value >= 0 ? "+" : ""}${value.toFixed(1)}%`;
    const signedMoney = (value) => `${value >= 0 ? "+" : "−"}$${Math.abs(value).toFixed(0)}M`;
    const serviceRows = DEPARTMENTS.map((department, index) => {
      const coins = allocations[index];
      const thresholdWarning = department.id === "transit" && coins <= 1;
      const status = thresholdWarning ? "Below threshold" : coins > 3 ? "Above inherited level" : coins < 3 ? "Below inherited level" : "Inherited level";
      const tone = thresholdWarning || coins < 3 ? "bad" : coins > 3 ? "good" : "neutral";
      return [department.name, `${coins} coins`, status, tone];
    });

    return [
      {
        title: "01 · Population & tax base",
        rows: [
          ["Population", signed(population), population > -1 ? "Improving" : "Risk", population > -1 ? "good" : "bad"],
          ["Tax base", signed(taxBase), taxBase >= 0 ? "Growing" : "Shrinking", taxBase >= 0 ? "good" : "bad"],
        ],
      },
      {
        title: "02 · Revenue & next budget",
        rows: [
          ["Revenue", signed(revenue), revenue >= 0 ? "Upside" : "Risk", revenue >= 0 ? "good" : "bad"],
          ["Next playable budget", `$${nextBudget.toFixed(1)}M`, "Illustrative", "neutral"],
        ],
      },
      {
        title: "03 · Debt & fixed costs",
        rows: [
          ["Debt pressure", signed(debt), debt < 8 ? "Stable" : "Risk", debt < 8 ? "good" : "bad"],
          ["Fixed-cost assumption", "Held constant", "Not user-controlled", "neutral"],
        ],
      },
      {
        title: "04 · Six departments",
        rows: [
          ["Combined service health", `${serviceScore} / 100`, serviceScore >= 70 ? "Stable" : "At risk", serviceScore >= 70 ? "good" : "bad"],
          ...serviceRows,
        ],
      },
      {
        title: "05 · Repair backlog & risk",
        rows: [
          ["Backlog change", signedMoney(backlogChange), backlogChange <= 0 ? "No added backlog" : "Added backlog", backlogChange <= 0 ? "good" : "bad"],
          ["Future repair exposure", signedMoney(repairExposureChange), repairExposureChange <= 0 ? "Risk reduced" : "Added risk", repairExposureChange <= 0 ? "good" : "bad"],
        ],
      },
    ];
  }, [allocations, condition]);

  return (
    <div className="outcome-groups">
      {groups.map((group) => (
        <section className="outcome-group" key={group.title}>
          <h4>{group.title}</h4>
          {group.rows.map(([label, value, status, tone]) => (
            <div className="outcome-row" key={label}>
              <span>{label}</span>
              <strong className={tone}>{value}</strong>
              <em className={tone}>{status}</em>
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}

function ScenarioBuilder() {
  const [allocations, setAllocations] = useState(DEPARTMENTS.map(() => 3));
  const [condition, setCondition] = useState("baseline");
  const [hasRun, setHasRun] = useState(false);
  const spent = allocations.reduce((sum, value) => sum + value, 0);
  const remaining = 18 - spent;

  function changeBudget(index, delta) {
    setHasRun(false);
    setAllocations((current) => {
      const next = [...current];
      const candidate = next[index] + delta;
      const total = current.reduce((sum, value) => sum + value, 0);
      if (candidate < 0 || candidate > 8) return current;
      if (delta > 0 && total >= 18) return current;
      next[index] = candidate;
      return next;
    });
  }

  function reset() {
    setAllocations(DEPARTMENTS.map(() => 3));
    setCondition("baseline");
    setHasRun(false);
  }

  return (
    <section className="section scenario-section" id="future-scenario">
      <div className="section-heading reveal">
        <p className="eyebrow">FUTURE SCENARIO · MAKE YOUR CHOICES</p>
        <h2>Plan Ashford's next 5 years.</h2>
        <p>
          You have one $18M city budget, shown as 18 coins. Divide all 18 coins among six departments, choose an economic condition, and preview how the city may change.
        </p>
      </div>

      <div className="builder-guide reveal">
        <article>
          <span>01</span>
          <h3>One shared budget</h3>
          <p>18 coins = $18M. To give one department more, you must give another department less.</p>
        </article>
        <article>
          <span>02</span>
          <h3>How departments connect</h3>
          <p>Each department changes its own results first. Those results then affect citywide outcomes together.</p>
        </article>
        <article>
          <span>03</span>
          <h3>Builder vs. Methodology</h3>
          <p>Use this builder to make choices and see results. Methodology explains the rules, assumptions, formulas, and sources.</p>
        </article>
      </div>
      <p className="builder-scope-note reveal">
        The full version uses this same logic across all 5 years. It does not switch to a different department system later.
      </p>

      <div className="scenario-grid reveal">
        <div className="allocation-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">FICTIONAL PLAYABLE BUDGET</span>
              <h3>$18M = 18 coins</h3>
            </div>
            <div className={`wallet ${remaining === 0 ? "ready" : "open"}`}>
              <span>{spent} / 18 spent</span>
              <strong>{remaining}</strong>
              <small>remaining</small>
            </div>
          </div>

          <div className="allocation-list">
            {DEPARTMENTS.map((department, index) => {
              const Icon = department.Icon;
              return (
                <div className="allocation-row" key={department.id}>
                  <div className="allocation-name">
                    <Icon size={22} weight="light" aria-hidden="true" />
                    <span>{department.name}</span>
                  </div>
                  <div className="coin-control" aria-label={`${department.name} budget`}>
                    <button onClick={() => changeBudget(index, -1)} disabled={allocations[index] === 0} aria-label={`Remove one coin from ${department.name}`}>
                      <Minus size={15} />
                    </button>
                    <strong>{allocations[index]}</strong>
                    <button onClick={() => changeBudget(index, 1)} disabled={allocations[index] === 8 || remaining === 0} aria-label={`Add one coin to ${department.name}`}>
                      <Plus size={15} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="allocation-help">
            <p><strong>You start with all 18 coins assigned:</strong> 3 coins to each department. Remove a coin from one department before adding it to another.</p>
            <p>Departments do not directly change one another. Their results connect indirectly through satisfaction, population, the tax base, and next year's shared budget.</p>
            <p><strong>1 coin represents $1M</strong> of Ashford's fictional budget. It is a game value, not Scranton's real discretionary budget.</p>
          </div>
        </div>

        <div className="conditions-panel">
          <div className="panel-heading simple">
            <div>
              <span className="panel-kicker">ECONOMIC SCENARIO</span>
              <h3>Choose an economic condition</h3>
            </div>
          </div>
          <p className="condition-help">
            Test the same budget under a different economic condition. This is a stated assumption, not a city policy.
          </p>
          <div className="condition-options">
            {[
              ["baseline", "Baseline", "No additional economic shock"],
              ["slowdown", "Slowdown", "Lower revenue and more service pressure"],
              ["growth", "Regional growth", "Stronger jobs and local revenue"],
              ["inflation", "High inflation", "Costs rise faster than revenue"],
            ].map(([id, label, description]) => (
              <button className={condition === id ? "selected" : ""} key={id} onClick={() => { setCondition(id); setHasRun(false); }}>
                <span>{label}</span>
                <small>{description}</small>
                {condition === id && <Check size={18} weight="bold" />}
              </button>
            ))}
          </div>

          <div className="event-note">
            <strong>Outside factors are recorded separately.</strong>
            <span>Major items the city cannot control — such as federal aid, asset sales, and legal outcomes — are labeled separately from budget choices. The Historical Backtest loads them from the recorded history.</span>
          </div>

          <div className="builder-actions">
            <button className="text-button" onClick={reset}>Reset inherited plan</button>
            <button className="primary-button" disabled={remaining !== 0} onClick={() => setHasRun(true)}>
              Preview current prototype <ArrowRight size={18} />
            </button>
          </div>
        </div>
      </div>

      {hasRun && (
        <div className="scenario-report reveal on" aria-live="polite">
          <div className="report-copy">
            <span className="panel-kicker">CURRENT PROTOTYPE OUTPUT</span>
            <h3>Simplified civic outcome preview</h3>
            <p>
              These are fictional teaching outputs for Ashford. Scranton data grounds the starting context, but this report is not an official forecast for Scranton or any real city.
            </p>
            <p>
              This preview shows the planned report structure, but it does not yet run each department's timing rule year by year. The complete 5-year engine and backtest are the next implementation steps.
            </p>
          </div>
          <OutcomePreview condition={condition} allocations={allocations} />
        </div>
      )}
    </section>
  );
}

function MethodologyPreview() {
  const [selected, setSelected] = useState("safety");
  const detail = ASSUMPTION_DETAILS[selected];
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
        <span className="panel-kicker">WHEN THIS DEPARTMENT'S BUDGET CHANGES</span>
        <p>{detail.summary}</p>
        <span className="assumption-example-label">EXAMPLE · COMPARED WITH THE 3-COIN STARTING PLAN</span>
        <ul>
          {detail.values.map((value) => <li key={value}>{value}</li>)}
        </ul>
        <div className="source-note">
          <Info size={18} />
          <div>
            <strong>Evidence and limits</strong>
            <p>
              Research supports the general direction or timing of this relationship. It does not show that one coin causes the exact change shown here. These are simplified settings for fictional Ashford, and the Scranton backtest will check whether the complete model produces reasonable results. Source: {" "}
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
            <video
              src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260403_050628_c4e32401-fab4-4a27-b7a8-6e9291cd5959.mp4"
              poster="/assets/ashford-industrial-hero.png"
              autoPlay={!reducedMotion}
              muted
              loop
              playsInline
              preload="metadata"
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
              <li>One shared fictional $18M wallet</li>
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
            <p className="eyebrow">HOW BUDGET CHOICES CHANGE THE CITY</p>
            <h2>See what may change when a department gets more or less money.</h2>
          </div>
          <div className="split-copy">
            <p>
              Choose a department below. You will see which result may change, when the change begins, and how the simulation applies the rule.
            </p>
            <ol className="methodology-guide">
              <li><span>1</span>What result changes</li>
              <li><span>2</span>How quickly the change appears</li>
              <li><span>3</span>Which research supports the rule</li>
            </ol>
            <p className="methodology-limit">Research guides the direction and timing of each rule. It does not provide the exact coin results. The coin values are simplified settings for Ashford and will be checked against Scranton's historical results.</p>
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
          <ScenarioBuilder />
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

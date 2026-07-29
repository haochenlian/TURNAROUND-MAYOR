import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowClockwise,
  ArrowRight,
  CaretDown,
  Check,
  Coins,
  Gauge,
  Info,
  Lightbulb,
  Newspaper,
  Question,
  Scales,
  Shuffle,
  UsersThree,
  Warning,
} from "@phosphor-icons/react";
import { DEPARTMENTS } from "./departments.js";
import CityView from "./CityView.jsx";
import EventArt from "./EventArt.jsx";
import { api } from "./api.js";

/*
 * Future Scenario — the playable 5-year run.
 *
 * Every number comes from POST /api/simulate (the deterministic Python engine).
 * This file renders and animates; it never re-implements a formula.
 *
 * The random draw happens HERE, not in the engine: a seeded PRNG picks from the
 * eligible pool the server reports, and only the chosen card id is sent back.
 * That is what keeps the engine a pure function and the backtest possible.
 */

const TOTAL_YEARS = 5;
const money = (v) => `$${Number(v).toFixed(1)}M`;
const signedPct = (v) => `${v >= 0 ? "+" : ""}${Number(v).toFixed(1)}%`;
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Deterministic PRNG so a seed + the same choices always replay identically. */
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const newSeed = () => Math.floor(Math.random() * 1e9);

function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = (event) => setReduced(event.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

function useCountUp(value, duration = 900) {
  const [display, setDisplay] = useState(value);
  const fromRef = useRef(value);
  useEffect(() => {
    const from = fromRef.current;
    if (from === value) return undefined;
    let raf;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      setDisplay(from + (value - from) * (1 - Math.pow(1 - t, 3)));
      if (t < 1) raf = requestAnimationFrame(tick);
      else fromRef.current = value;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, duration]);
  return display;
}

function CountUp({ value, format = (v) => Math.round(v).toLocaleString() }) {
  return <>{format(useCountUp(value))}</>;
}

function StatCard({ Icon, label, value, format, delta, deltaGood, sub }) {
  return (
    <div className="fs-stat">
      <span className="fs-stat-label"><Icon size={15} weight="bold" /> {label}</span>
      <strong><CountUp value={value} format={format} /></strong>
      {delta && <em className={deltaGood ? "good" : "bad"}>{delta}</em>}
      {sub && <small>{sub}</small>}
    </div>
  );
}

/* ------------------------------------------------------- where the money goes */

const DONUT_R = 68;
const DONUT_C = 2 * Math.PI * DONUT_R;

function BudgetDonut({ allocations, coins, onHover, hovered }) {
  const spent = allocations.reduce((a, b) => a + b, 0);
  const remaining = coins - spent;

  const segments = useMemo(() => {
    let start = 0;
    return DEPARTMENTS.map((dept, index) => {
      const value = allocations[index];
      const length = (value / coins) * DONUT_C;
      const seg = { dept, index, value, length, start };
      start += length;
      return seg;
    }).filter((seg) => seg.value > 0);
  }, [allocations, coins]);

  return (
    <div className="fs-donut">
      <span className="panel-kicker">WHERE THE MONEY GOES</span>
      <div className="fs-donut-chart">
        <svg viewBox="0 0 180 180" role="img" aria-label="Budget split by department">
          <circle cx="90" cy="90" r={DONUT_R} className="fs-donut-track" />
          {segments.map(({ dept, index, length, start }) => (
            <circle
              key={dept.id}
              cx="90" cy="90" r={DONUT_R}
              className={`fs-donut-seg ${hovered === index ? "up" : ""} ${hovered !== null && hovered !== index ? "down" : ""}`}
              stroke={dept.accent}
              strokeDasharray={`${Math.max(0, length - 2)} ${DONUT_C - Math.max(0, length - 2)}`}
              strokeDashoffset={-start}
              onMouseEnter={() => onHover(index)}
              onMouseLeave={() => onHover(null)}
            />
          ))}
          {remaining > 0 && (
            <circle cx="90" cy="90" r={DONUT_R} className="fs-donut-open"
                    strokeDasharray={`${(remaining / coins) * DONUT_C - 2} ${DONUT_C}`}
                    strokeDashoffset={-((spent / coins) * DONUT_C)} />
          )}
        </svg>
        <div className="fs-donut-centre">
          {hovered !== null && allocations[hovered] > 0 ? (
            <>
              <strong>${allocations[hovered]}M</strong>
              <small>{DEPARTMENTS[hovered].name}</small>
            </>
          ) : (
            <>
              <strong>${spent}M</strong>
              <small>{remaining > 0 ? `${remaining} coins unassigned` : `of $${coins}M assigned`}</small>
            </>
          )}
        </div>
      </div>
      <ul className="fs-donut-legend">
        {DEPARTMENTS.map((dept, index) => (
          <li key={dept.id}
              className={`${allocations[index] === 0 ? "empty" : ""} ${hovered === index ? "on" : ""}`}
              onMouseEnter={() => onHover(index)} onMouseLeave={() => onHover(null)}>
            <i style={{ background: dept.accent }} />
            <span>{dept.name}</span>
            <b>${allocations[index]}M</b>
            <em>{spent ? Math.round((allocations[index] / coins) * 100) : 0}%</em>
          </li>
        ))}
        <li className="total">
          <i />
          <span>Total assigned</span>
          <b>${spent}M</b>
          <em>{Math.round((spent / coins) * 100)}%</em>
        </li>
      </ul>
    </div>
  );
}

/* ---------------------------------------------------------------- briefing */

function Ledger({ ledger }) {
  const rows = [
    ["Personnel · health · pension", -ledger.fixedCosts + 11, "real: $72.8M (64.3% of the budget)"],
    ["Interest and debt service", -ledger.interest, "real: $10.6M (9.4%)"],
    ["Rigid operations (utilities, fuel, salt)", -11, "simplified assumption"],
  ];
  const share = Math.round((ledger.discretionary / ledger.budget) * 100);
  return (
    <div className="fs-ledger">
      <div className="fs-ledger-row total">
        <span>Ashford's annual budget</span>
        <strong>{money(ledger.budget)}</strong>
        <em>anchored to Scranton's 2025 budget of $113,170,111.88</em>
      </div>
      {rows.map(([label, amount, note]) => (
        <div className="fs-ledger-row" key={label}>
          <span>{label}</span>
          <strong className="bad">−{money(Math.abs(amount))}</strong>
          <em>{note}</em>
        </div>
      ))}
      <div className="fs-ledger-row result">
        <span>You decide</span>
        <strong className="good">{money(ledger.discretionary)}</strong>
        <em>{ledger.discretionary} coins · 1 coin = $1M</em>
      </div>
      <p className="fs-ledger-punch">
        You control about <b>{share}%</b> <i>of the city budget.</i>
      </p>
    </div>
  );
}

/**
 * The deck reads like a feature tour: a sticky index of every card on the left,
 * the cards themselves scrolling on the right. Each card leads with a picture,
 * because nobody reads eight paragraphs of rules before they have played.
 *
 * Drop a file into client/public/events/ and add `photo` to EVENT_PHOTOS below
 * and that card uses the real photograph instead of the illustration.
 */
const EVENT_PHOTOS = {
  // federal_rescue: "/events/arpa.jpg",
  // sewer_sale: "/events/sewer.jpg",
  // back_pay: "/events/courthouse.jpg",
  // flash_flood: "/events/flood-2023.jpg",
  // fema_grant: "/events/buyout.jpg",
  // pandemic_shock: "/events/closed-downtown.jpg",
  // credit_upgrade: "/events/city-hall.jpg",
};

function EventDeck({ deck, heading, intro }) {
  const [active, setActive] = useState(deck[0]?.id);
  const [seen, setSeen] = useState(() => new Set());
  const refs = useRef({});

  useEffect(() => {
    const nodes = Object.entries(refs.current).filter(([, node]) => node);
    const spy = new IntersectionObserver(
      (entries) => entries.forEach((entry) => {
        if (entry.isIntersecting) setActive(entry.target.dataset.card);
      }),
      { threshold: 0.5, rootMargin: "-10% 0px -35% 0px" },
    );
    const reveal = new IntersectionObserver(
      (entries) => entries.forEach((entry) => {
        if (entry.isIntersecting) {
          setSeen((current) => new Set(current).add(entry.target.dataset.card));
        }
      }),
      { threshold: 0.12 },
    );
    nodes.forEach(([, node]) => { spy.observe(node); reveal.observe(node); });
    return () => { spy.disconnect(); reveal.disconnect(); };
  }, [deck]);

  return (
    <div className="fs-deck-section">
      <div className="fs-deck-heading">
        <h3 className="fs-subhead">{heading}</h3>
        <p className="fs-note fs-deck-intro">{intro}</p>
      </div>

      <div className="fs-deck-layout">
        <aside className="fs-deck-index">
        <ul>
          {deck.map((card) => (
            <li key={card.id}>
              <button className={active === card.id ? "on" : ""}
                      onClick={() => refs.current[card.id]?.scrollIntoView({
                        behavior: "smooth", block: "center",
                      })}>
                <span>{card.title}</span>
                {card.count > 1 && <b>×{card.count}</b>}
              </button>
            </li>
          ))}
        </ul>
        </aside>

        <div className="fs-deck-cards">
          {deck.map((card) => {
            const options = card.choices || card.branches;
            const photo = EVENT_PHOTOS[card.id];
            return (
              <article key={card.id} data-card={card.id}
                       ref={(node) => { refs.current[card.id] = node; }}
                       className={`fs-deck-card ${seen.has(card.id) ? "in" : ""}`}>
                <div className="fs-deck-art">
                  {photo
                    ? <img src={photo} alt="" loading="lazy" />
                    : <EventArt id={card.id} />}
                </div>
                <div className="fs-deck-body">
                  <span className="fs-deck-when">{card.appears}</span>
                  <h4>{card.title}{card.count > 1 && <b> ×{card.count}</b>}</h4>
                  <p>{card.summary}</p>
                  {card.impact && (
                    <p className="fs-event-impact">
                      <strong>What changes</strong>
                      <span>{card.impact}</span>
                    </p>
                  )}
                  {options && (
                    <>
                      <p className="fs-option-explainer">
                        {card.kind === "choice"
                          ? "If this card is drawn, you choose one:"
                          : "You do not choose. The model uses the repair backlog to pick one result:"}
                      </p>
                      <ul className="fs-deck-options">
                        {options.map((option) => (
                          <li key={option.id}>
                            <strong>{option.label}</strong>
                            <span>{option.detail}</span>
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                  {card.real && (
                    <p className="fs-deck-real">
                      <Info size={15} weight="bold" />
                      <span>
                        {card.real}{" "}
                        {card.url && <a href={card.url} target="_blank" rel="noreferrer">{card.source}</a>}
                      </span>
                    </p>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ report */

/**
 * Deferred maintenance is the sharpest lesson in the model: skipping upkeep is
 * borrowing at a terrible rate. Two jargon labels and a lot of white space did
 * not say that, so the card now shows how close the city is to something
 * breaking and what it will cost when it does.
 */
function BacklogPanel({ report, rule }) {
  const threshold = rule?.threshold ?? 20;
  const multiplier = rule?.multiplier ?? 4;
  const perCoin = rule?.perCoin ?? 1;
  const fill = Math.min(100, (report.backlog / threshold) * 100);
  const away = Math.max(0, threshold - report.backlog);
  const state = report.blowout
    ? { tone: "bad", text: "Something broke this year." }
    : away === 0
      ? { tone: "bad", text: "At the breaking point." }
      : away <= perCoin * 2
        ? { tone: "warn", text: `${money(away)} away from something breaking.` }
        : { tone: "ok", text: `${money(away)} of room before something breaks.` };

  return (
    <div className="fs-backlog">
      <div className="fs-backlog-top">
        <div>
          <span>Repairs the city has put off</span>
          <strong><CountUp value={report.backlog} format={money} /></strong>
        </div>
        <em className={state.tone}>{state.text}</em>
      </div>

      <div className="fs-backlog-gauge" role="img"
           aria-label={`Backlog ${money(report.backlog)} of a ${money(threshold)} breaking point`}>
        <div className={`fs-backlog-fill ${state.tone}`} style={{ width: `${fill}%` }} />
        <span className="fs-backlog-mark" style={{ left: "100%" }}>
          <i />
          <b>{money(threshold)} — it breaks</b>
        </span>
      </div>

      <p className="fs-backlog-explain">
        Every coin below the 3-coin plan on Public Works adds {money(perCoin)} of skipped repairs.
        Every coin above it clears {money(perCoin)}.
      </p>

      <div className="fs-backlog-cost">
        <span>If it breaks, the emergency repair costs</span>
        <strong className="bad">{money(rule ? rule.chunk * multiplier : 20)}</strong>
        <em>{multiplier}× what the upkeep would have cost — and it goes on the debt</em>
      </div>
    </div>
  );
}

/**
 * The wallet is the number a budget player cares about most. Going from 18 coins
 * to 16 without an explanation is the one thing this screen must never do, so the
 * whole subtraction is shown, plus the reason in one sentence.
 */
function WalletChange({ report, previousCoins }) {
  const change = report.nextCoins - previousCoins;
  const rows = [
    ["City revenue", report.revenue, "what the city collected this year"],
    ["Fixed costs", -report.fixedCosts, "personnel, pensions, contracts — not yours to move"],
    ["Interest on debt", -report.interest, `${(report.interestRate * 100).toFixed(1)}% on ${money(report.debt)} of debt`],
  ];
  if (report.obligation) {
    rows.push(["Court-ordered payment", -report.obligation, "a bill you cannot refuse"]);
  }
  if (report.cashCost) {
    rows.push(["Emergency costs", -report.cashCost, "paid out of this year's operating budget"]);
  }

  const reason = report.borrowed
    ? "The city could not cover minimum services and had to borrow."
    : change < 0
      ? report.populationChangePct < 0
        ? `Fewer residents means less tax revenue: population fell ${signedPct(report.populationChangePct)}.`
        : "Fixed costs and interest grew faster than revenue."
      : change > 0
        ? report.populationChangePct > 0
          ? `More residents means more tax revenue: population rose ${signedPct(report.populationChangePct)}.`
          : "Revenue grew faster than your fixed costs and interest."
        : "Revenue, fixed costs and interest roughly cancelled out.";

  return (
    <section className="fs-wallet-change">
      <div className="fs-wc-head">
        <span className="panel-kicker">YOUR WALLET NEXT YEAR</span>
        <div className="fs-wc-swing">
          <b>{previousCoins}</b>
          <ArrowRight size={20} weight="bold" />
          <b className={change < 0 ? "bad" : change > 0 ? "good" : ""}>{report.nextCoins}</b>
          <span>coins</span>
          {change !== 0 && (
            <em className={change < 0 ? "bad" : "good"}>
              {change > 0 ? "+" : ""}{change}
            </em>
          )}
        </div>
        <p>{reason}</p>
      </div>
      <div className="fs-wc-maths">
        {rows.map(([label, amount, note]) => (
          <div className="fs-wc-row" key={label}>
            <span>{label}<i>{note}</i></span>
            <strong className={amount < 0 ? "bad" : ""}>
              {amount < 0 ? "−" : ""}{money(Math.abs(amount))}
            </strong>
          </div>
        ))}
        <div className="fs-wc-row result">
          <span>Left for you to divide</span>
          <strong>{money(report.discretionary)} <i>= {report.nextCoins} coins</i></strong>
        </div>
        {report.borrowed > 0 && (
          <p className="fs-wc-borrowed">
            That was below the {money(8)} floor, so the city borrowed {money(report.borrowed)} to
            keep basic services running. Two straight years of this and the state takes over.
          </p>
        )}
      </div>
    </section>
  );
}

function AttributionBar({ row, label, format = (v) => v.toFixed(1) }) {
  const parts = [
    ["budget", "How you split the budget", "var(--accent)"],
    ["condition", "The economy you picked", "#3f8ec9"],
    ["event", "The card you drew", "#d8574f"],
  ];
  const scale = Math.max(...parts.map(([key]) => Math.abs(row[key])), 0.001);
  return (
    <div className="fs-attr">
      {/* The comparison point has to be on screen, or these numbers mean nothing. */}
      <p className="fs-attr-basis">
        Everything below is measured against <b>a plain year</b>: the balanced plan
        (3 coins each), a Baseline economy, and no event. That plain year would have left
        {" "}{label.toLowerCase()} at <b>{format(row.baseline)}</b>.
      </p>
      {parts.map(([key, text, color]) => (
        <div className="fs-attr-row" key={key}>
          <span>{text}</span>
          <div className="fs-attr-track">
            <i className={row[key] >= 0 ? "pos" : "neg"}
               style={{ width: `${(Math.abs(row[key]) / scale) * 50}%`, background: color }} />
          </div>
          {row[key] === 0 ? (
            <strong className="none">no effect</strong>
          ) : (
            <strong className={row[key] > 0 ? "good" : "bad"}>
              {row[key] > 0 ? "+" : ""}{format(row[key])}
            </strong>
          )}
        </div>
      ))}
      <div className="fs-attr-total">
        <span>Your year ended at <b>{format(row.actual)}</b> — that is</span>
        <strong className={row.total > 0 ? "good" : row.total < 0 ? "bad" : "none"}>
          {row.total > 0 ? "+" : ""}{format(row.total)}
        </strong>
        <em>versus the plain year</em>
      </div>
      <details className="fs-attr-explain">
        <summary>How is this split worked out?</summary>
        <div>
          <strong>It is calculated, not guessed. The method is Shapley attribution.</strong>
          <p>
            The model replays this same year eight times, switching your budget, the economic
            condition and the drawn card on and off in every combination, then averages how much
            each one moves the result. That is why the three numbers always add up exactly.
          </p>
          <p>
            It explains results inside this simulation. It does not prove cause and effect in a
            real city.
          </p>
        </div>
      </details>
    </div>
  );
}

function YearReport({ report, previousCoins, backlogRule }) {
  const [metric, setMetric] = useState("satisfaction");
  const attribution = report.attribution?.[metric];
  const metricLabels = {
    satisfaction: "Resident satisfaction",
    population: "Population",
    debt: "Debt",
    nextCoins: "Next year's coins",
    backlog: "Maintenance backlog",
  };

  const groups = [
    {
      title: "01 · Population & tax base",
      rows: [
        ["Population", <CountUp key="p" value={report.population} />, signedPct(report.populationChangePct), report.populationChangePct >= 0],
        ["Tax-base index", (report.taxBaseMult * 100).toFixed(1), report.taxBaseMult > 1 ? "growing" : report.taxBaseMult < 1 ? "shrinking" : "baseline 100", report.taxBaseMult >= 1],
      ],
    },
    {
      title: "02 · Revenue & next budget",
      rows: [
        ["City revenue", money(report.revenue), `revenue index ${(report.revenueIndex * 100).toFixed(1)}`, report.revenueIndex >= 1],
        ["Next year's coins", `${report.nextCoins} coins`, report.borrowed ? `borrowed ${money(report.borrowed)}` : "fully funded", !report.borrowed],
      ],
    },
    {
      title: "03 · Debt & fixed costs",
      rows: [
        ["Debt", money(report.debt), `interest ${money(report.interest)} at ${(report.interestRate * 100).toFixed(1)}%`, report.debt <= 140],
        ["Fixed costs", money(report.fixedCosts), report.obligation ? `plus ${money(report.obligation)} court-ordered` : "not user-controlled", !report.obligation],
      ],
    },
    { title: "04 · Six departments", departments: true },
    {
      title: "05 · Repairs you have put off",
      backlog: true,
      why: report.backlogChange,
    },
  ];

  return (
    <>
      <WalletChange report={report} previousCoins={previousCoins} />
      <div className="fs-report-groups">
        {groups.map((group, index) => (
          <section className="fs-report-group" key={group.title} style={{ animationDelay: `${index * 110}ms` }}>
            <h4>{group.title}</h4>
            {group.backlog ? (
              <BacklogPanel report={report} rule={backlogRule} />
            ) : group.departments ? (
              <div className="fs-score-bars">
                {DEPARTMENTS.map((dept) => {
                  const change = report.scoreChanges?.[dept.id];
                  return (
                    <div className="fs-score-bar" key={dept.id}>
                      <span>{dept.name}</span>
                      <div className="fs-score-track">
                        <div className="fs-score-fill" style={{ width: `${report.scores[dept.id]}%`, background: dept.accent }} />
                      </div>
                      <strong><CountUp value={report.scores[dept.id]} format={(v) => v.toFixed(0)} /></strong>
                      {/* No score moves without the screen saying why. */}
                      {change && change.total !== 0 && (
                        <ul className="fs-score-why">
                          <li className="head">
                            <b className={change.total > 0 ? "good" : "bad"}>
                              {change.total > 0 ? "+" : ""}{change.total}
                            </b>
                            <span>from {change.from}</span>
                          </li>
                          {change.parts.map((part, index) => (
                            <li key={index}>
                              <b className={part.amount > 0 ? "good" : "bad"}>
                                {part.amount > 0 ? "+" : ""}{part.amount}
                              </b>
                              <span>{part.why}</span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
                <small className="fs-score-note">
                  0–100 service score · 50 = typical small city · satisfaction {report.satisfaction}
                </small>
              </div>
            ) : (
              <>
                {group.rows.map(([label, value, note, good]) => (
                  <div className="fs-report-row" key={label}>
                    <span>{label}</span>
                    <strong>{value}</strong>
                    {note && <em className={good ? "good" : "bad"}>{note}</em>}
                  </div>
                ))}
                {group.why && group.why.total !== 0 && (
                  <ul className="fs-score-why standalone">
                    <li className="head">
                      <b className={group.why.total > 0 ? "bad" : "good"}>
                        {group.why.total > 0 ? "+" : ""}{money(group.why.total)}
                      </b>
                      <span>from {money(group.why.from)}</span>
                    </li>
                    {group.why.parts.map((part, index) => (
                      <li key={index}>
                        <b className={part.amount > 0 ? "bad" : "good"}>
                          {part.amount > 0 ? "+" : ""}{money(part.amount)}
                        </b>
                        <span>{part.why}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </>
            )}
          </section>
        ))}
      </div>

      {report.queued?.length > 0 && (
        <section className="fs-queued">
          <span className="panel-kicker">WHAT THIS YEAR LOCKED IN FOR LATER</span>
          <p className="fs-note">
            These are already paid for. They arrive whether or not you are still in office.
          </p>
          <ul>
            {report.queued.map((item, index) => (
              <li key={index}>
                <b>Year {item.arrives}</b>
                <span>{item.detail}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {attribution && (
        <section className="fs-attr-panel">
          <div className="fs-attr-head">
            <div>
              <span className="panel-kicker">WHY DID IT CHANGE?</span>
              <h4>What moved {metricLabels[metric].toLowerCase()} this year</h4>
            </div>
            <div className="fs-attr-tabs">
              {Object.keys(metricLabels).map((key) => (
                <button key={key} className={metric === key ? "selected" : ""} onClick={() => setMetric(key)}>
                  {metricLabels[key]}
                </button>
              ))}
            </div>
          </div>
          <AttributionBar row={attribution} label={metricLabels[metric]}
                          format={(v) => (metric === "population" ? Math.round(v).toLocaleString() : v.toFixed(1))} />
        </section>
      )}
    </>
  );
}

/* ------------------------------------------------------------------ ending */

const ENDING_STYLE = {
  durable: { tone: "good", stamp: "DURABLE TURNAROUND" },
  "short-term": { tone: "warn", stamp: "SHORT-TERM WIN" },
  foundation: { tone: "warn", stamp: "FOUNDATION LAID" },
  failed: { tone: "bad", stamp: "FAILED TURNAROUND" },
  takeover: { tone: "bad", stamp: "STATE TAKEOVER" },
};

/**
 * The two-verdict design only clicks when you can SEE the four outcomes and
 * where your run landed. One chart says what three paragraphs could not:
 * a mayor can look good for five years and still hand over a wreck.
 */
function OutcomeQuadrant({ final }) {
  const W = 560; const H = 430;
  const PAD = { l: 92, r: 26, t: 26, b: 74 };
  const xMark = final.termPassMark;
  const yMark = final.legacyPassMark;
  const xMax = Math.max(xMark * 2, final.termScore * 1.25, 1);
  const yMax = Math.max(yMark * 2, final.legacyScore * 1.25, 1);
  const px = (v) => PAD.l + (clampNum(v, 0, xMax) / xMax) * (W - PAD.l - PAD.r);
  const py = (v) => H - PAD.b - (clampNum(v, 0, yMax) / yMax) * (H - PAD.t - PAD.b);
  const cx = px(xMark); const cy = py(yMark);
  const you = { x: px(final.termScore), y: py(final.legacyScore) };

  const quadrants = [
    { id: "foundation", x: PAD.l, y: PAD.t, w: cx - PAD.l, h: cy - PAD.t,
      title: "Foundation Laid", note: "no one felt it yet" },
    { id: "durable", x: cx, y: PAD.t, w: W - PAD.r - cx, h: cy - PAD.t,
      title: "Durable Turnaround", note: "good now, good later" },
    { id: "failed", x: PAD.l, y: cy, w: cx - PAD.l, h: H - PAD.b - cy,
      title: "Failed Turnaround", note: "neither" },
    { id: "short-term", x: cx, y: cy, w: W - PAD.r - cx, h: H - PAD.b - cy,
      title: "Short-Term Win", note: "looked good, left a mess" },
  ];

  return (
    <figure className="fs-quadrant">
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label={`Your run scored ${final.termScore} on term performance and ${final.legacyScore} on legacy`}>
        {quadrants.map((q) => (
          <g key={q.id} className={`fs-q ${final.ending === q.id ? "on" : ""}`}>
            <rect x={q.x} y={q.y} width={q.w} height={q.h} rx="6" />
            <text x={q.x + q.w / 2} y={q.y + q.h / 2 - 6} textAnchor="middle" className="fs-q-title">
              {q.title}
            </text>
            <text x={q.x + q.w / 2} y={q.y + q.h / 2 + 13} textAnchor="middle" className="fs-q-note">
              {q.note}
            </text>
          </g>
        ))}

        {/* the two pass marks */}
        <line x1={cx} y1={PAD.t} x2={cx} y2={H - PAD.b} className="fs-q-axis" />
        <line x1={PAD.l} y1={cy} x2={W - PAD.r} y2={cy} className="fs-q-axis" />
        <text x={cx} y={H - PAD.b + 17} textAnchor="middle" className="fs-q-mark">pass {xMark}</text>
        <text x={PAD.l - 8} y={cy + 4} textAnchor="end" className="fs-q-mark">pass {yMark}</text>

        {/* where you landed */}
        <line x1={you.x} y1={you.y} x2={you.x} y2={H - PAD.b} className="fs-q-drop" />
        <line x1={PAD.l} y1={you.y} x2={you.x} y2={you.y} className="fs-q-drop" />
        <circle cx={you.x} cy={you.y} r="17" className="fs-q-halo" />
        <circle cx={you.x} cy={you.y} r="8" className="fs-q-dot" />
        <text x={you.x + (you.x > W / 2 ? -16 : 16)} y={you.y - 20}
              textAnchor={you.x > W / 2 ? "end" : "start"} className="fs-q-you">
          your run
        </text>

        {/* axes */}
        <text x={PAD.l + (W - PAD.l - PAD.r) / 2} y={H - 16} textAnchor="middle" className="fs-q-axis-label">
          What your five years delivered  →
        </text>
        <text transform={`translate(24 ${PAD.t + (H - PAD.t - PAD.b) / 2}) rotate(-90)`}
              textAnchor="middle" className="fs-q-axis-label">
          The city you hand over  →
        </text>
      </svg>
    </figure>
  );
}

const clampNum = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

/* Six columns of coins need six labels that fit in about seven characters. */
const SHORT_DEPT = {
  safety: "Safety", transit: "Transit", works: "Works",
  parks: "Parks", housing: "Housing", education: "School",
};

/* One instruction, in the plainest words the engine can manage.
 *
 * A player who loses and cannot see what to change simply stops playing. The
 * sentence comes from the engine, which knows what the run actually did — the
 * screen never guesses. */
function AdviceCard({ advice, good }) {
  if (!advice) return null;
  return (
    <div className={`fs-advice ${good ? "good" : ""}`}>
      <span className="fs-advice-badge"><Lightbulb size={17} weight="fill" /></span>
      <div>
        <span className="panel-kicker">{good ? "WHAT TO TRY NEXT" : "THE ONE THING TO CHANGE"}</span>
        <p className="fs-advice-problem">{advice.problem}</p>
        <p className="fs-advice-fix">{advice.fix}</p>
      </div>
    </div>
  );
}

/* "Just tell me what happened." — the ending in ordinary words.
 *
 * The screens above this one are correct and dense. Somebody who has never seen
 * a city budget reads them and learns nothing. This asks the server to say the
 * same thing the way you would say it out loud.
 *
 * The server answers with or without an API key configured — without one it
 * returns a written answer built from the same engine numbers. So this panel
 * never shows an error and never shows a spinner that goes nowhere. */
function AskPanel({ history }) {
  const QUESTIONS = [
    { id: "what_happened", label: "What just happened?" },
    { id: "money", label: "Why did my coins change?" },
    { id: "people", label: "Did people come or go?" },
    { id: "next_time", label: "What should I do differently?" },
  ];
  const [asked, setAsked] = useState(null);
  const [answer, setAnswer] = useState(null);
  const [busy, setBusy] = useState(false);
  const [typed, setTyped] = useState("");

  async function ask(questionId, label, freeText) {
    setBusy(true);
    setAsked(freeText || label);
    setAnswer(null);
    try {
      const reply = await api.explain(history, questionId, freeText);
      setAnswer(reply);
    } catch {
      setAnswer({
        answer: "That did not go through. Try one of the buttons above.",
        source: "written",
      });
    }
    setBusy(false);
  }

  return (
    <div className="fs-ask">
      <span className="panel-kicker">NOT SURE WHAT ANY OF THIS MEANS?</span>
      <p className="fs-ask-lede">Pick a question. You get a plain answer, no jargon.</p>

      <div className="fs-ask-chips">
        {QUESTIONS.map((q) => (
          <button key={q.id} className={`fs-ask-chip ${asked === q.label ? "on" : ""}`}
                  disabled={busy} onClick={() => ask(q.id, q.label, null)}>
            {q.label}
          </button>
        ))}
      </div>

      {(busy || answer) && (
        <div className="fs-ask-answer">
          <b className="fs-ask-question">{asked}</b>
          {busy
            ? <p className="fs-ask-thinking">Working it out…</p>
            : <p>{answer.answer}</p>}
          {!busy && answer?.source === "ai" && (
            <span className="fs-ask-source">
              Worded by an AI assistant. Every number in it comes from the simulation,
              not from the assistant.
            </span>
          )}
        </div>
      )}

      <form className="fs-ask-form"
            onSubmit={(e) => { e.preventDefault(); if (typed.trim()) ask(null, null, typed.trim()); }}>
        <input value={typed} onChange={(e) => setTyped(e.target.value)}
               placeholder="Or ask your own question about this run" maxLength={200} />
        <button className="secondary-button" disabled={busy || !typed.trim()}>Ask</button>
      </form>
    </div>
  );
}

/* "Was that just me?" — the honest answer, and only after the run is over.
 *
 * Shown before play it would be an answer key. Shown after a loss it does the
 * opposite: it says the loss was normal, and shows four budgets a person might
 * actually think of, two of which work. Every number here is measured by
 * `python -m engine.sweep` and guarded by a test, not asserted. */
function DifficultyPanel({ difficulty, ending }) {
  const [open, setOpen] = useState(false);
  if (!difficulty) return null;

  const ORDER = ["durable", "short-term", "foundation", "failed", "takeover"];
  const NAMES = {
    durable: "Durable Turnaround",
    "short-term": "Short-Term Win",
    foundation: "Foundation Laid",
    failed: "Failed Turnaround",
    takeover: "State Takeover",
  };
  const rows = ORDER
    .filter((key) => difficulty.odds[key] !== undefined)
    .map((key) => ({ key, pct: difficulty.odds[key] }));
  const widest = Math.max(...rows.map((r) => r.pct), 1);
  const yours = rows.find((r) => r.key === ending);

  return (
    <div className={`fs-difficulty ${open ? "open" : ""}`}>
      <button className="fs-difficulty-toggle" onClick={() => setOpen(!open)}
              aria-expanded={open}>
        <Question size={19} weight="bold" />
        <span>
          <b>Was that supposed to be this hard?</b>
          <em>{open ? "Hide the numbers" : "Yes. Here are the real numbers."}</em>
        </span>
        <CaretDown size={17} weight="bold" className="fs-difficulty-caret" />
      </button>

      {open && (
        <div className="fs-difficulty-body">
          <p className="fs-difficulty-lede">
            We played <b>{difficulty.sample} budgets at random</b> through all five years, under
            a plain year with no events. This is how they ended.
          </p>

          <ul className="fs-odds">
            {rows.map(({ key, pct }) => (
              <li key={key} className={key === ending ? "mine" : ""}>
                <span className="fs-odds-name">
                  {NAMES[key]}
                  {key === ending && <i>your result</i>}
                </span>
                <span className="fs-odds-track">
                  <span className={`fs-odds-fill tone-${key}`}
                        style={{ width: `${(pct / widest) * 100}%` }} />
                </span>
                <b className="fs-odds-pct">{pct}%</b>
              </li>
            ))}
          </ul>

          <p className="fs-difficulty-point">
            Only <b>{difficulty.odds.durable}%</b> of random budgets save the city.
            {yours && yours.key !== "durable" &&
              ` You are in the ${yours.pct}% group, which is the normal place to land on a first run.`}
            {" "}But random is not the same as thought through.
          </p>

          <span className="panel-kicker">FOUR BUDGETS A PERSON MIGHT ACTUALLY TRY</span>
          <div className="fs-refruns">
            {difficulty.runs.map((run) => (
              <div key={run.label} className={`fs-refrun ${run.ending === "durable" ? "won" : ""}`}>
                <div className="fs-refrun-head">
                  <b>{run.label}</b>
                  <span className={`fs-refrun-tag tone-${run.ending}`}>{NAMES[run.ending]}</span>
                </div>
                <div className="fs-refrun-plan">
                  {run.plan.map((coins, index) => (
                    <span key={DEPARTMENTS[index].id} title={DEPARTMENTS[index].name}>
                      <i>{SHORT_DEPT[DEPARTMENTS[index].id]}</i>
                      <b className={coins === 0 ? "zero" : ""}>{coins}</b>
                    </span>
                  ))}
                </div>
                <div className="fs-refrun-scores">
                  <span className={run.term >= difficulty.termPassMark ? "pass" : ""}>
                    Term {run.term} <em>/ {difficulty.termPassMark} to pass</em>
                  </span>
                  <span className={run.legacy >= difficulty.legacyPassMark ? "pass" : ""}>
                    Legacy {run.legacy} <em>/ {difficulty.legacyPassMark} to pass</em>
                  </span>
                </div>
              </div>
            ))}
          </div>

          <div className="fs-recipe">
            <b>Two of those four work, and they look alike.</b>
            <p>{difficulty.recipe}</p>
          </div>

          <p className="fs-note">
            Both pass marks come from playing every one of the 21,652 legal budgets: Term sits at
            the 80th percentile, Legacy just above the median. Rerun the measurement any time
            with <code>python -m engine.sweep</code>.
          </p>
        </div>
      )}
    </div>
  );
}

function VerdictCard({ kicker, title, score, good, passMark, rows }) {
  // A bare "WEAK" hides whether you missed by 0.2 or by 20. Show the bar.
  const gap = score - passMark;
  const scale = Math.max(passMark * 1.6, score * 1.15, 1);
  return (
    <div className={`fs-verdict ${good ? "good" : "weak"}`}>
      <span className="panel-kicker">{kicker}</span>
      <h3>{title}</h3>
      <strong className="fs-verdict-score"><CountUp value={score} format={(v) => v.toFixed(1)} /></strong>
      <em>
        {good ? "Strong" : "Weak"}
        <b>{gap >= 0 ? `${gap.toFixed(1)} above` : `${Math.abs(gap).toFixed(1)} short of`} the {passMark} mark</b>
      </em>
      <div className="fs-verdict-gauge">
        <div className={`fs-verdict-fill ${good ? "good" : "weak"}`}
             style={{ width: `${Math.min(100, (score / scale) * 100)}%` }} />
        <span className="fs-verdict-mark" style={{ left: `${(passMark / scale) * 100}%` }}>
          <i /><b>{passMark}</b>
        </span>
      </div>
      <dl>
        {rows.map(([label, value]) => (
          <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
        ))}
      </dl>
    </div>
  );
}

function Sparkline({ label, values, format, lowerIsBetter = false }) {
  const w = 220; const h = 60; const pad = 6;
  const min = Math.min(...values); const max = Math.max(...values);
  const span = max - min || 1;
  const points = values.map((v, i) => {
    const x = pad + (i * (w - 2 * pad)) / Math.max(1, values.length - 1);
    const y = h - pad - ((v - min) / span) * (h - 2 * pad);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");
  const rose = values[values.length - 1] >= values[0];
  const good = lowerIsBetter ? !rose : rose;
  return (
    <div className="fs-spark">
      <span>{label}</span>
      <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label}>
        <polyline className={`fs-spark-line ${good ? "good" : "bad"}`} points={points} fill="none" />
      </svg>
      <strong>{format(values[values.length - 1])}</strong>
    </div>
  );
}

/* -------------------------------------------------------------- the screen */

export default function FutureScenario() {
  const reducedMotion = usePrefersReducedMotion();
  const [setup, setSetup] = useState(null);          // /api/simulate/start
  const [deck, setDeck] = useState([]);              // /api/events
  const [phase, setPhase] = useState("briefing");    // briefing|allocate|drawing|settling|report|ended
  const [seed] = useState(newSeed);
  const [history, setHistory] = useState([]);        // submitted year inputs
  const [reports, setReports] = useState([]);
  const [final, setFinal] = useState(null);
  const [coins, setCoins] = useState(18);
  const [eligible, setEligible] = useState([]);
  const [condition, setCondition] = useState("baseline");
  const [alloc, setAlloc] = useState(DEPARTMENTS.map(() => 0));
  const [drawn, setDrawn] = useState(null);          // {id, card}
  const [hoveredDept, setHoveredDept] = useState(null);
  const [pendingChoice, setPendingChoice] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  // From Year 1 onward the whole page turns light, nav included — the city wakes up.
  useEffect(() => {
    document.body.classList.toggle("play-light", phase !== "briefing");
    document.body.classList.toggle("brief-warm", phase === "briefing");
    return () => {
      document.body.classList.remove("play-light");
      document.body.classList.remove("brief-warm");
    };
  }, [phase]);

  useEffect(() => {
    Promise.all([api.simulateStart(), api.events()])
      .then(([start, events]) => {
        setSetup(start);
        setDeck(events.deck);
        setCoins(start.startCoins);
        setEligible(start.eligibleEvents);
      })
      .catch((requestError) => setError(requestError.message));
  }, []);

  const year = history.length + 1;
  const spent = alloc.reduce((a, b) => a + b, 0);
  const remaining = coins - spent;
  const latest = reports[reports.length - 1] || null;
  const drawnCard = drawn ? deck.find((card) => card.id === drawn.id || drawn.id.startsWith("no_event") && card.id === "no_event") : null;

  const status = latest
    ? { population: latest.population, satisfaction: latest.satisfaction, debt: latest.debt, backlog: latest.backlog }
    : setup
      ? { population: setup.ledger.population, satisfaction: 52, debt: setup.ledger.debt, backlog: setup.ledger.backlog }
      : { population: 0, satisfaction: 0, debt: 0, backlog: 0 };

  function changeCoin(index, delta) {
    setNotice("");
    setAlloc((current) => {
      const next = [...current];
      const candidate = next[index] + delta;
      if (candidate < 0 || candidate > 8) return current;
      if (delta > 0 && current.reduce((a, b) => a + b, 0) >= coins) return current;
      next[index] = candidate;
      return next;
    });
  }

  function useBalancedPlan() {
    setNotice("");
    const base = Math.floor(coins / 6);
    const extra = coins % 6;
    setAlloc(DEPARTMENTS.map((_, i) => base + (i < extra ? 1 : 0)));
  }

  /** Seeded draw from the eligible pool, excluding cards already drawn. */
  function drawEvent() {
    const used = history.map((h) => h.eventId).filter(Boolean);
    const pool = eligible.filter((id) => !used.includes(id));
    const random = mulberry32(seed + year * 7919);
    return pool.length ? pool[Math.floor(random() * pool.length)] : null;
  }

  async function submitYear() {
    if (remaining !== 0 || busy) return;
    setError("");
    setNotice("");

    // Replaying the completed years gives us the server's authoritative wallet.
    // This protects an open browser session if the engine or API was restarted
    // between years, and stops a stale plan before an event is drawn.
    if (history.length > 0) {
      setBusy(true);
      try {
        const replay = await api.simulate(history);
        const expectedCoins = replay.next?.coins;
        if (Number.isInteger(expectedCoins) && expectedCoins !== coins) {
          setCoins(expectedCoins);
          setAlloc(DEPARTMENTS.map(() => 0));
          setNotice(
            `The Year ${year} wallet was updated to ${expectedCoins} coins after the city ledger ` +
            "was recalculated. Your department plan was reset so you can divide the correct amount."
          );
          return;
        }
      } catch (requestError) {
        setError(requestError.message || "The simulation service is unavailable.");
        return;
      } finally {
        setBusy(false);
      }
    }

    setPhase("drawing");
    const id = drawEvent();
    await wait(reducedMotion ? 60 : 900);
    setDrawn({ id });
    const card = deck.find((c) => c.id === id);
    if (card?.choices) setPendingChoice(card);
    // No auto-advance. The card stays up until the user has read it and clicks on.
  }

  async function runYear(eventId, eventChoice) {
    setBusy(true);
    setPhase("settling");
    const rows = [...history, { condition, allocation: alloc, eventId, eventChoice }];
    try {
      const [result] = await Promise.all([api.simulate(rows), wait(reducedMotion ? 150 : 1900)]);
      setHistory(rows);
      setReports(result.years);
      setFinal(result.final);
      if (result.next) {
        setCoins(result.next.coins);
        setEligible(result.next.eligibleEvents);
      }
      setNotice("");
      setPhase("report");
    } catch (requestError) {
      if (Number.isInteger(requestError.expectedCoins) && requestError.year === year) {
        setCoins(requestError.expectedCoins);
        setAlloc(DEPARTMENTS.map(() => 0));
        setDrawn(null);
        setError("");
        setNotice(
          `Year ${year} now has ${requestError.expectedCoins} coins. The old budget was reset ` +
          "before the year was run."
        );
      } else {
        setError(requestError.message || "The simulation service is unavailable. Start the backend with ./scripts/start-dev.sh.");
      }
      setPhase("allocate");
    } finally {
      setBusy(false);
      setPendingChoice(null);
    }
  }

  function continueFromReport() {
    setDrawn(null);
    setAlloc(DEPARTMENTS.map(() => 0));
    if (latest?.nextCoins !== undefined) setCoins(latest.nextCoins);
    setCondition("baseline");
    setNotice("");
    setPhase(final ? "ended" : "allocate");
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
  }

  function restart() {
    setPhase("briefing");
    setHistory([]);
    setReports([]);
    setFinal(null);
    setDrawn(null);
    setAlloc(DEPARTMENTS.map(() => 0));
    setCondition("baseline");
    setCoins(setup?.startCoins ?? 18);
    setEligible(setup?.eligibleEvents ?? []);
    setError("");
    setNotice("");
  }

  if (error && !setup) {
    return (
      <section className="section fs-stage">
        <div className="fs-error" role="alert">
          <strong>The simulation service is not responding.</strong>
          <p>Future Scenario reads the city's opening ledger and the event deck from the API, so the
            Flask server has to be running.</p>
          <pre>cd turnaround-mayor{"\n"}./scripts/start-dev.sh</pre>
          <p>If port 5001 is already taken by an old process:
            <code> lsof -ti:5001 | xargs kill -9</code></p>
          <p className="fs-error-detail">{error}</p>
        </div>
      </section>
    );
  }
  if (!setup) {
    return <section className="section fs-stage"><p className="fs-note">Loading the city…</p></section>;
  }

  /* ---------- briefing ---------- */
  if (phase === "briefing") {
    return (
      <section className="section fs-stage fs-briefing">
        {/* Moving backdrop. A cream scrim sits over it so the warm palette and the
            readability of every number underneath are untouched. */}
        <div className="fs-brief-bg" aria-hidden="true">
          <video
            src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260606_131516_eca35265-ea66-4fbd-8d52-22aae6e1a503.mp4"
            autoPlay={!reducedMotion}
            muted
            loop
            playsInline
            preload="metadata"
          />
          <div className="fs-brief-scrim" />
        </div>

        <div className="fs-enter">
          <p className="eyebrow">FUTURE SCENARIO · BEFORE YOU START</p>
          <h2>You just took office in Ashford.</h2>
          <p className="fs-lede">
            Ashford is a fictional city. Its model is calibrated on Scranton, Pennsylvania's public
            data and on published research. What you are about to run is a teaching scenario under
            stated assumptions — not a prediction about any real city.
          </p>
        </div>

        <div className="fs-enter" style={{ animationDelay: "100ms" }}>
          <h3 className="fs-subhead">First, the part most people never see</h3>
          <Ledger ledger={setup.ledger} />
        </div>

        <div className="fs-enter" style={{ animationDelay: "180ms" }}>
          <h3 className="fs-subhead">How a year works</h3>
          <ol className="fs-steps">
            <li><b>Choose this year's external condition.</b> You are choosing an assumption to test, not controlling the economy.</li>
            <li><b>Divide the whole budget</b> among six departments. They share one wallet.</li>
            <li><b>Pass the budget.</b> Like a real one, it cannot be taken back.</li>
            <li><b>Draw this year's event.</b> The full deck is below; you cannot pick the result.</li>
            <li><b>Read the year's report</b>, then plan the next year with a wallet that has changed.</li>
          </ol>
          <p className="fs-note fs-seed">
            Five fiscal years. <b>This run's ID is {seed}.</b> Write it down and you can replay this
            exact run later — the same budgets and conditions will give you the same five years, down
            to which event cards you draw.
          </p>
        </div>

        <div className="fs-enter" style={{ animationDelay: "260ms" }}>
          <EventDeck
            deck={deck}
            heading="Every card you might draw"
            intro="You draw one card each year, and you cannot choose which. Here they all are — every one is based on something that really happened in Scranton."
          />
        </div>

        <button className="primary-button fs-take-office fs-enter" style={{ animationDelay: "340ms" }}
                onClick={() => setPhase("allocate")}>
          Take office <ArrowRight size={18} />
        </button>
      </section>
    );
  }

  /* ---------- ending ---------- */
  if (phase === "ended" && final) {
    const style = ENDING_STYLE[final.ending];
    return (
      <section className="section fs-stage fs-light fs-ended">
        <div className={`fs-stamp ${style.tone}`}>{style.stamp}</div>
        <h2 className="fs-enter">{final.title}</h2>
        <p className="fs-lede fs-enter" style={{ animationDelay: "120ms" }}>{final.summary}</p>

        <div className="fs-enter" style={{ animationDelay: "150ms" }}>
          <AdviceCard advice={final.advice} good={final.termGood && final.legacyGood} />
        </div>
        <div className="fs-enter" style={{ animationDelay: "170ms" }}>
          <AskPanel history={history} />
        </div>

        <h3 className="fs-subhead fs-enter" style={{ animationDelay: "200ms" }}>
          What changed during your term
        </h3>
        <div className="fs-sparks fs-enter" style={{ animationDelay: "230ms" }}>
          <Sparkline label="Population" values={final.series.population} format={(v) => v.toLocaleString()} />
          <Sparkline label="Satisfaction" values={final.series.satisfaction} format={(v) => `${v} / 100`} />
          <Sparkline label="Debt" values={final.series.debt} format={money} lowerIsBetter />
          <Sparkline label="Yearly coins" values={final.series.coins} format={(v) => `${v}`} />
        </div>

        <h3 className="fs-subhead fs-enter" style={{ animationDelay: "290ms" }}>
          What you left behind
        </h3>
        <div className="fs-enter" style={{ animationDelay: "300ms" }}>
          <OutcomeQuadrant final={final} />
        </div>
        <div className="fs-verdicts fs-enter" style={{ animationDelay: "360ms" }}>
          <VerdictCard
            kicker="TERM PERFORMANCE"
            title="What your five years delivered"
            score={final.termScore}
            good={final.termGood}
            passMark={final.termPassMark}
            rows={[
              ["Resident satisfaction", `${final.termDetail.satisfaction} / 100`],
              ["Average service level", `${final.termDetail.serviceAverage} / 100`],
              ["Population change", signedPct(final.termDetail.populationChangePct)],
              ["Tax base realized", signedPct(final.termDetail.taxBaseChangePct)],
              ["Debt at Year 5", money(final.termDetail.debt)],
            ]}
          />
          <VerdictCard
            kicker="LONG-TERM LEGACY"
            title="The city you hand over"
            score={final.legacyScore}
            good={final.legacyGood}
            passMark={final.legacyPassMark}
            rows={[
              ["Education capacity", `${final.legacyDetail.educationCapacity} / 100`],
              ["Investments not yet matured", `${final.legacyDetail.pendingEducationCoins} coin-years`],
              ["Tax base still coming", signedPct(final.legacyDetail.pendingTaxBasePct)],
              ["Maintenance backlog", money(final.legacyDetail.backlog)],
              ["Fixed costs", money(final.legacyDetail.fixedCosts)],
            ]}
          />
        </div>
        <p className="fs-note fs-enter" style={{ animationDelay: "350ms", maxWidth: 760 }}>
          {final.scoreNote}
        </p>

        {final.delayedEffects.length > 0 && (
          <>
            <h3 className="fs-subhead fs-enter" style={{ animationDelay: "390ms" }}>
              Delayed effects after Year 5
            </h3>
            <ul className="fs-delayed fs-enter" style={{ animationDelay: "410ms" }}>
              {final.delayedEffects.map((item, index) => (
                <li key={`${item.source}-${index}`} style={{ animationDelay: `${index * 90}ms` }}>
                  <i aria-hidden="true" />
                  <b>{item.arrives}</b>
                  <span>{item.source}</span>
                  <em>{item.detail}</em>
                </li>
              ))}
            </ul>
          </>
        )}

        <h3 className="fs-subhead fs-enter" style={{ animationDelay: "450ms" }}>Final judgment</h3>
        <div className="fs-path fs-enter" style={{ animationDelay: "470ms" }}>
          <span className="panel-kicker">THE ASSUMPTIONS THIS RESULT DEPENDS ON</span>
          {/* A horizontal run of the five years reads as a path, which is the point:
              change the path and the city changes with it. */}
          <ol className="fs-timeline">
            {final.assumptionPath.map((step, index) => (
              <li key={step.year} style={{ animationDelay: `${index * 90}ms` }}>
                <b>Year {step.year}</b>
                <span className="fs-tl-cond">{step.condition}</span>
                <em className={step.event && !step.event.startsWith("No major")
                  ? "fs-tl-event" : "fs-tl-event quiet"}>
                  {step.event || "No major event"}
                </em>
              </li>
            ))}
          </ol>
          <p className="fs-note">
            This result holds under the conditions you selected. Change the path and the city changes
            with it — that is what makes this a scenario rather than a forecast. Seed {seed}.
          </p>
        </div>

        <div className="fs-enter" style={{ animationDelay: "500ms" }}>
          <DifficultyPanel difficulty={setup.difficulty} ending={final.ending} />
        </div>

        <div className="fs-end-actions fs-enter" style={{ animationDelay: "520ms" }}>
          <button className="primary-button" onClick={restart}><ArrowClockwise size={17} /> Run it again</button>
        </div>
      </section>
    );
  }

  /* ---------- play ---------- */
  return (
    <section className="section fs-stage fs-light">
      <header className="fs-topbar">
        <div className="fs-year-chip">
          <span>FISCAL YEAR</span>
          <strong>{phase === "report" ? latest.year : year} / {TOTAL_YEARS}</strong>
        </div>
        <div className="fs-status">
          <StatCard Icon={UsersThree} label="Population" value={status.population}
            delta={latest ? signedPct(latest.populationChangePct) : null}
            deltaGood={latest ? latest.populationChangePct >= 0 : true} />
          <StatCard Icon={Gauge} label="Satisfaction" value={status.satisfaction} format={(v) => `${v.toFixed(0)} / 100`} />
          <StatCard Icon={Scales} label="Debt" value={status.debt} format={money}
            delta={latest?.borrowed ? `+${money(latest.borrowed)} borrowed` : null} deltaGood={false} />
          <StatCard Icon={Warning} label="Backlog" value={status.backlog} format={money}
            delta={status.backlog >= 15 ? "failure at $20M" : null} deltaGood={false} />
        </div>
      </header>

      {error && <div className="fs-error" role="alert">{error}</div>}
      {notice && <div className="fs-wallet-notice" role="status">{notice}</div>}

      {phase === "report" && latest ? (
        <div className="fs-report">
          {latest.notes.length > 0 && (
            <div className="fs-news">
              <Newspaper size={20} weight="bold" />
              <div>
                <span>THE ASHFORD LEDGER · YEAR {latest.year} · {latest.conditionLabel.toUpperCase()}</span>
                {latest.notes.map((note) => <p key={note}>{note}</p>)}
              </div>
            </div>
          )}
          <CityView allocations={latest.allocations} scores={latest.scores}
                    population={latest.population} backlog={latest.backlog} />
          <p className="fs-note fs-city-caption">
            Ashford at the end of Year {latest.year}, drawn from the engine's own service scores.
          </p>
          <YearReport report={latest} backlogRule={setup.backlogRule}
                      previousCoins={reports.length > 1 ? reports[reports.length - 2].nextCoins : setup.startCoins} />
          <div className="fs-report-actions">
            <button className="primary-button" onClick={continueFromReport}>
              {final ? "See the final verdict" : `Plan Year ${year} budget`} <ArrowRight size={18} />
            </button>
          </div>
        </div>
      ) : (
        <div className="fs-allocate">
          <div className="fs-wallet-panel">
            <div className="fs-wallet-head">
              <div>
                <span className="panel-kicker">THIS YEAR'S WALLET</span>
                <h3>{coins} coins = ${coins}M</h3>
              </div>
              <div className={`fs-wallet-count ${remaining === 0 ? "ready" : ""}`}>
                <strong>{remaining}</strong>
                <small>coins remaining</small>
              </div>
            </div>
            <div className="fs-wallet-coins">
              {Array.from({ length: coins }, (_, i) => (
                <i key={i} className={i < remaining ? "on" : "spent"} />
              ))}
            </div>
            <p className="fs-note">
              Every department starts at zero. The balanced reference divides this year's{" "}
              {coins} coins as evenly as possible across all six departments. Departments never change each
              other directly — their results meet in satisfaction, population, and next year's wallet.
            </p>
            <button className="text-button" onClick={useBalancedPlan}>Use balanced plan</button>

            <BudgetDonut allocations={alloc} coins={coins}
                         hovered={hoveredDept} onHover={setHoveredDept} />
          </div>

          <div className="fs-play-column">
            <div className="fs-condition-block">
              <span className="panel-kicker">STEP 1 · THIS YEAR'S EXTERNAL CONDITION</span>
              <p className="fs-note">
                You are choosing an assumption to test. You cannot fix the regional economy — you can
                only make your city stronger inside it.
              </p>
              <div className="fs-conditions compact">
                {setup.conditions.map(({ id, label, blurb }) => (
                  <button key={id} className={`fs-condition ${condition === id ? "selected" : ""}`}
                          onClick={() => setCondition(id)}>
                    <span>{label}</span>
                    <small>{blurb}</small>
                    {condition === id && <Check size={16} weight="bold" />}
                  </button>
                ))}
              </div>
            </div>

            <span className="panel-kicker fs-step2">STEP 2 · DIVIDE THE BUDGET</span>
            <CityView allocations={alloc} population={status.population} backlog={status.backlog}
                      highlight={hoveredDept} />
            <p className="fs-note">
              Ashford reacts as you move coins. The crane and the saplings are the point: money spent
              on housing and education is visible as work under way long before it becomes a result.
            </p>
            <div className="fs-dept-list">
              {DEPARTMENTS.map((dept, index) => {
                const Icon = dept.Icon;
                const warn = dept.id === "transit" && alloc[index] <= 1 && spent > 0;
                return (
                  <div className={`fs-dept ${warn ? "warn" : ""}`} key={dept.id}
                       style={{ "--dept-accent": dept.accent }}
                       onMouseEnter={() => setHoveredDept(index)}
                       onMouseLeave={() => setHoveredDept(null)}>
                    <span className="fs-dept-icon" style={{ color: dept.accent, background: dept.tint }}>
                      <Icon size={24} weight="light" />
                    </span>
                    <div className="fs-dept-name">
                      <strong>{dept.name}</strong>
                      <small>{warn ? "Below minimum service — ridership will collapse" : dept.mechanism}</small>
                      {/* Live from the engine's own curve, so the rule is learned by playing. */}
                      {(() => {
                        const preview = setup.coinPreviews?.[dept.id]?.[alloc[index]];
                        if (!preview) return null;
                        const { delta, note } = preview;
                        return (
                          <span className={`fs-dept-effect ${delta > 0 ? "up" : delta < 0 ? "down" : ""}`}>
                            <b>{delta > 0 ? `+${delta}` : delta}</b>
                            <i>points vs. the 3-coin plan</i>
                            {note && <em>{note}</em>}
                          </span>
                        );
                      })()}
                    </div>
                    <div className="fs-dept-buttons">
                      <button onClick={() => changeCoin(index, -1)} disabled={alloc[index] === 0}
                              aria-label={`Remove one coin from ${dept.name}`}>−</button>
                      <strong>{alloc[index]}</strong>
                      <button onClick={() => changeCoin(index, 1)} disabled={alloc[index] === 8 || remaining === 0}
                              aria-label={`Add one coin to ${dept.name}`}>+</button>
                    </div>
                  </div>
                );
              })}
            </div>

            <button className="primary-button fs-submit" disabled={remaining !== 0 || busy} onClick={submitYear}>
              {remaining === 0
                ? `Pass the Year ${year} budget and draw the event`
                : `Place ${remaining} more coin${remaining === 1 ? "" : "s"}`}
              <ArrowRight size={18} />
            </button>
            <p className="fs-note fs-no-undo">Budgets are final once passed — like real ones.</p>
          </div>
        </div>
      )}

      {(phase === "drawing" || phase === "settling") && (
        <div className="fs-overlay" role="status" aria-live="polite">
          {phase === "drawing" ? (
            <div className="fs-overlay-card fs-draw-card">
              <span className="panel-kicker">
                YEAR {year} · {drawn ? "THIS YEAR'S EVENT" : "DRAWING THIS YEAR'S EVENT"}
              </span>
              <div className={`fs-card-flip ${drawn ? "revealed" : ""}`}>
                <div className="fs-card-face back"><Shuffle size={34} weight="light" /></div>
                <div className="fs-card-face front">
                  <div className="fs-card-art"><EventArt id={drawn?.id} /></div>
                  <div className="fs-card-copy">
                    <strong>{drawnCard?.title ?? "Quiet Year"}</strong>
                    <p>{drawnCard?.summary ?? "A quiet year. Nothing outside the budget changes the city."}</p>
                    {drawnCard?.impact && (
                      <p className="fs-event-impact compact">
                        <strong>What changes</strong>
                        <span>{drawnCard.impact}</span>
                      </p>
                    )}
                    {drawnCard?.real && (
                      <small>
                        <Info size={14} weight="bold" />
                        <span>
                          Based on an event that happened in Scranton.{" "}
                          {drawnCard.url && (
                            <a href={drawnCard.url} target="_blank" rel="noreferrer">Read the real example</a>
                          )}
                        </span>
                      </small>
                    )}
                  </div>
                </div>
              </div>
              {/* Nothing advances on a timer: the year runs when the user says so. */}
              {drawn && (pendingChoice ? (
                <div className="fs-card-choices">
                  <p className="fs-choice-heading">
                    <strong>You need to choose.</strong>
                    <span>{pendingChoice.choicePrompt || "Choose one option below."}</span>
                  </p>
                  {pendingChoice.choices.map((choice) => (
                    <button key={choice.id} className="secondary-button"
                            onClick={() => runYear(drawn.id, choice.id)}>
                      <strong>{choice.label}</strong>
                      <small>{choice.detail}</small>
                    </button>
                  ))}
                </div>
              ) : (
                <button className="primary-button fs-draw-continue"
                        onClick={() => runYear(drawn.id, null)}>
                  Run Year {year} <ArrowRight size={18} />
                </button>
              ))}
            </div>
          ) : (
            <div className="fs-overlay-card">
              <span className="panel-kicker">FISCAL YEAR {year} IN PROGRESS</span>
              <div className="fs-seasons">
                {["Spring", "Summer", "Fall", "Winter"].map((season, i) => (
                  <span key={season} style={{ animationDelay: `${i * 400}ms` }}>{season}</span>
                ))}
              </div>
              <div className="fs-overlay-track"><div className="fs-overlay-fill" /></div>
              <p>Crews are out, classes are in session, the ledger is filling…</p>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

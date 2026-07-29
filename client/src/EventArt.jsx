import React from "react";

/*
 * EventArt — one flat illustration per event card.
 *
 * A wall of text does not make anyone want to read the deck. Each card gets a
 * small scene that says what the card is before a single word is read, drawn in
 * the same warm palette as the briefing page. Pure SVG, no assets to load.
 */

const INK = "#321c04";
const CREAM = "#fff9f2";

const ART = {
  federal_rescue: { tint: "#e8f0e2", accent: "#4a8f5b" },
  sewer_sale: { tint: "#e4eef4", accent: "#3f7fa8" },
  back_pay: { tint: "#f4e2df", accent: "#b0452f" },
  flash_flood: { tint: "#dfeaf2", accent: "#3d7fa6" },
  fema_grant: { tint: "#f3ecdb", accent: "#c08a2a" },
  pandemic_shock: { tint: "#efe4ee", accent: "#8b5b8f" },
  credit_upgrade: { tint: "#e6f0e6", accent: "#3f8a55" },
  no_event: { tint: "#f1ece2", accent: "#9a8a6d" },
};

const LABELS = {
  federal_rescue: "A federal aid check moving toward City Hall",
  sewer_sale: "A sale offer beside the city's sewer system",
  back_pay: "A court order requiring an employee back-pay bill",
  flash_flood: "A flooded road with a stranded car and a road-closed sign",
  fema_grant: "A flood protection grant helping protect a home",
  pandemic_shock: "A health emergency closing businesses and reducing city revenue",
  credit_upgrade: "A city loan interest rate falling from 8 percent to 6.5 percent",
  no_event: "A quiet year with no major outside event",
};

function Sky({ tint }) {
  return (
    <>
      <rect width="300" height="170" fill={tint} />
      <ellipse cx="150" cy="176" rx="150" ry="26" fill="rgba(50,28,4,0.06)" />
    </>
  );
}

function scene(id, accent) {
  switch (id) {
    /* Federal aid arrives — a clearly labelled aid check moves toward City Hall. */
    case "federal_rescue":
      return (
        <>
          <g>
            <rect x="32" y="90" width="92" height="44" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <polygon points="27,90 78,60 129,90" fill={accent} />
            {[45, 64, 83, 102].map((x) => (
              <rect key={x} x={x} y="98" width="8" height="36" fill={INK} opacity="0.16" />
            ))}
            <rect x="24" y="132" width="108" height="7" fill={INK} />
            <text x="78" y="154" fill={INK} fontSize="11" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">CITY HALL</text>
          </g>
          <g className="ea-float">
            <rect x="150" y="38" width="128" height="76" rx="7" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <rect x="150" y="38" width="128" height="18" rx="7" fill={accent} />
            <text x="214" y="52" fill={CREAM} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">FEDERAL AID</text>
            <text x="164" y="91" fill={INK} fontSize="28" fontWeight="700" fontFamily="Roboto Mono, monospace">$</text>
            <rect x="198" y="72" width="62" height="6" rx="3" fill={INK} opacity="0.5" />
            <rect x="198" y="87" width="46" height="6" rx="3" fill={INK} opacity="0.26" />
          </g>
          <path d="M158 118 C148 129 137 132 124 125" stroke={accent} strokeWidth="4"
                fill="none" strokeLinecap="round" />
          <polygon points="119,120 128,121 123,130" fill={accent} />
        </>
      );

    /* The city's sewer system receives an unmistakable sale offer. */
    case "sewer_sale":
      return (
        <>
          <g>
            <ellipse cx="78" cy="63" rx="46" ry="17" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <rect x="32" y="63" width="92" height="60" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <ellipse cx="78" cy="123" rx="46" ry="17" fill={accent} opacity="0.32"
                     stroke={INK} strokeWidth="2.5" />
            <path d="M43 91 q18 -10 35 0 t35 0" fill="none" stroke={accent} strokeWidth="4" />
            <text x="78" y="151" fill={INK} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">SEWER SYSTEM</text>
          </g>
          <path d="M123 91 H164 V118 H184" fill="none" stroke={INK} strokeWidth="12"
                strokeLinecap="round" strokeLinejoin="round" />
          <path d="M123 91 H164 V118 H184" fill="none" stroke={CREAM} strokeWidth="7"
                strokeLinecap="round" strokeLinejoin="round" />
          <g className="ea-swing">
            <rect x="176" y="39" width="105" height="78" rx="7" fill={accent} stroke={INK} strokeWidth="2.5" />
            <text x="228.5" y="65" fill={CREAM} fontSize="12" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">SALE OFFER</text>
            <text x="228.5" y="98" fill={CREAM} fontSize="27" fontWeight="700"
                  textAnchor="middle" fontFamily="Roboto Mono, monospace">$</text>
          </g>
        </>
      );

    /* A court order creates an employee back-pay bill. */
    case "back_pay":
      return (
        <>
          <rect x="67" y="48" width="166" height="105" rx="7" fill={CREAM} stroke={INK} strokeWidth="2.5" />
          <text x="150" y="71" fill={accent} fontSize="11" fontWeight="700"
                textAnchor="middle" fontFamily="Inter, sans-serif">COURT ORDER</text>
          <line x1="88" y1="79" x2="212" y2="79" stroke={INK} opacity="0.18" strokeWidth="2" />
          <text x="150" y="108" fill={INK} fontSize="20" fontWeight="700"
                textAnchor="middle" fontFamily="Inter, sans-serif">BACK PAY</text>
          <text x="150" y="136" fill={accent} fontSize="22" fontWeight="700"
                textAnchor="middle" fontFamily="Roboto Mono, monospace">$ BILL</text>
          <g className="ea-gavel">
            <rect x="205" y="20" width="62" height="22" rx="6" fill={accent}
                  transform="rotate(-25 236 31)" />
            <rect x="177" y="43" width="73" height="9" rx="4.5" fill={INK}
                  transform="rotate(-25 213 48)" />
          </g>
        </>
      );

    /* Flood water closes a road and surrounds a stranded car. */
    case "flash_flood":
      return (
        <>
          <g className="ea-cloud">
            <ellipse cx="84" cy="35" rx="37" ry="20" fill="#8fa6b5" />
            <ellipse cx="116" cy="29" rx="29" ry="21" fill="#7d94a4" />
            <ellipse cx="57" cy="30" rx="23" ry="15" fill="#9db2bf" />
          </g>
          {[52, 75, 98, 121, 144].map((x, i) => (
            <line key={x} className="ea-rain" style={{ animationDelay: `${i * 0.2}s` }}
                  x1={x} y1="55" x2={x - 7} y2="82" stroke={accent} strokeWidth="3" strokeLinecap="round" />
          ))}
          <g>
            <path d="M48 107 h103 l18 25 H30 Z" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <rect x="67" y="91" width="67" height="29" rx="8" fill={accent} />
            <circle cx="61" cy="131" r="13" fill={INK} />
            <circle cx="142" cy="131" r="13" fill={INK} />
          </g>
          <g>
            <rect x="196" y="61" width="82" height="53" rx="5" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <text x="237" y="82" fill={accent} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">ROAD</text>
            <text x="237" y="101" fill={INK} fontSize="12.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">CLOSED</text>
            <rect x="234" y="114" width="6" height="33" fill={INK} />
          </g>
          <path className="ea-wave" d="M0 132 q30 -10 60 0 t60 0 t60 0 t60 0 t60 0 v40 H0 Z" fill={accent} opacity="0.72" />
          <path className="ea-wave alt" d="M0 142 q30 -9 60 0 t60 0 t60 0 t60 0 t60 0 v30 H0 Z" fill={accent} opacity="0.5" />
        </>
      );

    /* A clearly labelled flood grant protects a home. */
    case "fema_grant":
      return (
        <>
          <g className="ea-float">
            <rect x="25" y="42" width="125" height="95" rx="7" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <rect x="25" y="42" width="125" height="20" rx="7" fill={accent} />
            <text x="87.5" y="56" fill={CREAM} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">FLOOD GRANT</text>
            <text x="87.5" y="106" fill={INK} fontSize="31" fontWeight="700"
                  textAnchor="middle" fontFamily="Roboto Mono, monospace">$</text>
          </g>
          <path d="M151 91 C165 91 173 91 185 91" stroke={accent} strokeWidth="4"
                fill="none" strokeLinecap="round" />
          <polygon points="191,91 181,84 181,98" fill={accent} />
          <g>
            <path d="M234 44 L278 60 v34 c0 28 -20 45 -44 52 -24 -7 -44 -24 -44 -52 V60 Z"
                  fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <polygon points="203,104 234,79 265,104" fill={accent} />
            <rect x="211" y="104" width="46" height="31" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <path className="ea-check" d="M222 117 l9 9 l18 -23" stroke={accent} strokeWidth="5"
                  fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        </>
      );

    /* A health emergency closes businesses and pushes city revenue down. */
    case "pandemic_shock":
      return (
        <>
          <rect x="24" y="60" width="126" height="84" rx="5" fill={CREAM} stroke={INK} strokeWidth="2.5" />
          <rect x="24" y="60" width="126" height="19" fill={accent} />
          <rect x="42" y="91" width="90" height="39" rx="5" fill={CREAM} stroke={INK} strokeWidth="2.5" />
          <text x="87" y="116" fill={accent} fontSize="16" fontWeight="700"
                textAnchor="middle" fontFamily="Inter, sans-serif">CLOSED</text>
          <g className="ea-float">
            <circle cx="215" cy="61" r="34" fill={accent} />
            <rect x="207" y="39" width="16" height="44" rx="3" fill={CREAM} />
            <rect x="193" y="53" width="44" height="16" rx="3" fill={CREAM} />
          </g>
          <polyline className="ea-draw" points="174,105 201,126 224,116 270,151" stroke={accent}
                    strokeWidth="5" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          <polygon points="270,151 251,146 263,133" fill={accent} />
          <text x="223" y="101" fill={INK} fontSize="10" fontWeight="700"
                textAnchor="middle" fontFamily="Inter, sans-serif">CITY REVENUE</text>
        </>
      );

    /* Better city finances lower the interest rate on future borrowing. */
    case "credit_upgrade":
      return (
        <>
          <g>
            <polygon points="25,83 77,52 129,83" fill={accent} />
            <rect x="32" y="83" width="90" height="52" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            {[45, 65, 85, 105].map((x) => (
              <rect key={x} x={x} y="91" width="8" height="44" fill={INK} opacity="0.17" />
            ))}
            <rect x="23" y="134" width="108" height="7" fill={INK} />
            <text x="77" y="157" fill={INK} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">CITY LOAN</text>
          </g>
          <g className="ea-rise">
            <rect x="150" y="39" width="128" height="101" rx="8" fill={CREAM} stroke={INK} strokeWidth="2.5" />
            <text x="214" y="61" fill={accent} fontSize="10.5" fontWeight="700"
                  textAnchor="middle" fontFamily="Inter, sans-serif">LOWER INTEREST</text>
            <text x="214" y="102" fill={INK} fontSize="22" fontWeight="700"
                  textAnchor="middle" fontFamily="Roboto Mono, monospace">8% → 6.5%</text>
            <path d="M183 116 H246" stroke={accent} strokeWidth="5" strokeLinecap="round" />
            <polygon points="214,132 202,114 226,114" fill={accent} />
          </g>
        </>
      );

    /* A quiet year. */
    default:
      return (
        <>
          <circle className="ea-glow" cx="228" cy="48" r="26" fill={accent} opacity="0.35" />
          <circle cx="228" cy="48" r="16" fill={accent} opacity="0.6" />
          {[[54, 104, 44], [104, 88, 60], [158, 100, 48], [206, 112, 36]].map(([x, y, h]) => (
            <rect key={x} x={x} y={y} width="40" height={h} rx="4" fill={CREAM}
                  stroke={INK} strokeWidth="2.5" />
          ))}
          {[[66, 116], [116, 100], [170, 112], [218, 124]].map(([x, y]) => (
            <rect key={x} x={x} y={y} width="10" height="10" fill={INK} opacity="0.16" />
          ))}
          <rect x="34" y="148" width="232" height="8" rx="4" fill={INK} opacity="0.85" />
          <text x="150" y="35" fill={INK} fontSize="12" fontWeight="700"
                textAnchor="middle" fontFamily="Inter, sans-serif">QUIET YEAR</text>
        </>
      );
  }
}

export default function EventArt({ id }) {
  const key = id && id.startsWith("no_event") ? "no_event" : id;
  const { tint, accent } = ART[key] || ART.no_event;
  return (
    <svg className="ea" viewBox="0 0 300 170" role="img" aria-label={LABELS[key] || LABELS.no_event}>
      <title>{LABELS[key] || LABELS.no_event}</title>
      <Sky tint={tint} />
      {scene(key, accent)}
    </svg>
  );
}

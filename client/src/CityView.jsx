import React, { useEffect, useMemo, useRef, useState } from "react";

/*
 * CityView — an isometric city-builder scene that reacts to the budget.
 *
 * The point is not decoration. Reading "Transit: 1 coin" tells you nothing; watching
 * the last bus leave the street tells you everything. Each department owns visible
 * objects, and the two delayed departments own objects that show work IN PROGRESS —
 * a crane that is not a building yet, saplings that are not trees yet — so the timing
 * rules are visible before any report explains them.
 *
 * Rendering only. Every number still comes from the Python engine; this maps coins
 * (or, on the report screen, the engine's service scores) to what you see.
 *
 * Projection: a 2:1 isometric grid. A tile at (gx, gy) lands at
 *   x = OX + (gx - gy) * TW/2 ,  y = OY + (gx + gy) * TH/2
 * Everything is drawn back-to-front (ascending gx+gy) so the city occludes correctly.
 */

const TW = 52;
const TH = 26;
const UNIT = 23;
const OX = 392;
const OY = 196;

const iso = (gx, gy) => [OX + (gx - gy) * (TW / 2), OY + (gx + gy) * (TH / 2)];
const pt = ([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`;
const up = ([x, y], h) => [x, y - h];
const poly = (points) => points.map(pt).join(" ");
const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

function noise(seed) {
  const x = Math.sin(seed * 127.1) * 43758.5453;
  return x - Math.floor(x);
}

function shade(hex, factor) {
  const n = parseInt(hex.slice(1), 16);
  const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255]
    .map((v) => clamp(Math.round(v * factor), 0, 255));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

const wall = (p0, p1, height, u, v) =>
  [p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u - height * v];

/** A flat iso quad on the ground — lots, pavement, road, water. */
function Tile({ gx, gy, w, d, fill, opacity = 1, className }) {
  return (
    <polygon className={className} opacity={opacity} fill={fill}
             points={poly([iso(gx, gy), iso(gx + w, gy), iso(gx + w, gy + d), iso(gx, gy + d)])} />
  );
}

/** Pavement with a raised kerb along its outer edges. */
function Pavement({ gx, gy, w, d }) {
  const A = iso(gx, gy); const B = iso(gx + w, gy);
  const C = iso(gx + w, gy + d); const D = iso(gx, gy + d);
  const k = 3.5;
  return (
    <g>
      <polygon fill="#8e9186"
               points={poly([[D[0], D[1] + k], [C[0], C[1] + k], [C[0], C[1]], [D[0], D[1]]])} />
      <polygon fill="#7e8177"
               points={poly([[C[0], C[1] + k], [B[0], B[1] + k], [B[0], B[1]], [C[0], C[1]]])} />
      <polygon fill="#d9d6cb" points={poly([A, B, C, D])} />
      <polygon fill="#cbc8bd" opacity="0.55"
               points={poly([iso(gx + 0.16, gy + 0.16), iso(gx + w - 0.16, gy + 0.16),
                             iso(gx + w - 0.16, gy + d - 0.16), iso(gx + 0.16, gy + d - 0.16)])} />
    </g>
  );
}

function windowsOn(p0, p1, H, rows, cols, litFrom, lit, glow, dim, keyBase) {
  const cells = [];
  let index = litFrom;
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const on = index < lit;
      index += 1;
      const u0 = 0.1 + (c * 0.8) / cols;
      const u1 = u0 + (0.8 / cols) * 0.58;
      const v1 = 0.88 - (r * 0.76) / rows;
      const v0 = v1 - (0.76 / rows) * 0.6;
      const f = (u, v) => wall(p0, p1, H, u, v);
      const px = (u1 - u0) * 0.18; const pv = (v1 - v0) * 0.16;
      cells.push(
        <g key={`${keyBase}-${r}-${c}`} opacity={dim}>
          <polygon points={poly([f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)])} fill="rgba(44,52,62,0.6)" />
          <polygon className={`cv-window ${on ? "on" : ""}`} fill={on ? glow : "#8fb6cf"}
                   points={poly([f(u0 + px, v0 + pv), f(u1 - px, v0 + pv),
                                 f(u1 - px, v1 - pv), f(u0 + px, v1 - pv)])} />
          <polygon fill="rgba(255,255,255,0.5)"
                   points={poly([f(u0 - px * 0.5, v0 - pv * 0.6), f(u1 + px * 0.5, v0 - pv * 0.6),
                                 f(u1 + px * 0.5, v0), f(u0 - px * 0.5, v0)])} />
        </g>,
      );
    }
  }
  return cells;
}

/** Flat-roofed block: parapet, occlusion band, framed windows, optional rooftop kit. */
function Block({ gx, gy, w, d, h, color, roof, rows = 2, cols = 4, lit = 0,
                 glow = "#ffd98a", door = false, rooftop = false, awning, sign, className = "" }) {
  const A = iso(gx, gy); const B = iso(gx + w, gy);
  const C = iso(gx + w, gy + d); const D = iso(gx, gy + d);
  const H = h * UNIT;
  const At = up(A, H); const Bt = up(B, H); const Ct = up(C, H); const Dt = up(D, H);
  const roofColor = roof || shade(color, 1.15);
  return (
    <g className={className}>
      <polygon className="cv-shadow" points={poly([A, B, [C[0] + 18, C[1] + 8], [D[0] + 18, D[1] + 8]])} />
      <polygon className="cv-face" points={poly([D, C, Ct, Dt])} fill={shade(color, 0.84)} />
      <polygon points={poly([D, C, wall(D, C, H, 1, 0.12), wall(D, C, H, 0, 0.12)])} fill="rgba(24,34,24,0.17)" />
      <polygon className="cv-face" points={poly([C, B, Bt, Ct])} fill={shade(color, 0.63)} />
      <polygon points={poly([C, B, wall(C, B, H, 1, 0.12), wall(C, B, H, 0, 0.12)])} fill="rgba(24,34,24,0.22)" />
      <polygon points={poly([D, C, Ct, Dt])} fill="url(#cv-dark)" />
      <polygon points={poly([C, B, Bt, Ct])} fill="url(#cv-dark)" />
      {windowsOn(D, C, H, rows, cols, 0, lit, glow, 1, `${gx}l`)}
      {windowsOn(C, B, H, rows, Math.max(2, Math.round(cols * 0.7)), rows * cols, lit, glow, 0.85, `${gx}r`)}
      {door && (
        <>
          <polygon points={poly([wall(D, C, H, 0.42, 0), wall(D, C, H, 0.6, 0),
                                 wall(D, C, H, 0.6, 0.3), wall(D, C, H, 0.42, 0.3)])} fill={shade(color, 0.4)} />
          <polygon points={poly([wall(D, C, H, 0.44, 0), wall(D, C, H, 0.58, 0),
                                 wall(D, C, H, 0.58, 0.27), wall(D, C, H, 0.44, 0.27)])} fill="#7a5334" />
        </>
      )}
      {awning && (
        <polygon fill={awning}
                 points={poly([wall(D, C, H, 0.22, 0.34), wall(D, C, H, 0.78, 0.34),
                               [wall(D, C, H, 0.78, 0.27)[0] + 11, wall(D, C, H, 0.78, 0.27)[1] + 6],
                               [wall(D, C, H, 0.22, 0.27)[0] + 11, wall(D, C, H, 0.22, 0.27)[1] + 6]])} />
      )}
      {sign && (
        <>
          <polygon fill={sign}
                   points={poly([wall(D, C, H, 0.18, 0.56), wall(D, C, H, 0.82, 0.56),
                                 wall(D, C, H, 0.82, 0.74), wall(D, C, H, 0.18, 0.74)])} />
          {[0.28, 0.42, 0.56, 0.7].map((u) => (
            <polygon key={u} fill="rgba(255,255,255,0.75)"
                     points={poly([wall(D, C, H, u, 0.61), wall(D, C, H, u + 0.06, 0.61),
                                   wall(D, C, H, u + 0.06, 0.69), wall(D, C, H, u, 0.69)])} />
          ))}
        </>
      )}
      <polygon className="cv-face" points={poly([At, Bt, Ct, Dt])} fill={roofColor} />
      <polygon points={poly([At, Bt, Ct, Dt])} fill="url(#cv-lit)" />
      <polygon points={poly([Dt, Ct, up(Ct, 5), up(Dt, 5)])} fill={shade(color, 1.0)} />
      <polygon points={poly([Ct, Bt, up(Bt, 5), up(Ct, 5)])} fill={shade(color, 0.84)} />
      <polygon points={poly([up(At, 5), up(Bt, 5), up(Ct, 5), up(Dt, 5)])} fill={shade(roofColor, 1.07)} />
      {rooftop && [0.34, 0.66].map((u, i) => {
        const b = [up(Dt, 5)[0] + (up(Ct, 5)[0] - up(Dt, 5)[0]) * u + 12,
                   up(Dt, 5)[1] + (up(Ct, 5)[1] - up(Dt, 5)[1]) * u - 8];
        return (
          <g key={i}>
            <polygon points={poly([b, [b[0] + 12, b[1] + 6], [b[0] + 12, b[1] - 3], [b[0], b[1] - 9]])} fill="#c2c7bf" />
            <polygon points={poly([b, [b[0] - 12, b[1] + 6], [b[0] - 12, b[1] - 3], [b[0], b[1] - 9]])} fill="#a3a89f" />
            <ellipse cx={b[0]} cy={b[1] - 6} rx="5" ry="2.6" fill="#8d928a" />
          </g>
        );
      })}
    </g>
  );
}

/** A house with a pitched roof — the shape that makes a scene read as a town. */
const lerpP = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

function House({ gx, gy, w, d, h, color, roof, rise = 20, lit = 0, chimney = false, solar = false }) {
  const A = iso(gx, gy); const B = iso(gx + w, gy);
  const C = iso(gx + w, gy + d); const D = iso(gx, gy + d);
  const H = h * UNIT;
  const At = up(A, H); const Bt = up(B, H); const Ct = up(C, H); const Dt = up(D, H);
  const r1 = up(mid(At, Dt), rise);
  const r2 = up(mid(Bt, Ct), rise);
  return (
    <g>
      <polygon className="cv-shadow" points={poly([A, B, [C[0] + 15, C[1] + 7], [D[0] + 15, D[1] + 7]])} />
      <polygon className="cv-face" points={poly([D, C, Ct, Dt])} fill={shade(color, 0.86)} />
      <polygon className="cv-face" points={poly([C, B, Bt, Ct])} fill={shade(color, 0.64)} />
      {windowsOn(D, C, H, 1, 2, 0, lit, "#ffd98a", 1, `h${gx}`)}
      <polygon points={poly([wall(D, C, H, 0.44, 0), wall(D, C, H, 0.6, 0),
                             wall(D, C, H, 0.6, 0.36), wall(D, C, H, 0.44, 0.36)])} fill="#7a5334" />
      {/* gables */}
      <polygon points={poly([Dt, At, r1])} fill={shade(color, 0.92)} />
      <polygon points={poly([Ct, Bt, r2])} fill={shade(color, 0.7)} />
      {/* slopes */}
      <polygon points={poly([Dt, Ct, r2, r1])} fill={shade(roof, 0.95)} />
      <polygon points={poly([At, Bt, r2, r1])} fill={roof} />
      <polygon points={poly([At, Bt, r2, r1])} fill="url(#cv-lit)" />
      {solar && [0.24, 0.5, 0.76].map((u) => {
        const a = [At[0] + (Bt[0] - At[0]) * (u - 0.09), At[1] + (Bt[1] - At[1]) * (u - 0.09)];
        const b = [At[0] + (Bt[0] - At[0]) * (u + 0.09), At[1] + (Bt[1] - At[1]) * (u + 0.09)];
        const a2 = [r1[0] + (r2[0] - r1[0]) * (u - 0.09), r1[1] + (r2[1] - r1[1]) * (u - 0.09)];
        const b2 = [r1[0] + (r2[0] - r1[0]) * (u + 0.09), r1[1] + (r2[1] - r1[1]) * (u + 0.09)];
        return <polygon key={u} points={poly([lerpP(a, a2, 0.18), lerpP(b, b2, 0.18),
                                              lerpP(b, b2, 0.78), lerpP(a, a2, 0.78)])}
                        fill="#2f4b6e" stroke="#8fa8c4" strokeWidth="0.8" />;
      })}
      <polygon points={poly([r1, r2, [r2[0], r2[1] + 3], [r1[0], r1[1] + 3]])} fill={shade(roof, 0.78)} />
      {chimney && (() => {
        const cx = r1[0] + (r2[0] - r1[0]) * 0.72;
        const cy = r1[1] + (r2[1] - r1[1]) * 0.72 - 16;
        return (
          <>
            <rect x={cx - 3} y={cy} width="7" height="17" fill="#9c6a55" />
            <rect x={cx - 4} y={cy - 3} width="9" height="4" fill="#b07e66" />
            {[0, 1, 2].map((k) => (
              <circle key={k} className="cv-smoke" cx={cx} cy={cy - 6} r={3 + k}
                      style={{ animationDelay: `${k * 1.3}s` }} />
            ))}
          </>
        );
      })()}
    </g>
  );
}

function Tree({ gx, gy, scale = 1, healthy = true, sapling = false, pine = false }) {
  const [x, y] = iso(gx, gy);
  const s = sapling ? 0.32 : scale;
  return (
    <g className={`cv-tree ${healthy ? "" : "wilted"} ${sapling ? "cv-sapling" : ""}`}
       transform={`translate(${x} ${y}) scale(${s})`}>
      <ellipse cx="8" cy="2" rx="15" ry="5" className="cv-shadow" />
      <path d="M-2.5 2 L-1.6 -15 L1.6 -15 L2.5 2 Z" className="cv-trunk" />
      <g className="cv-canopy" style={{ animationDelay: `${-(gx + gy) * 0.4}s` }}>
      {pine ? (
        <>
          <polygon points="0,-46 -13,-16 13,-16" className="cv-leaf-dark" />
          <polygon points="0,-38 -11,-14 11,-14" className="cv-leaf-mid" />
          <polygon points="0,-30 -9,-11 9,-11" className="cv-leaf" />
        </>
      ) : (
        <>
          <ellipse cx="1" cy="-25" rx="16" ry="13" className="cv-leaf-dark" />
          <ellipse cx="-5" cy="-30" rx="12" ry="10" className="cv-leaf" />
          <ellipse cx="6" cy="-23" rx="11" ry="9" className="cv-leaf-mid" />
          <ellipse cx="-1" cy="-35" rx="7" ry="6" className="cv-leaf" />
        </>
      )}
      </g>
    </g>
  );
}

function Hedge({ gx, gy, len, vertical }) {
  const A = iso(gx, gy);
  const B = vertical ? iso(gx, gy + len) : iso(gx + len, gy);
  return (
    <g>
      <polygon fill="#4f8f3f" points={poly([A, B, up(B, 11), up(A, 11)])} />
      <polygon fill="#67a851" points={poly([up(A, 11), up(B, 11), up(B, 14), up(A, 14)])} />
    </g>
  );
}

function Flowers({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="0" cy="0" rx="15" ry="7" fill="#6e4a2e" />
      {[[-8, -2], [-2, -4], [5, -2], [10, 0], [1, 1], [-5, 2]].map(([dx, dy], i) => (
        <circle key={i} cx={dx} cy={dy - 3} r="2.6"
                fill={["#e8556d", "#f2c14e", "#e07ab8", "#f27d4a"][i % 4]} />
      ))}
    </g>
  );
}

function Lamp({ gx, gy, dark = false }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="3" cy="1" rx="6" ry="2.6" className="cv-shadow" />
      <rect x="-1.4" y="-38" width="2.8" height="39" fill={dark ? "#6d726d" : "#7f857f"} />
      <path d="M0 -38 q0 -8 10 -8" stroke={dark ? "#6d726d" : "#7f857f"} strokeWidth="2.8" fill="none" />
      <ellipse cx="11" cy="-44" rx="5.4" ry="3.8" fill={dark ? "#9aa09a" : "#fff3c8"} />
      {!dark && <ellipse className="cv-lamp-glow" cx="11" cy="-44" rx="11" ry="7.5" fill="#fff3c8" />}
    </g>
  );
}

/** A repaving crew: what funded Public Works actually looks like on the street. */
function RoadCrew({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="16" cy="6" rx="34" ry="9" className="cv-shadow" />
      <rect x="-14" y="-26" width="44" height="20" rx="4" fill="#e8a72c" />
      <rect x="-14" y="-26" width="44" height="6" rx="3" fill="#f2c05a" />
      <rect x="30" y="-19" width="20" height="13" rx="3" fill="#d2941f" />
      <rect x="34" y="-16" width="11" height="7" fill="rgba(214,240,255,0.85)" />
      <ellipse cx="0" cy="-4" rx="7" ry="4.5" className="cv-wheel" />
      <ellipse cx="26" cy="-4" rx="7" ry="4.5" className="cv-wheel" />
      <ellipse cx="44" cy="-4" rx="6" ry="4" className="cv-wheel" />
      {[56, 70, 84].map((cx) => (
        <g key={cx}>
          <ellipse cx={cx} cy="4" rx="8" ry="3" fill="rgba(50,40,20,0.25)" />
          <polygon points={`${cx - 6},2 ${cx + 6},2 ${cx + 2},-16 ${cx - 2},-16`} fill="#e8622c" />
          <rect x={cx - 4} y="-11" width="8" height="3.5" fill="#fff" />
        </g>
      ))}
    </g>
  );
}

function Hydrant({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="2" cy="1" rx="5" ry="2" className="cv-shadow" />
      <rect x="-3" y="-11" width="6" height="11" rx="2" fill="#d84a3c" />
      <rect x="-5" y="-8" width="10" height="2.4" fill="#b93b2f" />
      <circle cx="0" cy="-12" r="3" fill="#e4594a" />
    </g>
  );
}

function Bin({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="2" cy="1" rx="6" ry="2.4" className="cv-shadow" />
      <polygon points="-5,-1 5,-1 4,-13 -4,-13" fill="#4d7a63" />
      <ellipse cx="0" cy="-13" rx="4.4" ry="2" fill="#3d6350" />
    </g>
  );
}

function Bench({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx="5" cy="2" rx="13" ry="4" className="cv-shadow" />
      <polygon points="-9,-2 7,-6 7,-10 -9,-6" fill="#a9773f" />
      <polygon points="-9,-6 7,-10 7,-17 -9,-13" fill="#c08c4d" />
    </g>
  );
}

function StopSign({ gx, gy }) {
  const [x, y] = iso(gx, gy);
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-1.2" y="-26" width="2.4" height="27" fill="#8b8f8a" />
      <circle cx="0" cy="-30" r="7" fill="#d64535" />
      <rect x="-4.4" y="-31.4" width="8.8" height="2.6" fill="#fff" />
    </g>
  );
}

function ParkedCar({ gx, gy, color }) {
  const [x, y] = iso(gx, gy);
  const w = 40; const h = 17;
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cx={w / 2} cy="5" rx={w / 1.7} ry="5" className="cv-shadow" />
      <polygon points={poly([[0, 0], [w, -w * 0.24], [w, -w * 0.24 - h], [0, -h]])} fill={shade(color, 0.75)} />
      <polygon points={poly([[0, -h], [w, -w * 0.24 - h], [w * 0.86, -w * 0.24 - h - 5], [w * 0.14, -h - 5]])}
               fill={shade(color, 1.12)} />
      <polygon points={poly([[w * 0.14, -h + 1], [w * 0.46, -w * 0.1 - h + 1],
                             [w * 0.46, -w * 0.1 - h + 6], [w * 0.14, -h + 6]])} fill="rgba(214,240,255,0.9)" />
      <ellipse cx={w * 0.2} cy={-w * 0.04} rx="3.6" ry="2.3" className="cv-wheel" />
      <ellipse cx={w * 0.8} cy={-w * 0.19} rx="3.6" ry="2.3" className="cv-wheel" />
    </g>
  );
}

function Vehicle({ color, roofColor, length = 34, duration, delay, reverse, siren }) {
  const w = length; const h = w * 0.44;
  return (
    <g className="cv-vehicle" style={{ animationDuration: `${duration}s`, animationDelay: `${delay}s` }}>
      <g transform={reverse ? "scale(-1 1)" : undefined}>
        <ellipse cx={w / 2} cy="7" rx={w / 1.6} ry="6" className="cv-shadow" />
        <polygon points={poly([[0, 0], [w, -w * 0.24], [w, -w * 0.24 - h], [0, -h]])} fill={shade(color, 0.74)} />
        <polygon points={poly([[0, -h], [w, -w * 0.24 - h], [w * 0.88, -w * 0.24 - h - 6], [w * 0.12, -h - 6]])}
                 fill={roofColor || shade(color, 1.12)} />
        <polygon points={poly([[w * 0.1, -h + 2], [w * 0.44, -w * 0.1 - h + 2],
                               [w * 0.44, -w * 0.1 - h + 9], [w * 0.1, -h + 9]])} fill="rgba(214,240,255,0.9)" />
        <polygon points={poly([[w * 0.52, -w * 0.12 - h + 2], [w * 0.88, -w * 0.22 - h + 2],
                               [w * 0.88, -w * 0.22 - h + 9], [w * 0.52, -w * 0.12 - h + 9]])}
                 fill="rgba(214,240,255,0.72)" />
        <ellipse cx={w * 0.2} cy={-w * 0.04} rx="4.2" ry="2.7" className="cv-wheel" />
        <ellipse cx={w * 0.82} cy={-w * 0.2} rx="4.2" ry="2.7" className="cv-wheel" />
        {siren && (
          <>
            <rect className="cv-siren-a" x={w * 0.4} y={-w * 0.1 - h - 10} width="5" height="4" rx="1" />
            <rect className="cv-siren-b" x={w * 0.47} y={-w * 0.115 - h - 10} width="5" height="4" rx="1" />
          </>
        )}
      </g>
    </g>
  );
}

/* Neighbourhood context: not controlled by any department. */
const SHOPS = [
  { gx: 3.5, w: 1.2, d: 1.1, h: 1.5, color: "#e9d3a8", roof: "#b5603f", awning: "#d8574f", sign: "#3f6fa8" },
  { gx: 4.9, w: 1.1, d: 1.1, h: 1.3, color: "#cfe0d4", roof: "#5c7f6b", awning: "#4f9a7a", sign: "#c9803a" },
];
const HOUSES = [
  { gx: 8.6, gy: 7.2, w: 1.2, d: 1.1, h: 1.0, color: "#f0dcc0", roof: "#b6604c", chimney: true, solar: true },
  { gx: 10.1, gy: 7.2, w: 1.1, d: 1.1, h: 1.0, color: "#d7e3d2", roof: "#6d8a72" },
  { gx: 11.5, gy: 7.2, w: 1.2, d: 1.1, h: 1.1, color: "#ecd9b6", roof: "#a3745a", chimney: true, solar: true },
  { gx: 9.3, gy: 8.9, w: 1.1, d: 1.1, h: 1.0, color: "#e6d5dd", roof: "#8b6b86" },
  { gx: 10.8, gy: 8.9, w: 1.2, d: 1.1, h: 1.0, color: "#dfe0cc", roof: "#8a8a5e", chimney: true, solar: true },
];

const VIEW_DEPARTMENTS = [
  {
    name: "Public Safety",
    color: "#e05a4a",
    visible: "patrol cars, streetlights, and graffiti",
    describe: (coins) => (coins === 0 ? "No patrols and fewer working streetlights."
      : coins <= 2 ? "Limited coverage is visible on the streets."
        : coins === 3 ? "Current patrol and streetlight coverage."
          : "More patrols and working streetlights appear."),
  },
  {
    name: "Transit",
    color: "#2f96d4",
    visible: "buses and the bus shelter",
    describe: (coins) => (coins <= 1 ? "Bus service falls below a usable level."
      : coins <= 3 ? "A limited bus network remains in service."
        : "More buses arrive and service becomes easier to see."),
  },
  {
    name: "Public Works",
    color: "#d9922a",
    visible: "potholes, paving, and repair crews",
    describe: (coins) => (coins === 0 ? "Potholes spread and repair work stops."
      : coins <= 2 ? "Maintenance falls behind."
        : coins === 3 ? "Road conditions stay near the starting level."
          : "Fresh paving and repair crews appear."),
  },
  {
    name: "Parks & Recreation",
    color: "#4f9c46",
    visible: "trees, benches, visitors, and the pond",
    describe: (coins) => (coins === 0 ? "The park loses upkeep and activity."
      : coins <= 2 ? "Only basic park upkeep continues."
        : coins === 3 ? "The park stays near its current condition."
          : "More trees, benches, and visitors appear."),
  },
  {
    name: "Housing & Social Services",
    color: "#9a55b8",
    visible: "occupied homes and construction",
    describe: (coins) => (coins === 0 ? "Vacant and boarded properties remain."
      : coins <= 3 ? "Housing projects move slowly."
        : "Construction starts now; the full benefit arrives later."),
  },
  {
    name: "Education",
    color: "#5566d8",
    visible: "school activity and young trees",
    describe: (coins) => (coins === 0 ? "School programs are cut."
      : coins <= 3 ? "Programs remain close to the starting level."
        : "Programs expand now; larger benefits begin in Year 3."),
  },
];

export default function CityView({ allocations, scores, population, backlog = 0, highlight }) {
  const [pulse, setPulse] = useState(null);
  const previous = useRef(allocations);

  useEffect(() => {
    const changed = allocations.findIndex((value, index) => value !== previous.current[index]);
    previous.current = allocations;
    if (changed === -1) return undefined;
    setPulse(changed);
    return undefined;
  }, [allocations]);

  const active = highlight ?? pulse;
  const hasActive = active !== null && active !== undefined;
  const [safety, transit, works, parks, housing, education] = allocations;
  const spentCoins = allocations.reduce((sum, value) => sum + value, 0);
  const activeDepartment = hasActive ? VIEW_DEPARTMENTS[active] : null;

  const level = useMemo(() => {
    const from = (index, id) => (scores ? (scores[id] - 52) / 8 : allocations[index] - 3);
    return {
      safety: from(0, "safety"), transit: from(1, "transit"), works: from(2, "works"),
      parks: from(3, "parks"), housing: from(4, "housing"), education: from(5, "education"),
    };
  }, [allocations, scores]);

  // Every department has to read across the WHOLE 0-8 range, including a user
  // who dumps every coin into one department and starves the other five.
  const busCount = transit <= 1 ? 0 : clamp(Math.round(transit - 1), 1, 6);
  const potholes = clamp(Math.round((3 - works) * 2.6 + backlog / 6), 0, 12);
  const roadWorn = clamp(-level.works / 3, 0, 1);
  const roadCrew = works >= 5;                     // funded works = visible repaving
  const freshPaving = clamp(works - 4, 0, 4);      // patches of new asphalt
  const treeCount = clamp(parks + 4, 2, 14);
  const parksHealthy = level.parks >= 0;
  const parkBare = parks === 0;                    // bare dirt when nothing is spent
  const patrols = clamp(Math.round(safety / 1.8), 0, 4);
  const graffiti = clamp(3 - safety, 0, 3);
  const towerFloors = clamp(2.6 + level.housing * 0.8, 1.4, 8);
  const craneVisible = housing > 3;
  const craneScale = clamp((housing - 3) / 5, 0, 1);
  const housingBoarded = housing === 0;            // boarded windows at zero
  const schoolLit = clamp(education * 3, 0, 24);
  const schoolClosed = education === 0;
  const saplings = clamp(education - 3, 0, 5);
  const crowd = clamp(Math.round(population ? population / 9500 : 8), 4, 13);
  const lamps = clamp(Math.round(1 + safety * 0.85), 1, 8);
  const lampsDark = safety <= 1;                   // unlit street when starved
  const benches = clamp(parks - 1, 0, 5);

  const cls = (index, extra = "") => `cv-zone ${extra} ${active === index ? "pulse" : ""}`;

  return (
    <div className={`cv-wrap ${hasActive ? "is-focused" : ""}`}>
      <div className="cv-stagebar">
        <div className="cv-stagebar-title">
          <span className="cv-live-dot" />
          <div>
            <small>{scores ? "YEAR-END CITY VIEW" : "LIVE BUDGET PREVIEW"}</small>
            <strong>Ashford changes as you move each coin</strong>
          </div>
        </div>
        <div className="cv-stagebar-budget">
          <strong>{spentCoins}</strong>
          <span>coins assigned</span>
        </div>
      </div>

      <div className="cv-canvas">
      <svg viewBox="54 110 772 448"
           className={`cv-svg ${hasActive ? "has-focus" : ""}`} role="img"
           aria-label="An isometric view of Ashford that changes with your budget">
        <defs>
          <linearGradient id="cv-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#b9ddeb" />
            <stop offset="58%" stopColor="#d8ecef" />
            <stop offset="100%" stopColor="#edf4eb" />
          </linearGradient>
          <radialGradient id="cv-sun" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0%" stopColor="#fffbe8" stopOpacity="0.9" />
            <stop offset="60%" stopColor="#fff4cf" stopOpacity="0.25" />
            <stop offset="100%" stopColor="#fff4cf" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="cv-grass" x1="0.1" y1="0" x2="0.6" y2="1">
            <stop offset="0%" stopColor="#95d073" />
            <stop offset="100%" stopColor="#6faf56" />
          </linearGradient>
          <linearGradient id="cv-lit" x1="0" y1="0" x2="0.25" y2="1">
            <stop offset="0%" stopColor="#fff" stopOpacity="0.26" />
            <stop offset="100%" stopColor="#fff" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="cv-dark" x1="0" y1="0" x2="0.2" y2="1">
            <stop offset="0%" stopColor="#0d1a12" stopOpacity="0" />
            <stop offset="100%" stopColor="#0d1a12" stopOpacity="0.22" />
          </linearGradient>
          <linearGradient id="cv-haze" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#d8ecef" stopOpacity="0.96" />
            <stop offset="100%" stopColor="#d8ecef" stopOpacity="0.34" />
          </linearGradient>
          <linearGradient id="cv-water" x1="0" y1="0" x2="0.5" y2="1">
            <stop offset="0%" stopColor="#79c8ea" />
            <stop offset="100%" stopColor="#4f9dc6" />
          </linearGradient>
          <filter id="cv-island-shadow" x="-30%" y="-80%" width="160%" height="260%">
            <feGaussianBlur stdDeviation="16" />
          </filter>
        </defs>

        <rect width="1000" height="660" fill="url(#cv-sky)" />
        <circle cx="762" cy="150" r="96" fill="url(#cv-sun)" />
        <g className="cv-clouds">
          <g className="cv-cloud" style={{ animationDuration: "70s" }}>
            <ellipse cx="150" cy="132" rx="38" ry="14" /><ellipse cx="176" cy="125" rx="27" ry="18" />
            <ellipse cx="124" cy="127" rx="21" ry="12" />
          </g>
          <g className="cv-cloud" style={{ animationDuration: "96s", animationDelay: "-44s" }}>
            <ellipse cx="540" cy="112" rx="29" ry="11" /><ellipse cx="562" cy="107" rx="20" ry="13" />
          </g>
        </g>

        {/* ---------- downtown on the horizon, hazed back into the sky ---------- */}
        <g className="cv-far">
          {Array.from({ length: 22 }, (_, i) => {
            const gx = -3 + i * 0.95;
            const base = iso(gx, -5.2);
            const h = (34 + noise(i + 300) * 96) * (i % 5 === 0 ? 1.25 : 1);
            const w = 26 + noise(i + 320) * 16;
            return (
              <g key={i}>
                <rect x={base[0] - w / 2} y={base[1] - h} width={w} height={h}
                      fill="#8ba6b8" rx="1.5" />
                <rect x={base[0] - w / 2} y={base[1] - h} width={w * 0.42} height={h}
                      fill="#7c98ac" />
                {Array.from({ length: Math.floor(h / 16) }, (_, r) => (
                  <rect key={r} x={base[0] - w / 2 + 4} y={base[1] - h + 8 + r * 16}
                        width={w - 8} height="5" fill="#a8c0cf" opacity="0.55" />
                ))}
              </g>
            );
          })}
          <rect x="0" y="90" width="1000" height="150" fill="url(#cv-haze)" />
        </g>

        {/* ================= ground ================= */}
        <ellipse cx="435" cy="510" rx="330" ry="48" fill="rgba(35,55,42,0.22)"
                 filter="url(#cv-island-shadow)" />
        <Tile gx={-1.4} gy={-1.4} w={16} d={12.4} fill="url(#cv-grass)" />
        <polygon fill="#4e8c3d" opacity="0.4"
                 points={poly([iso(-1.4, 11), iso(14.6, 11),
                               [iso(14.6, 11)[0], iso(14.6, 11)[1] + 10], [iso(-1.4, 11)[0], iso(-1.4, 11)[1] + 10]])} />

        {/* ================= north blocks ================= */}
        <Pavement gx={-1.2} gy={-1.2} w={7.0} d={5.4} />
        <Pavement gx={7.6} gy={-1.2} w={7.0} d={5.4} />
        <Tile gx={-0.7} gy={-0.7} w={6.0} d={4.4} fill="#8ac96a" />
        <Tile gx={8.1} gy={-0.7} w={6.0} d={4.4} fill="#8ac96a" />

        {/* --- Education --- */}
        <g className={cls(5)}>
          <Block gx={-0.4} gy={-0.4} w={2.6} d={1.6} h={2.1} color="#e9caa0" roof="#c4685a"
                 rows={2} cols={5} lit={schoolLit} door rooftop awning="#8d99e8" />
          {(() => {
            const p = up(iso(-0.2, -0.25), 2.1 * UNIT + 5);
            return (
              <g transform={`translate(${p[0]} ${p[1]})`}>
                <line x1="0" y1="0" x2="0" y2="-34" className="cv-pole" />
                <path d="M1 -33 L25 -27 L1 -22 Z" className="cv-flag" fill="#6f80ee" />
              </g>
            );
          })()}
          <Hedge gx={-0.5} gy={1.35} len={2.8} />
          {schoolClosed && (
            <text x={iso(-0.3, 2.15)[0]} y={iso(-0.3, 2.15)[1]} className="cv-tag warn">
              programs cut · school dark
            </text>
          )}
          {Array.from({ length: saplings }, (_, i) => (
            <Tree key={i} gx={0.1 + i * 0.55} gy={1.75} sapling />
          ))}
          {saplings > 0 && (
            <text x={iso(-0.1, 2.75)[0]} y={iso(-0.1, 2.75)[1]} className="cv-tag">
              planted · matures Year 3
            </text>
          )}
          <Flowers gx={2.9} gy={0.6} />
        </g>

        {/* --- neighbourhood shops --- */}
        {SHOPS.map((s, i) => (
          <Block key={i} gx={s.gx} gy={-0.2} w={s.w} d={s.d} h={s.h} color={s.color} roof={s.roof}
                 rows={1} cols={2} lit={2} door awning={s.awning} sign={s.sign} />
        ))}
        <Bin gx={4.5} gy={1.2} />

        {/* --- Housing --- */}
        <g className={cls(4)}>
          <Block gx={8.4} gy={-0.4} w={1.5} d={1.4} h={towerFloors} color="#cfa2e2" roof="#7f5397"
                 rows={Math.round(towerFloors) + 1} cols={4}
                 lit={clamp(Math.round(6 + level.housing * 4), 0, 44)} rooftop />
          {housingBoarded && (() => {
            const D = iso(8.4, 1.0); const C = iso(9.9, 1.0); const H = towerFloors * UNIT;
            return (
              <g>
                {[0.2, 0.5, 0.8].map((u) => (
                  <polygon key={u} fill="#8a6a4a"
                           points={poly([wall(D, C, H, u - 0.09, 0.24), wall(D, C, H, u + 0.09, 0.3),
                                         wall(D, C, H, u + 0.09, 0.42), wall(D, C, H, u - 0.09, 0.36)])} />
                ))}
                <text x={iso(8.3, 2.15)[0]} y={iso(8.3, 2.15)[1]} className="cv-tag warn">vacant · boarded up</text>
              </g>
            );
          })()}
          {craneVisible && (() => {
            const base = iso(10.1, 0.1);
            const topY = base[1] - (towerFloors + 1.2 + craneScale * 1.6) * UNIT;
            return (
              <g className="cv-crane">
                <polygon points={poly([[base[0] - 9, base[1] + 3], [base[0] + 9, base[1] + 3],
                                       [base[0] + 5, base[1] - 6], [base[0] - 5, base[1] - 6]])} fill="#c0a55e" />
                <line x1={base[0]} y1={base[1]} x2={base[0]} y2={topY} className="cv-crane-mast" />
                <line x1={base[0] - 60} y1={topY + 11} x2={base[0] + 30} y2={topY + 2} className="cv-crane-jib" />
                <line x1={base[0] - 32} y1={topY + 8} x2={base[0] - 32} y2={topY + 42} className="cv-crane-cable" />
                <rect x={base[0] - 40} y={topY + 42} width="16" height="12" rx="2" className="cv-crane-load" />
              </g>
            );
          })()}
        </g>

        {/* --- Public Safety --- */}
        <g className={cls(0)}>
          <Block gx={10.6} gy={-0.3} w={1.9} d={1.4} h={1.7} color="#e2867a" roof="#a8433a"
                 rows={1} cols={4} lit={clamp(2 + safety, 0, 8)} rooftop />
          {(() => {
            const D = iso(10.6, 1.1); const C = iso(12.5, 1.1); const H = 1.7 * UNIT;
            return (
              <>
                <polygon points={poly([wall(D, C, H, 0.12, 0), wall(D, C, H, 0.48, 0),
                                       wall(D, C, H, 0.48, 0.56), wall(D, C, H, 0.12, 0.56)])} fill="#8a3229" />
                <polygon points={poly([wall(D, C, H, 0.15, 0.03), wall(D, C, H, 0.45, 0.03),
                                       wall(D, C, H, 0.45, 0.52), wall(D, C, H, 0.15, 0.52)])} fill="#f0d9c2" />
                {Array.from({ length: graffiti }, (_, i) => {
                  const p = wall(D, C, H, 0.56 + i * 0.11, 0.14);
                  return <path key={i} className="cv-graffiti" d={`M${p[0]} ${p[1]} q6 -7 12 -1 t11 -2`} />;
                })}
              </>
            );
          })()}
        </g>

        {/* --- City hall --- */}
        <g className="cv-civic">
          <Block gx={12.7} gy={-0.5} w={1.8} d={1.7} h={2.3} color="#efe1bf" roof="#ded0a6"
                 rows={2} cols={4} lit={12} glow="#ffe9b0" />
          {(() => {
            const H = 2.3 * UNIT + 5;
            const L = up(iso(12.7, 1.2), H); const F = up(iso(14.5, 1.2), H);
            const R = up(iso(14.5, -0.5), H); const A = up(iso(12.7, -0.5), H);
            const apexL = up(mid(L, F), 26); const apexR = up(mid(F, R), 26);
            const ridge = up(mid(A, F), 26);
            return (
              <>
                <polygon points={poly([L, F, apexL])} fill="#c8b98d" />
                <polygon points={poly([F, R, apexR])} fill="#b2a179" />
                <polygon points={poly([apexL, ridge, A, L])} fill="#e3d7b1" />
                <polygon points={poly([apexR, ridge, A, R])} fill="#d0c39b" />
                {[0.18, 0.42, 0.66, 0.88].map((u) => {
                  const top = [iso(12.7, 1.2)[0] + (iso(14.5, 1.2)[0] - iso(12.7, 1.2)[0]) * u,
                               iso(12.7, 1.2)[1] + (iso(14.5, 1.2)[1] - iso(12.7, 1.2)[1]) * u];
                  return <rect key={u} x={top[0] - 3.4} y={top[1] - 2.3 * UNIT} width="6.8"
                               height={2.3 * UNIT} fill="#f6ecd2" stroke="#d8c9a3" strokeWidth="0.7" />;
                })}
              </>
            );
          })()}
          <text x={iso(12.4, 2.4)[0]} y={iso(12.4, 2.4)[1]} className="cv-tag">city hall · fixed costs</text>
        </g>

        {/* street furniture on the north pavement */}
        {Array.from({ length: lamps }, (_, i) => (
          <Lamp key={i} gx={-0.9 + i * (14.6 / lamps)} gy={3.9} dark={lampsDark} />
        ))}
        <Hydrant gx={2.2} gy={4.0} />
        <StopSign gx={6.9} gy={4.0} />
        <ParkedCar gx={1.2} gy={4.3} color="#4f9ad8" />
        <ParkedCar gx={3.4} gy={4.3} color="#e0665a" />
        <ParkedCar gx={9.4} gy={4.3} color="#f0c14e" />
        <ParkedCar gx={11.4} gy={4.3} color="#e8e6df" />
        <ParkedCar gx={0.2} gy={5.78} color="#5a6b7d" />
        <ParkedCar gx={7.9} gy={5.78} color="#c25d4a" />
        {busCount > 0 && (() => {
          const p = iso(5.0, 4.15);
          return (
            <g className={cls(1)} transform={`translate(${p[0]} ${p[1]})`}>
              <ellipse cx="14" cy="2" rx="28" ry="6" className="cv-shadow" />
              <rect x="-15" y="-32" width="2.6" height="33" fill="#8e9490" />
              <rect x="29" y="-38" width="2.6" height="39" fill="#8e9490" />
              <polygon points="-19,-32 35,-40 39,-34 -15,-26" fill="#3aa7e0" />
              <polygon points="-15,-26 35,-34 35,-13 -15,-5" fill="rgba(220,244,255,0.55)" />
            </g>
          );
        })()}

        {/* ================= the streets ================= */}
        <g className={cls(2, "cv-street")}>
          {/* cross street */}
          <Tile gx={6.4} gy={-1.4} w={1.2} d={12.4} fill={roadWorn > 0.4 ? "#8c8880" : "#98999c"} />
          {/* main street */}
          <Tile gx={-1.4} gy={4.2} w={16} d={1.6} fill={roadWorn > 0.4 ? "#8f8b83" : "#9b9ca0"} />
          <Tile gx={-1.4} gy={4.2} w={16} d={0.12} fill="#e9e5d9" />
          <Tile gx={-1.4} gy={5.68} w={16} d={0.12} fill="#dedad0" />
          {Array.from({ length: 16 }, (_, i) => {
            const gx = i * 1.02 - 1.2;
            if (gx > 6.2 && gx < 7.8) return null;
            return <Tile key={i} gx={gx} gy={4.94} w={0.5} d={0.09} fill="#fbf5df"
                         opacity={0.85 - roadWorn * 0.55} />;
          })}
          {Array.from({ length: 6 }, (_, i) => (
            <Tile key={`zx${i}`} gx={6.45 + i * 0.19} gy={4.25} w={0.11} d={1.5}
                  fill="#f4efdb" opacity={0.85 - roadWorn * 0.4} />
          ))}
          {Array.from({ length: 6 }, (_, i) => (
            <Tile key={`zy${i}`} gx={5.75} gy={4.3 + i * 0.2} w={0.55} d={0.11}
                  fill="#f4efdb" opacity={0.85 - roadWorn * 0.4} />
          ))}
          {Array.from({ length: freshPaving }, (_, i) => (
            <Tile key={`fp${i}`} gx={-0.8 + i * 3.4} gy={3.05} w={2.6} d={1.1}
                  fill="#5f6469" opacity="0.85" />
          ))}
          {Array.from({ length: potholes }, (_, i) => {
            const [x, y] = iso(-1 + noise(i + 11) * 15, 4.3 + noise(i + 31) * 1.4);
            return (
              <g key={i} className="cv-pothole">
                <ellipse cx={x} cy={y} rx={8 + noise(i + 51) * 6} ry={4 + noise(i + 71) * 2.6} fill="#7a746b" />
                <ellipse cx={x} cy={y - 1.4} rx={6 + noise(i + 51) * 4} ry={2.6 + noise(i + 71) * 1.8} fill="#4d4842" />
              </g>
            );
          })}
        </g>

        {/* ================= vehicles ================= */}
        <g className={cls(1, "cv-lane-a")}>
          {Array.from({ length: busCount }, (_, i) => (
            <Vehicle key={i} color="#2f9ada" roofColor="#8fd3f4" length={64}
                     duration={clamp(16 - transit, 7, 16)}
                     delay={-(i * ((16 - transit) / Math.max(1, busCount)))} />
          ))}
          {busCount === 0 && <text x={90} y={-4} className="cv-tag warn">no service — riders gone</text>}
        </g>
        <g className={cls(0, "cv-lane-b")}>
          {Array.from({ length: patrols }, (_, i) => (
            <Vehicle key={i} color="#f4f6f5" roofColor="#ffffff" length={46}
                     duration={13 + i * 3} delay={-i * 4.5} reverse siren />
          ))}
        </g>

        {/* ================= south blocks ================= */}
        <Pavement gx={-1.2} gy={5.9} w={7.0} d={5.0} />
        <Pavement gx={7.6} gy={5.9} w={7.0} d={5.0} />

        {/* --- Parks --- */}
        <g className={cls(3)}>
          <Tile gx={-0.7} gy={6.4} w={6.0} d={4.0}
                fill={parkBare ? "#b9a988" : parksHealthy ? "#7fc75f" : "#a9ad6c"} />
          {parkBare && Array.from({ length: 7 }, (_, i) => (
            <ellipse key={i} cx={iso(0.2 + i * 0.85, 7.4 + noise(i + 44) * 2.2)[0]}
                     cy={iso(0.2 + i * 0.85, 7.4 + noise(i + 44) * 2.2)[1]}
                     rx={22 + noise(i + 66) * 14} ry={9 + noise(i + 88) * 5}
                     fill="#a8946f" opacity="0.75" />
          ))}
          <Tile gx={-0.7} gy={7.5} w={6.0} d={0.28} fill="#e2dac4" />
          <Tile gx={2.1} gy={6.4} w={0.28} d={4.0} fill="#e2dac4" />
          <ellipse cx={iso(4.0, 9.3)[0]} cy={iso(4.0, 9.3)[1]} rx="66" ry="26"
                   fill="url(#cv-water)" opacity={parksHealthy ? 0.95 : 0.5} />
          <ellipse className="cv-shimmer" cx={iso(4.0, 9.3)[0]} cy={iso(4.0, 9.3)[1] - 5} rx="48" ry="15"
                   fill="rgba(255,255,255,0.34)" />
          <ellipse className="cv-shimmer alt" cx={iso(4.0, 9.3)[0] - 18} cy={iso(4.0, 9.3)[1] + 6} rx="26" ry="8"
                   fill="rgba(255,255,255,0.28)" />
          <Hedge gx={-0.7} gy={6.4} len={6.0} />
          {Array.from({ length: treeCount }, (_, i) => (
            <Tree key={i} gx={-0.4 + (i % 6) * 0.95} gy={7.9 + Math.floor(i / 6) * 1.15 + noise(i + 3) * 0.5}
                  scale={0.8 + (parksHealthy ? 0.24 : 0) + noise(i + 9) * 0.2}
                  healthy={parksHealthy} pine={i % 4 === 3} />
          ))}
          {Array.from({ length: benches }, (_, i) => <Bench key={i} gx={0.2 + i * 1.4} gy={7.25} />)}
          <Flowers gx={1.1} gy={6.8} />
          <Flowers gx={3.4} gy={6.8} />
        </g>

        {/* --- residential --- */}
        {HOUSES.map((h, i) => (
          <React.Fragment key={i}>
            <House {...h} lit={noise(i + 200) > 0.5 ? 2 : 0} />
            {i < 3 && <Hedge gx={h.gx - 0.15} gy={h.gy + h.d + 0.15} len={h.w + 0.3} />}
          </React.Fragment>
        ))}
        <Tree gx={9.9} gy={6.7} scale={0.85} pine />
        <Tree gx={12.9} gy={7.6} scale={0.9} />
        <Bin gx={8.3} gy={6.5} />

        {/* ================= people ================= */}
        <g className="cv-crowd">
          {Array.from({ length: crowd }, (_, i) => {
            const onPark = i % 2 === 0;
            const [x, y] = onPark
              ? iso(0.0 + (i / 2) * 0.85, 7.62 + noise(i + 17) * 0.16)
              : iso(-0.8 + (i / 2) * 1.3, 3.95 + noise(i + 27) * 0.12);
            const shirt = ["#e0665a", "#4f9ad8", "#e8b23c", "#5aab6c", "#a06bc4"][i % 5];
            return (
              <g key={i} transform={`translate(${x} ${y})`}>
                <g className="cv-person cv-walk"
                   style={{ animationDuration: `${9 + (i % 5) * 2.4}s`, animationDelay: `${-i * 1.7}s` }}>
                  <ellipse cx="1" cy="2" rx="8" ry="3.2" className="cv-shadow" />
                  <rect x="-4.2" y="-18" width="8.4" height="15" rx="3.6" fill={shirt} />
                  <g className="cv-legs" style={{ animationDelay: `${-i * 0.3}s` }}>
                    <rect x="-4" y="-6" width="3.4" height="6" fill="#3f4a55" />
                    <rect x="0.6" y="-6" width="3.4" height="6" fill="#3f4a55" />
                  </g>
                  <circle cx="0" cy="-22.5" r="5" fill="#f0c9a4" />
                  <path d="M-5 -24 a5 5 0 0 1 10 0 Z" fill="#5b4636" />
                </g>
              </g>
            );
          })}
        </g>

        {craneVisible && (
          <text x={iso(8.0, 2.6)[0]} y={iso(8.0, 2.6)[1]} className="cv-tag">
            under construction · Year 2
          </text>
        )}
      </svg>

      {activeDepartment && (
        <div className="cv-focus-card" key={`${active}-${allocations[active]}`}
             style={{ "--cv-accent": activeDepartment.color }}>
          <span>{activeDepartment.name}</span>
          <strong>{allocations[active]} {allocations[active] === 1 ? "coin" : "coins"}</strong>
          <p>{activeDepartment.describe(allocations[active])}</p>
        </div>
      )}
      </div>

      <div className="cv-legend">
        {VIEW_DEPARTMENTS.map((department, index) => (
          <span key={department.name}
                className={active === index ? "on" : allocations[index] > 0 ? "funded" : ""}
                style={{ "--cv-accent": department.color }}>
            <i />
            <b>{department.name}</b>
            <strong>{allocations[index]}</strong>
            <small>{department.visible}</small>
          </span>
        ))}
      </div>
    </div>
  );
}

// Reference outputs from the Node copy of the ledger model, for the Python parity tests.
// Reads {op, cases} as JSON on stdin and prints JSON results on stdout.
const h = require("../monte_carlo/harness.js");

function capFit(s, g) { // the capacity preset loop from ledger/index.html
  const q = Object.assign({}, s);
  for (let i = 0; i < 30; i++) { const m = h.model(q, g); const ratio = (q.area / q.cap) / m.lsu; q.cows = Math.max(5, Math.round(q.cows * ratio)); }
  return q.cows;
}

function central({ b, s, g }) {
  const gc = Object.assign({}, g, { band: false });
  const mb = h.model(b, gc), ms = h.model(s, gc), ser = h.buildSeries(b, s, gc, mb, ms);
  return { cards: { b: mb, s: ms }, series: { b: ser.b, s: ser.s, herd: ser.herd }, capFitCows: capFit(s, gc), soilUsed2040: h.soilShape(16, gc) };
}

// Bands exactly as the page computes them (pct and band from ledger/index.html).
function pct(a, q) { const s = a.slice().sort((x, y) => x - y), i = (s.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i); return s[lo] + (s[hi] - s[lo]) * (i - lo); }
const band = rows => { const o = []; for (let t = 0; t < 16; t++) { const col = rows.map(r => r[t]); o.push([pct(col, .05), pct(col, .5), pct(col, .95), col.reduce((a, v) => a + v, 0) / col.length]); } return o; };

// Runs the harness project() once per supplied draw, so the Python vectorised run can be checked run by run.
function withDraws({ b, s, g, draws }) {
  const herd = h.herdPath(b, s, g), ctx = { mbs: h.model(b, g), mss: h.model(s, g) };
  const runs = draws.map(d => h.project(b, s, g, herd, ctx, d)), out = {};
  ["b", "s"].forEach(k => {
    out[k] = {};
    ["gross", "soil", "net", "cum"].forEach(f => (out[k][f] = runs.map(r => r[k][f])));
    out[k].bands = { net: band(out[k].net), cum: band(out[k].cum) };
  });
  return out;
}

function mc({ b, s, g, runs, seed }) {
  const herd = h.herdPath(b, s, g), ctx = { mbs: h.model(b, g), mss: h.model(s, g) };
  h.setN(runs, seed);
  return h.monteCarlo(b, s, g, herd, ctx);
}

let input = "";
process.stdin.on("data", c => (input += c));
process.stdin.on("end", () => {
  const { op, cases } = JSON.parse(input);
  let out;
  if (op === "state") out = h.state;
  else if (op === "central") out = cases.map(central);
  else if (op === "draws") out = cases.map(withDraws);
  else if (op === "mc") out = cases.map(mc);
  else throw new Error("unknown op " + op);
  process.stdout.write(JSON.stringify(out));
});

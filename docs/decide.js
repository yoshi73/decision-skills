/* decide.js — browser/Node port of skills/decision-engineering/scripts/decide.py.
 * Same inputs, same numbers (checked in tests/test_js_parity.py). No dependencies. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Decide = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const RANDOM_INDEX = [0, 0, 0, 0.58, 0.9, 1.12, 1.24, 1.32, 1.41, 1.45, 1.49, 1.51, 1.48, 1.56, 1.57, 1.59];
  const r4 = (x) => Math.round(x * 1e4) / 1e4;

  function InputError(msg) { const e = new Error(msg); e.name = "InputError"; return e; }

  // ---------------- AHP ----------------
  function buildMatrix(items, pairs, label) {
    const n = items.length, idx = {};
    items.forEach((x, i) => (idx[x] = i));
    const m = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)));
    for (const p of pairs) {
      if (!Array.isArray(p) || p.length !== 3) throw InputError(`${label}: each pair must be [a, b, value]`);
      const [a, b, xv] = p, x = Number(xv);
      if (!(a in idx) || !(b in idx)) throw InputError(`${label}: unknown name in pair ${JSON.stringify(p)}`);
      if (a === b) throw InputError(`${label}: a pair compares an item with itself`);
      if (!(x > 0)) throw InputError(`${label}: comparison values must be > 0`);
      m[idx[a]][idx[b]] = x; m[idx[b]][idx[a]] = 1 / x;
    }
    const missing = [];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) if (m[i][j] === 0) missing.push(`${items[i]} vs ${items[j]}`);
    if (missing.length) throw InputError(`${label}: missing comparisons: ${missing.slice(0, 6).join(", ")}`);
    return m;
  }

  function priorityVector(m, iters = 1000, tol = 1e-12) {
    const n = m.length;
    if (n === 1) return { w: [1], lam: 1 };
    let w = Array(n).fill(1 / n);
    for (let it = 0; it < iters; it++) {
      let v = m.map((row) => row.reduce((s, a, j) => s + a * w[j], 0));
      const s = v.reduce((a, b) => a + b, 0);
      v = v.map((x) => x / s);
      const diff = Math.max(...v.map((x, i) => Math.abs(x - w[i])));
      w = v;
      if (diff < tol) break;
    }
    const aw = m.map((row) => row.reduce((s, a, j) => s + a * w[j], 0));
    const lam = aw.reduce((s, x, i) => s + x / w[i], 0) / n;
    return { w, lam };
  }

  function consistency(m, w, lam, items) {
    const n = m.length;
    const ci = n > 2 ? (lam - n) / (n - 1) : 0;
    const ri = n < RANDOM_INDEX.length ? RANDOM_INDEX[n] : RANDOM_INDEX[RANDOM_INDEX.length - 1];
    const cr = ri > 0 ? ci / ri : 0;
    let worst = null;
    if (n > 2) {
      let best = -1;
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        const implied = w[i] / w[j], dev = Math.abs(Math.log(m[i][j]) - Math.log(implied));
        if (dev > best) { best = dev; worst = { a: items[i], b: items[j], given: Math.round(m[i][j] * 1000) / 1000, implied: Math.round(implied * 1000) / 1000 }; }
      }
    }
    return { ci: r4(ci), cr: r4(cr), acceptable: cr <= 0.1, most_inconsistent: n > 2 && cr > 0.1 ? worst : null };
  }

  function ahp(items, pairs, label) {
    const m = buildMatrix(items, pairs, label);
    const { w, lam } = priorityVector(m);
    const pr = {}; items.forEach((x, i) => (pr[x] = w[i]));
    return { priorities: pr, consistency: consistency(m, w, lam, items) };
  }

  // ---------------- choose ----------------
  function localScores(crit, options, name, allOptions) {
    if (crit.pairs) {
      const dropped = new Set((allOptions || []).filter((o) => !options.includes(o)));
      const pairs = crit.pairs.filter((p) => !(Array.isArray(p) && p.length === 3 && (dropped.has(p[0]) || dropped.has(p[1]))));
      const r = ahp(options, pairs, `criterion '${name}'`);
      return { scores: r.priorities, cons: r.consistency };
    }
    const raw = crit.ratings || crit.values;
    if (!raw) throw InputError(`criterion '${name}': give 'pairs', 'ratings' or 'values'`);
    const dir = crit.better || "higher";
    const vals = {};
    for (const o of options) {
      if (!(o in raw)) throw InputError(`criterion '${name}': no value for ${o}`);
      const v = Number(raw[o]);
      if (!(v > 0)) throw InputError(`criterion '${name}': values must be > 0`);
      vals[o] = dir === "lower" ? 1 / v : v;
    }
    const s = Object.values(vals).reduce((a, b) => a + b, 0);
    const out = {}; for (const o of options) out[o] = vals[o] / s;
    return { scores: out, cons: null };
  }

  function checkMust(spec, options) {
    const out = {};
    for (const rule of spec.must || []) {
      const src = spec.criteria.find((c) => c.name === rule.criterion);
      if (!src) throw InputError(`must: unknown criterion '${rule.criterion}'`);
      const raw = src.values || src.ratings;
      for (const o of options) {
        const v = Number(raw[o]);
        if ("max" in rule && v > Number(rule.max) && !(o in out)) out[o] = `${rule.criterion} ${v} > ${rule.max}`;
        if ("min" in rule && v < Number(rule.min) && !(o in out)) out[o] = `${rule.criterion} ${v} < ${rule.min}`;
      }
    }
    for (const [o, why] of Object.entries(spec.exclude || {})) if (options.includes(o) && !(o in out)) out[o] = why;
    return out;
  }

  function linearSensitivity(weights, local, options) {
    const keys = Object.keys(weights);
    const total = (o) => keys.reduce((s, c) => s + weights[c] * local[c][o], 0);
    const leader = options.reduce((a, b) => (total(b) > total(a) ? b : a));
    const res = [];
    for (const k of keys) {
      const wk = weights[k];
      if (wk >= 1 - 1e-12 || keys.length < 2) continue;
      const rest = {};
      for (const o of options) rest[o] = keys.filter((c) => c !== k).reduce((s, c) => s + weights[c] * local[c][o], 0) / (1 - wk);
      let best = null;
      for (const m of options) {
        if (m === leader) continue;
        const dR = rest[m] - rest[leader], dF = local[k][m] - local[k][leader], den = dR - dF;
        if (Math.abs(den) < 1e-15) continue;
        const t = dR / den;
        if (t > 1e-9 && t < 1 - 1e-9 && Math.abs(t - wk) > 1e-9)
          if (!best || Math.abs(t - wk) < Math.abs(best.to - wk)) best = { criterion: k, from: r4(wk), to: r4(t), overtaken_by: m };
      }
      res.push(best || { criterion: k, from: r4(wk), to: null, overtaken_by: null });
    }
    res.sort((a, b) => (a.to === null ? 9 : Math.abs(a.to - a.from)) - (b.to === null ? 9 : Math.abs(b.to - b.from)));
    return { leader, items: res, rest: null };
  }

  function runChoose(spec) {
    const options = spec.options || [], criteria = spec.criteria || [];
    if (options.length < 2) throw InputError("choose: give at least 2 options");
    if (!criteria.length) throw InputError("choose: give at least 1 criterion");
    const names = criteria.map((c) => c.name);
    const excluded = checkMust(spec, options);
    const alive = options.filter((o) => !(o in excluded));
    if (!alive.length) throw InputError("choose: every option fails a must-have condition");
    const checks = [];
    let weights = {};
    const cw = spec.criteria_weights;
    if (cw == null || cw.pairs) {
      if (names.length === 1) weights[names[0]] = 1;
      else {
        if (cw == null) throw InputError("choose: give 'criteria_weights'");
        const r = ahp(names, cw.pairs, "criteria_weights");
        weights = r.priorities;
        if (names.length > 2) checks.push({ matrix: "criteria_weights", ...r.consistency });
      }
    } else {
      const tot = names.reduce((s, n) => s + Number(cw[n]), 0);
      for (const n of names) weights[n] = Number(cw[n]) / tot;
    }
    const local = {};
    for (const c of criteria) {
      const { scores, cons } = localScores(c, alive, c.name, options);
      local[c.name] = scores;
      if (cons && alive.length > 2) checks.push({ matrix: c.name, ...cons });
    }
    const totals = {}; for (const o of alive) totals[o] = names.reduce((s, n) => s + weights[n] * local[n][o], 0);
    const ranking = alive.slice().sort((a, b) => totals[b] - totals[a]);
    const sens = alive.length > 1 ? linearSensitivity(weights, local, alive).items : [];
    const rw = {}; for (const n of names) rw[n] = r4(weights[n]);
    const rl = {}; for (const n of names) { rl[n] = {}; for (const o of alive) rl[n][o] = r4(local[n][o]); }
    return { type: "choose", weights: rw, raw_weights: weights, raw_local: local,
      local_scores: rl, ranking: ranking.map((o, i) => ({ rank: i + 1, option: o, score: r4(totals[o]) })),
      excluded, consistency: checks, sensitivity: sens };
  }

  // ---------------- cost ----------------
  const monthlyRate = (a) => Math.pow(1 + a, 1 / 12) - 1;
  const annuity = (r, n) => (Math.abs(r) < 1e-15 ? n : (1 - Math.pow(1 + r, -n)) / r);

  function loan(opt, months) {
    const L = opt.loan;
    if (!L) return { pay: 0, bal: 0, k: 0 };
    const amount = Number(L.amount), i = Number(L.rate || 0) / 12, n = Math.round(Number(L.years ?? 35) * 12);
    const pay = Math.abs(i) < 1e-15 ? amount / n : (amount * i) / (1 - Math.pow(1 + i, -n));
    const k = Math.min(months, n);
    let bal;
    if (k >= n) bal = 0;
    else if (Math.abs(i) < 1e-15) bal = amount - pay * k;
    else bal = amount * Math.pow(1 + i, k) - (pay * (Math.pow(1 + i, k) - 1)) / i;
    return { pay, bal, k };
  }

  function optionCost(opt, months, uses, annualRate, withValue = true) {
    const r = monthlyRate(annualRate), disc = 1 / Math.pow(1 + r, months);
    const initial = Number(opt.initial || 0);
    const monthly = Number(opt.monthly || 0) + Number(opt.yearly || 0) / 12;
    const perUse = Number(opt.per_use || 0);
    const u = "uses_per_month" in opt ? Number(opt.uses_per_month) : uses;
    let residual = 0;
    if ("residual" in opt) residual = Number(opt.residual);
    else if ("annual_depreciation" in opt) {
      const base = Number("asset_value" in opt ? opt.asset_value : initial);
      residual = base * Math.pow(1 - Number(opt.annual_depreciation), months / 12);
    }
    residual *= 1 - Number(opt.sell_cost_rate || 0);
    const { pay, bal, k } = loan(opt, months);
    let stream = monthly + perUse * u;
    if (withValue) stream -= Number(opt.value_per_month || 0);
    return initial + stream * annuity(r, months) + pay * annuity(r, k) - (residual - bal) * disc - Number(opt.credits || 0);
  }

  function setField(opt, field, value) {
    const out = JSON.parse(JSON.stringify(opt));
    const keys = field.split(".");
    let node = out;
    for (const k of keys.slice(0, -1)) node = node[k] = node[k] || {};
    node[keys[keys.length - 1]] = value;
    return out;
  }

  function costTable(opts, months, uses, rate, withValue) {
    const t = {}; for (const o of opts) t[o.name] = optionCost(o, months, uses, rate, withValue); return t;
  }
  const argmin = (t) => Object.keys(t).reduce((a, b) => (t[b] < t[a] ? b : a));

  function runSweep(spec, opts, months, uses, rate) {
    const sw = spec.sweep, field = sw.field, target = sw.option ?? null;
    const lo = Number(sw.from), hi = Number(sw.to), steps = Number(sw.steps || 30);
    const at = (x) => {
      const o2 = opts.map((o) => (o.name === target ? setField(o, field, x) : o));
      let m = months, u = uses, d = rate;
      if (target === null) {
        if (field === "uses_per_month") u = x;
        else if (field === "horizon_months") m = Math.max(1, Math.round(x));
        else if (field === "discount_rate") d = x;
        else throw InputError("sweep: field must be uses_per_month, horizon_months or discount_rate");
      }
      return costTable(o2, m, u, d, true);
    };
    const rows = [], crossings = [];
    let px = null, pb = null;
    for (let s = 0; s <= steps; s++) {
      const x = lo + ((hi - lo) * s) / steps, t = at(x), best = argmin(t);
      const tr = {}; for (const k in t) tr[k] = Math.round(t[k]);
      rows.push({ value: x, cheapest: best, totals: tr });
      if (pb !== null && best !== pb) {
        let a = px, b = x;
        for (let it = 0; it < 60; it++) { const mid = (a + b) / 2; if (argmin(at(mid)) === pb) a = mid; else b = mid; }
        crossings.push({ value: Math.round(((a + b) / 2) * 1e6) / 1e6, from: pb, to: best });
      }
      px = x; pb = best;
    }
    return { option: target, field, rows, crossings };
  }

  function runCost(spec) {
    const opts = spec.options || [];
    if (opts.length < 2) throw InputError("cost: give at least 2 options");
    const months = Math.trunc(Number(spec.horizon_months ?? 60));
    const uses = Number(spec.uses_per_month || 0), rate = Number(spec.discount_rate || 0);
    const names = opts.map((o) => o.name);
    const hasValue = opts.some((o) => "value_per_month" in o);
    const money = costTable(opts, months, uses, rate, false), basis = costTable(opts, months, uses, rate, true);
    const order = names.slice().sort((a, b) => basis[a] - basis[b]);
    const cost = (o, m, u) => optionCost(o, m, u, rate, true);
    const beUsage = [];
    for (let i = 0; i < opts.length; i++) for (let j = i + 1; j < opts.length; j++) {
      const a = opts[i], b = opts[j];
      if ("uses_per_month" in a || "uses_per_month" in b) continue;
      const ca0 = cost(a, months, 0), ca1 = cost(a, months, 1) - ca0, cb0 = cost(b, months, 0), cb1 = cost(b, months, 1) - cb0;
      if (Math.abs(ca1 - cb1) < 1e-12) continue;
      const x = (cb0 - ca0) / (ca1 - cb1);
      if (x <= 0) continue;
      beUsage.push({ a: a.name, b: b.name, uses_per_month: Math.round(x * 100) / 100, cheaper_above: ca1 < cb1 ? a.name : b.name });
    }
    const maxM = Math.trunc(Number(spec.max_horizon_months ?? Math.max(months, 240)));
    const beHorizon = [];
    for (let i = 0; i < opts.length; i++) for (let j = i + 1; j < opts.length; j++) {
      const a = opts[i], b = opts[j];
      if ("residual" in a || "residual" in b) { beHorizon.push({ a: a.name, b: b.name, month: null, cheaper_after: null, skipped: "fixed residual" }); continue; }
      let prev = null, found = null;
      for (let m = 1; m <= maxM; m++) {
        const sign = cost(a, m, uses) - cost(b, m, uses) < 0;
        if (prev !== null && sign !== prev) { found = { a: a.name, b: b.name, month: m, cheaper_after: sign ? a.name : b.name }; break; }
        prev = sign;
      }
      beHorizon.push(found || { a: a.name, b: b.name, month: null, cheaper_after: null });
    }
    const loans = {};
    for (const o of opts) if (o.loan) { const l = loan(o, months); loans[o.name] = { monthly_payment: Math.round(l.pay), balance_at_end: Math.round(l.bal) }; }
    const out = { type: "cost", horizon_months: months, uses_per_month: uses, discount_rate: rate,
      totals: order.map((n) => ({ option: n, total: Math.round(basis[n]), per_month: Math.round(basis[n] / months), money_only: Math.round(money[n]) })),
      has_value: hasValue, cheapest: order[0], cheapest_money_only: argmin(money), loans,
      breakeven_usage: beUsage, breakeven_horizon: beHorizon };
    if (spec.sweep) out.sweep = runSweep(spec, opts, months, uses, rate);
    return out;
  }

  // ---------------- risk ----------------
  function runRisk(spec) {
    const states = spec.scenarios || [], opts = spec.options || [];
    if (states.length < 2 || opts.length < 2) throw InputError("risk: give at least 2 scenarios and 2 options");
    const sn = states.map((s) => s.name), higher = (spec.better || "higher") === "higher", sign = higher ? 1 : -1;
    const pay = {};
    for (const o of opts) { pay[o.name] = {}; for (const s of sn) { if (!(s in o.payoffs)) throw InputError(`risk: option '${o.name}' has no payoff for ${s}`); pay[o.name][s] = Number(o.payoffs[s]); } }
    const names = Object.keys(pay);
    let probs = null;
    if (states.every((s) => "p" in s)) {
      const tot = states.reduce((a, s) => a + Number(s.p), 0);
      if (Math.abs(tot - 1) > 0.01) throw InputError(`risk: probabilities sum to ${tot.toFixed(3)}, must sum to 1`);
      probs = {}; for (const s of states) probs[s.name] = Number(s.p) / tot;
    }
    const bestIn = {}; for (const s of sn) bestIn[s] = Math.max(...names.map((o) => sign * pay[o][s]));
    const regret = {}; for (const o of names) { regret[o] = {}; for (const s of sn) regret[o][s] = bestIn[s] - sign * pay[o][s]; }
    const rows = names.map((o) => {
      const v = sn.map((s) => pay[o][s]);
      const row = { option: o, worst: higher ? Math.min(...v) : Math.max(...v), best: higher ? Math.max(...v) : Math.min(...v), max_regret: r4(Math.max(...Object.values(regret[o]))) };
      if (probs) row.ev = r4(sn.reduce((a, s) => a + probs[s] * pay[o][s], 0));
      return row;
    });
    const get = (o, k) => rows.find((r) => r.option === o)[k];
    const pick = (f) => names.reduce((a, b) => (f(b) > f(a) ? b : a));
    const picks = { maximin: pick((o) => sign * get(o, "worst")), minimax_regret: pick((o) => -Math.max(...Object.values(regret[o]))) };
    let sens = [];
    if (probs) {
      picks.expected_value = pick((o) => sign * get(o, "ev"));
      const local = {}; for (const s of sn) { local[s] = {}; for (const o of names) local[s][o] = sign * pay[o][s]; }
      sens = linearSensitivity(probs, local, names).items.map((r) => ({ scenario: r.criterion, from: r.from, to: r.to, overtaken_by: r.overtaken_by }));
    }
    return { type: "risk", better: higher ? "higher" : "lower", probabilities: probs, table: rows, regret, picks, sensitivity: sens };
  }

  return { ahp, runChoose, runCost, runRisk, optionCost, loan, InputError };
});

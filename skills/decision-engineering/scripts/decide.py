#!/usr/bin/env python3
"""decide.py - decision-engineering calculator for everyday decisions.

Three commands, one per decision type:

  choose   Pick one option from several (AHP / weighted scoring),
           with a consistency check and weight sensitivity analysis.
  cost     Buy vs rent / now vs later: total cost of ownership over a
           horizon, plus break-even usage and break-even horizon.
  risk     Do it or not, when the outcome is uncertain: expected value,
           worst case, minimax regret, and probability sensitivity.

Usage:
  python3 decide.py choose input.json [--format md|json] [--lang en|ja]
  python3 decide.py cost   input.json [--format md|json] [--lang en|ja]
  python3 decide.py risk   input.json [--format md|json] [--lang en|ja]

Input is a JSON file (or "-" for stdin). See references/*.md for schemas.
Standard library only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

# --------------------------------------------------------------------------
# Labels (en / ja)
# --------------------------------------------------------------------------

LABELS = {
    "en": {
        "choose_title": "Choose one option (AHP / weighted scoring)",
        "weights": "Criterion weights",
        "criterion": "Criterion",
        "weight": "Weight",
        "ranking": "Ranking",
        "rank": "Rank",
        "option": "Option",
        "score": "Score",
        "excluded": "Excluded by must-have conditions",
        "consistency": "Consistency check",
        "matrix": "Comparison",
        "ok": "OK",
        "review": "Review",
        "revisit": "Most inconsistent judgment",
        "sensitivity": "Sensitivity (how far a weight must move before the winner changes)",
        "from_to": "Weight change",
        "overtakes": "Who overtakes",
        "robust": "No change of winner for any weight between 0 and 1",
        "robust_p": "No change of leader for any probability between 0 and 1",
        "cost_title": "Total cost comparison",
        "horizon": "Horizon",
        "months": "months",
        "total": "Total cost",
        "per_month": "Per month",
        "cheapest": "Cheapest",
        "breakeven_usage": "Break-even usage (uses per month)",
        "breakeven_horizon": "Break-even horizon",
        "pair": "Pair",
        "value": "Value",
        "cheaper_above": "{a} is cheaper above {x:.1f} uses/month",
        "cheaper_below": "{a} is cheaper below {x:.1f} uses/month",
        "never": "None in range",
        "after": "{a} becomes cheaper after month {m}",
        "risk_title": "Decision under uncertainty",
        "scenario": "Scenario",
        "prob": "Probability",
        "ev": "Expected value",
        "worst": "Worst case",
        "best": "Best case",
        "max_regret": "Max regret",
        "rule": "Rule",
        "pick": "Pick",
        "rule_ev": "Highest expected value",
        "rule_maximin": "Best worst case (maximin)",
        "rule_regret": "Least max regret (minimax regret)",
        "prob_sens": "Probability sensitivity (expected value leader)",
        "prob_change": "Probability change",
        "no_probs": "No probabilities given: expected value skipped.",
        "judgment": "Judgment",
        "note": "Note",
        "skipped_residual": "Skipped: a fixed 'residual' only holds at the stated horizon (use 'annual_depreciation')",
        "note_ci": "Rule of thumb: C.R. <= 0.10 is acceptable (Saaty). Some textbooks use C.I. <= 0.10.",
    },
    "ja": {
        "choose_title": "候補から1つ選ぶ（AHP／重み付き評価）",
        "weights": "評価項目の重み",
        "criterion": "評価項目",
        "weight": "重み",
        "ranking": "総合順位",
        "rank": "順位",
        "option": "選択肢",
        "score": "総合得点",
        "excluded": "必須条件で除外",
        "consistency": "一貫性チェック",
        "matrix": "比較",
        "ok": "OK",
        "review": "見直し推奨",
        "revisit": "最も矛盾している比較",
        "sensitivity": "感度分析（重みがどこまで動くと1位が入れ替わるか）",
        "from_to": "重みの変化",
        "overtakes": "逆転する選択肢",
        "robust": "重みを0〜1のどこに動かしても1位は変わらない",
        "robust_p": "確率を0〜1のどこに動かしても1位は変わらない",
        "cost_title": "総コストの比較",
        "horizon": "期間",
        "months": "か月",
        "total": "総コスト",
        "per_month": "月あたり",
        "cheapest": "最安",
        "breakeven_usage": "損益分岐の利用回数（月あたり）",
        "breakeven_horizon": "損益分岐の期間",
        "pair": "組み合わせ",
        "value": "値",
        "cheaper_above": "月{x:.1f}回を超えると{a}が安い",
        "cheaper_below": "月{x:.1f}回未満なら{a}が安い",
        "never": "範囲内では逆転しない",
        "after": "{m}か月目以降は{a}が安い",
        "risk_title": "結果が読めない意思決定",
        "scenario": "シナリオ",
        "prob": "確率",
        "ev": "期待値",
        "worst": "最悪ケース",
        "best": "最良ケース",
        "max_regret": "最大の後悔",
        "rule": "判断ルール",
        "pick": "選ばれる案",
        "rule_ev": "期待値が最大",
        "rule_maximin": "最悪ケースが最もまし（マクシミン）",
        "rule_regret": "最大の後悔が最小（ミニマックス・リグレット）",
        "prob_sens": "確率の感度分析（期待値の1位が入れ替わる点）",
        "prob_change": "確率の変化",
        "no_probs": "確率の指定がないため、期待値は計算していません。",
        "judgment": "判定",
        "note": "メモ",
        "skipped_residual": "省略：固定の残価（residual）は指定期間でしか成り立たないため（annual_depreciationを使う）",
        "note_ci": "目安：C.R. ≦ 0.10 なら許容（Saaty）。教科書によってはC.I. ≦ 0.10を使う。",
    },
}

# Saaty's random consistency index, n = 1..15
RANDOM_INDEX = [0.0, 0.0, 0.0, 0.58, 0.90, 1.12, 1.24, 1.32, 1.41, 1.45,
                1.49, 1.51, 1.48, 1.56, 1.57, 1.59]


class InputError(ValueError):
    """Raised for problems in the user's input, with a readable message."""


# --------------------------------------------------------------------------
# AHP core
# --------------------------------------------------------------------------

def build_matrix(items: list[str], pairs: list[list[Any]], label: str) -> list[list[float]]:
    """Build a reciprocal pairwise matrix from [[a, b, x], ...] meaning
    'a is x times as important/good as b'. x may be < 1. Every pair is required."""
    n = len(items)
    idx = {name: i for i, name in enumerate(items)}
    m = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for entry in pairs:
        if len(entry) != 3:
            raise InputError(f"{label}: each pair must be [a, b, value], got {entry}")
        a, b, x = entry
        if a not in idx or b not in idx:
            raise InputError(f"{label}: unknown name in pair {entry}. Known: {items}")
        if a == b:
            raise InputError(f"{label}: a pair compares an item with itself: {entry}")
        x = float(x)
        if x <= 0:
            raise InputError(f"{label}: comparison values must be > 0, got {entry}")
        i, j = idx[a], idx[b]
        m[i][j] = x
        m[j][i] = 1.0 / x
    missing = [(items[i], items[j]) for i in range(n) for j in range(i + 1, n) if m[i][j] == 0.0]
    if missing:
        shown = ", ".join(f"{a} vs {b}" for a, b in missing[:6])
        more = "" if len(missing) <= 6 else f" (+{len(missing) - 6} more)"
        raise InputError(f"{label}: missing comparisons: {shown}{more}")
    return m


def priority_vector(m: list[list[float]], iters: int = 1000, tol: float = 1e-12) -> tuple[list[float], float]:
    """Principal eigenvector (power method), normalized to sum 1, and lambda_max."""
    n = len(m)
    if n == 1:
        return [1.0], 1.0
    w = [1.0 / n] * n
    for _ in range(iters):
        v = [sum(m[i][j] * w[j] for j in range(n)) for i in range(n)]
        s = sum(v)
        v = [x / s for x in v]
        if max(abs(v[i] - w[i]) for i in range(n)) < tol:
            w = v
            break
        w = v
    aw = [sum(m[i][j] * w[j] for j in range(n)) for i in range(n)]
    lam = sum(aw[i] / w[i] for i in range(n)) / n
    return w, lam


def consistency(m: list[list[float]], w: list[float], lam: float, items: list[str]) -> dict:
    n = len(m)
    ci = (lam - n) / (n - 1) if n > 2 else 0.0
    ri = RANDOM_INDEX[n] if n < len(RANDOM_INDEX) else RANDOM_INDEX[-1]
    cr = ci / ri if ri > 0 else 0.0
    worst = None
    if n > 2:
        best_dev = -1.0
        for i in range(n):
            for j in range(i + 1, n):
                implied = w[i] / w[j]
                dev = abs(math.log(m[i][j]) - math.log(implied))
                if dev > best_dev:
                    best_dev = dev
                    worst = {"a": items[i], "b": items[j], "given": round(m[i][j], 3),
                             "implied": round(implied, 3)}
    return {"ci": round(ci, 4), "cr": round(cr, 4), "acceptable": cr <= 0.10,
            "most_inconsistent": worst if n > 2 and cr > 0.10 else None}


def ahp(items: list[str], pairs: list[list[Any]], label: str) -> dict:
    m = build_matrix(items, pairs, label)
    w, lam = priority_vector(m)
    return {"priorities": dict(zip(items, w)), "consistency": consistency(m, w, lam, items)}


# --------------------------------------------------------------------------
# choose
# --------------------------------------------------------------------------

def _local_scores(crit: dict, options: list[str], name: str,
                  all_options: list[str] | None = None) -> tuple[dict, dict | None]:
    """Return local priorities (sum 1) for one criterion, plus consistency if AHP."""
    if "pairs" in crit:
        # Drop comparisons that involve options already excluded by must/exclude;
        # keep everything else (so typos still raise a clear error).
        dropped = set(all_options or []) - set(options)
        pairs = [p for p in crit["pairs"]
                 if not (isinstance(p, list) and len(p) == 3 and (p[0] in dropped or p[1] in dropped))]
        r = ahp(options, pairs, f"criterion '{name}'")
        return r["priorities"], r["consistency"]
    if "ratings" in crit:
        raw = crit["ratings"]
        direction = crit.get("better", "higher")
    elif "values" in crit:
        raw = crit["values"]
        direction = crit.get("better", "higher")
    else:
        raise InputError(f"criterion '{name}': give 'pairs', 'ratings' or 'values'")
    missing = [o for o in options if o not in raw]
    if missing:
        raise InputError(f"criterion '{name}': no value for {missing}")
    vals = {o: float(raw[o]) for o in options}
    if any(v <= 0 for v in vals.values()):
        raise InputError(f"criterion '{name}': values must be > 0 (ratio scale). "
                         f"For ratings, use a 1-10 scale.")
    if direction == "lower":
        vals = {o: 1.0 / v for o, v in vals.items()}
    elif direction != "higher":
        raise InputError(f"criterion '{name}': 'better' must be 'higher' or 'lower'")
    s = sum(vals.values())
    return {o: v / s for o, v in vals.items()}, None


def _check_must(spec: dict, options: list[str]) -> dict[str, str]:
    """Return {option: reason} for options that fail a must-have condition."""
    out: dict[str, str] = {}
    for rule in spec.get("must", []):
        crit = rule.get("criterion")
        source = next((c for c in spec["criteria"] if c["name"] == crit), None)
        if source is None:
            raise InputError(f"must: unknown criterion '{crit}'")
        raw = source.get("values") or source.get("ratings")
        if raw is None:
            raise InputError(f"must: criterion '{crit}' needs 'values' or 'ratings'")
        for o in options:
            v = float(raw[o])
            if "max" in rule and v > float(rule["max"]):
                out.setdefault(o, f"{crit} {v:g} > {rule['max']}")
            if "min" in rule and v < float(rule["min"]):
                out.setdefault(o, f"{crit} {v:g} < {rule['min']}")
    for o, reason in (spec.get("exclude") or {}).items():
        if o in options:
            out.setdefault(o, reason)
    return out


def linear_sensitivity(weights: dict[str, float], local: dict[str, dict[str, float]],
                       options: list[str]) -> list[dict]:
    """For each criterion k, move its weight to t (others rescaled proportionally)
    and find the nearest t in [0, 1] where the current leader is overtaken.
    Score_j(t) = t*f_kj + (1-t)*R_j is linear in t."""
    def totals(w):
        return {o: sum(w[c] * local[c][o] for c in w) for o in options}
    base = totals(weights)
    leader = max(options, key=lambda o: base[o])
    results = []
    for k, wk in weights.items():
        if wk >= 1.0 - 1e-12 or len(weights) < 2:
            continue
        rest = {o: sum(weights[c] * local[c][o] for c in weights if c != k) / (1 - wk) for o in options}
        best = None
        for m in options:
            if m == leader:
                continue
            dR = rest[m] - rest[leader]
            dF = local[k][m] - local[k][leader]
            denom = dR - dF
            if abs(denom) < 1e-15:
                continue
            t = dR / denom
            # Strictly inside (0, 1): a tie exactly at 0 or 1 is not a change of winner.
            if 1e-9 < t < 1 - 1e-9 and abs(t - wk) > 1e-9:
                if best is None or abs(t - wk) < abs(best["to"] - wk):
                    best = {"criterion": k, "from": round(wk, 4), "to": round(t, 4),
                            "overtaken_by": m}
        results.append(best or {"criterion": k, "from": round(wk, 4), "to": None, "overtaken_by": None})
    results.sort(key=lambda r: abs(r["to"] - r["from"]) if r["to"] is not None else 9)
    return results


def run_choose(spec: dict) -> dict:
    options = list(spec.get("options") or [])
    criteria = spec.get("criteria") or []
    if len(options) < 2:
        raise InputError("choose: give at least 2 options")
    if not criteria:
        raise InputError("choose: give at least 1 criterion")
    names = [c["name"] for c in criteria]
    if len(set(names)) != len(names):
        raise InputError("choose: criterion names must be unique")

    excluded = _check_must(spec, options)
    alive = [o for o in options if o not in excluded]
    if not alive:
        raise InputError("choose: every option fails a must-have condition")

    checks = []
    cw = spec.get("criteria_weights")
    if cw is None or (isinstance(cw, dict) and "pairs" in cw):
        if len(names) == 1:
            weights = {names[0]: 1.0}
        else:
            if cw is None:
                raise InputError("choose: give 'criteria_weights' as {'pairs': [...]} or {'name': weight}")
            r = ahp(names, cw["pairs"], "criteria_weights")
            weights = r["priorities"]
            if len(names) > 2:
                checks.append({"matrix": "criteria_weights", **r["consistency"]})
    else:
        missing = [n for n in names if n not in cw]
        if missing:
            raise InputError(f"criteria_weights: missing {missing}")
        total = sum(float(cw[n]) for n in names)
        if total <= 0:
            raise InputError("criteria_weights: weights must sum to > 0")
        weights = {n: float(cw[n]) / total for n in names}

    local = {}
    for c in criteria:
        scores, cons = _local_scores(c, alive, c["name"], options)
        local[c["name"]] = scores
        if cons is not None and len(alive) > 2:  # 2x2 matrices are always consistent
            checks.append({"matrix": c["name"], **cons})

    totals = {o: sum(weights[n] * local[n][o] for n in names) for o in alive}
    ranking = sorted(alive, key=lambda o: -totals[o])
    sens = linear_sensitivity(weights, local, alive) if len(alive) > 1 else []
    return {
        "type": "choose",
        "weights": {n: round(w, 4) for n, w in weights.items()},
        "local_scores": {n: {o: round(v, 4) for o, v in s.items()} for n, s in local.items()},
        "ranking": [{"rank": i + 1, "option": o, "score": round(totals[o], 4)} for i, o in enumerate(ranking)],
        "excluded": excluded,
        "consistency": checks,
        "sensitivity": sens,
    }


# --------------------------------------------------------------------------
# cost
# --------------------------------------------------------------------------

def _monthly_rate(annual: float) -> float:
    return (1 + annual) ** (1 / 12) - 1


def _annuity(r: float, n: int) -> float:
    """Present value of 1 paid at the end of each month for n months."""
    return float(n) if abs(r) < 1e-15 else (1 - (1 + r) ** (-n)) / r


def option_cost(opt: dict, months: int, uses: float, annual_rate: float) -> float:
    r = _monthly_rate(annual_rate)
    initial = float(opt.get("initial", 0))
    monthly = float(opt.get("monthly", 0)) + float(opt.get("yearly", 0)) / 12
    per_use = float(opt.get("per_use", 0))
    u = float(opt.get("uses_per_month", uses))
    if "residual" in opt:
        residual = float(opt["residual"])
    elif "annual_depreciation" in opt:
        base = float(opt.get("asset_value", initial))
        residual = base * (1 - float(opt["annual_depreciation"])) ** (months / 12)
    else:
        residual = 0.0
    stream = monthly + per_use * u
    return initial + stream * _annuity(r, months) - residual / (1 + r) ** months


def run_cost(spec: dict) -> dict:
    opts = spec.get("options") or []
    if len(opts) < 2:
        raise InputError("cost: give at least 2 options")
    months = int(spec.get("horizon_months", 60))
    if months < 1:
        raise InputError("cost: horizon_months must be >= 1")
    uses = float(spec.get("uses_per_month", 0))
    rate = float(spec.get("discount_rate", 0))
    names = [o["name"] for o in opts]

    totals = {o["name"]: option_cost(o, months, uses, rate) for o in opts}
    order = sorted(names, key=lambda n: totals[n])

    # Break-even usage: cost is linear in uses when every option uses the shared usage.
    be_usage = []
    for i in range(len(opts)):
        for j in range(i + 1, len(opts)):
            a, b = opts[i], opts[j]
            if "uses_per_month" in a or "uses_per_month" in b:
                continue
            ca0, ca1 = option_cost(a, months, 0, rate), option_cost(a, months, 1, rate) - option_cost(a, months, 0, rate)
            cb0, cb1 = option_cost(b, months, 0, rate), option_cost(b, months, 1, rate) - option_cost(b, months, 0, rate)
            if abs(ca1 - cb1) < 1e-12:
                continue
            x = (cb0 - ca0) / (ca1 - cb1)
            if x <= 0:
                continue
            cheaper_above = a["name"] if ca1 < cb1 else b["name"]
            be_usage.append({"a": a["name"], "b": b["name"], "uses_per_month": round(x, 2),
                             "cheaper_above": cheaper_above})

    # Break-even horizon: first month where the ordering of each pair flips.
    max_m = int(spec.get("max_horizon_months", max(months, 240)))
    be_horizon = []
    for i in range(len(opts)):
        for j in range(i + 1, len(opts)):
            a, b = opts[i], opts[j]
            # A fixed residual only holds at the stated horizon, so a scan over
            # other horizons would be misleading. Use annual_depreciation instead.
            if "residual" in a or "residual" in b:
                be_horizon.append({"a": a["name"], "b": b["name"], "month": None,
                                   "cheaper_after": None, "skipped": "fixed residual"})
                continue
            prev = None
            found = None
            for m in range(1, max_m + 1):
                d = option_cost(a, m, uses, rate) - option_cost(b, m, uses, rate)
                sign = d < 0
                if prev is not None and sign != prev:
                    found = {"a": a["name"], "b": b["name"], "month": m,
                             "cheaper_after": a["name"] if sign else b["name"]}
                    break
                prev = sign
            be_horizon.append(found or {"a": a["name"], "b": b["name"], "month": None, "cheaper_after": None})

    return {
        "type": "cost",
        "horizon_months": months,
        "uses_per_month": uses,
        "discount_rate": rate,
        "totals": [{"option": n, "total": round(totals[n]), "per_month": round(totals[n] / months)} for n in order],
        "cheapest": order[0],
        "breakeven_usage": be_usage,
        "breakeven_horizon": be_horizon,
    }


# --------------------------------------------------------------------------
# risk
# --------------------------------------------------------------------------

def run_risk(spec: dict) -> dict:
    states = spec.get("scenarios") or []
    opts = spec.get("options") or []
    if len(states) < 2 or len(opts) < 2:
        raise InputError("risk: give at least 2 scenarios and 2 options")
    sn = [s["name"] for s in states]
    higher = spec.get("better", "higher") == "higher"
    sign = 1.0 if higher else -1.0

    pay = {}
    for o in opts:
        p = o.get("payoffs") or {}
        missing = [s for s in sn if s not in p]
        if missing:
            raise InputError(f"risk: option '{o['name']}' has no payoff for {missing}")
        pay[o["name"]] = {s: float(p[s]) for s in sn}
    names = list(pay)

    has_p = all("p" in s for s in states)
    probs = {s["name"]: float(s["p"]) for s in states} if has_p else None
    if probs is not None:
        tot = sum(probs.values())
        if abs(tot - 1) > 0.01:
            raise InputError(f"risk: probabilities sum to {tot:.3f}, must sum to 1")
        probs = {k: v / tot for k, v in probs.items()}

    best_in_state = {s: max(sign * pay[o][s] for o in names) for s in sn}
    regret = {o: {s: best_in_state[s] - sign * pay[o][s] for s in sn} for o in names}
    rows = []
    for o in names:
        vals = [pay[o][s] for s in sn]
        row = {"option": o,
               "worst": min(vals) if higher else max(vals),
               "best": max(vals) if higher else min(vals),
               "max_regret": round(max(regret[o].values()), 4)}
        if probs:
            row["ev"] = round(sum(probs[s] * pay[o][s] for s in sn), 4)
        rows.append(row)

    picks = {
        "maximin": max(names, key=lambda o: sign * next(r["worst"] for r in rows if r["option"] == o)),
        "minimax_regret": min(names, key=lambda o: max(regret[o].values())),
    }
    sens = []
    if probs:
        picks["expected_value"] = max(names, key=lambda o: sign * next(r["ev"] for r in rows if r["option"] == o))
        local = {s: {o: sign * pay[o][s] for o in names} for s in sn}
        sens = [{"scenario": r["criterion"], "from": r["from"], "to": r["to"], "overtaken_by": r["overtaken_by"]}
                for r in linear_sensitivity(probs, local, names)]
    return {"type": "risk", "better": "higher" if higher else "lower", "probabilities": probs,
            "table": rows, "regret": {o: {s: round(v, 4) for s, v in r.items()} for o, r in regret.items()},
            "picks": picks, "sensitivity": sens}


# --------------------------------------------------------------------------
# Markdown rendering
# --------------------------------------------------------------------------

def _fmt(x: float) -> str:
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:.3f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def _table(head: list[str], rows: list[list[Any]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def md_choose(r: dict, L: dict) -> str:
    parts = [f"## {L['choose_title']}", "", f"### {L['ranking']}",
             _table([L["rank"], L["option"], L["score"]],
                    [[x["rank"], x["option"], f"{x['score']:.3f}"] for x in r["ranking"]])]
    if r["excluded"]:
        parts += ["", f"**{L['excluded']}**: " + "; ".join(f"{o} ({why})" for o, why in r["excluded"].items())]
    parts += ["", f"### {L['weights']}",
              _table([L["criterion"], L["weight"]], [[k, f"{v:.3f}"] for k, v in r["weights"].items()])]
    if r["consistency"]:
        rows = []
        for c in r["consistency"]:
            note = ""
            if c.get("most_inconsistent"):
                w = c["most_inconsistent"]
                note = f"{L['revisit']}: {w['a']} vs {w['b']} ({w['given']} → ~{w['implied']})"
            rows.append([c["matrix"], c["ci"], c["cr"], L["ok"] if c["acceptable"] else L["review"], note])
        parts += ["", f"### {L['consistency']}",
                  _table([L["matrix"], "C.I.", "C.R.", L["judgment"], L["note"]], rows), "", L["note_ci"]]
    if r["sensitivity"]:
        rows = []
        for s in r["sensitivity"]:
            if s["to"] is None:
                rows.append([s["criterion"], f"{s['from']:.2f}", L["robust"]])
            else:
                rows.append([s["criterion"], f"{s['from']:.2f} → {s['to']:.2f}", s["overtaken_by"]])
        parts += ["", f"### {L['sensitivity']}", _table([L["criterion"], L["from_to"], L["overtakes"]], rows)]
    return "\n".join(parts)


def md_cost(r: dict, L: dict) -> str:
    parts = [f"## {L['cost_title']}", "",
             f"{L['horizon']}: {r['horizon_months']} {L['months']}", "",
             _table([L["option"], L["total"], L["per_month"]],
                    [[x["option"], f"{x['total']:,}", f"{x['per_month']:,}"] for x in r["totals"]]),
             "", f"**{L['cheapest']}**: {r['cheapest']}"]
    if r["breakeven_usage"]:
        rows = []
        for b in r["breakeven_usage"]:
            other = b["b"] if b["cheaper_above"] == b["a"] else b["a"]
            rows.append([f"{b['a']} / {b['b']}",
                         L["cheaper_above"].format(a=b["cheaper_above"], x=b["uses_per_month"]) + "; "
                         + L["cheaper_below"].format(a=other, x=b["uses_per_month"])])
        parts += ["", f"### {L['breakeven_usage']}", _table([L["pair"], L["value"]], rows)]
    rows = [[f"{b['a']} / {b['b']}",
             L["skipped_residual"] if b.get("skipped")
             else L["after"].format(a=b["cheaper_after"], m=b["month"]) if b["month"] else L["never"]]
            for b in r["breakeven_horizon"]]
    parts += ["", f"### {L['breakeven_horizon']}", _table([L["pair"], L["value"]], rows)]
    return "\n".join(parts)


def md_risk(r: dict, L: dict) -> str:
    head = [L["option"]] + ([L["ev"]] if r["probabilities"] else []) + [L["worst"], L["best"], L["max_regret"]]
    rows = [[x["option"]] + ([_fmt(x["ev"])] if r["probabilities"] else [])
            + [_fmt(x["worst"]), _fmt(x["best"]), _fmt(x["max_regret"])] for x in r["table"]]
    parts = [f"## {L['risk_title']}", ""]
    if r["probabilities"]:
        parts += [_table([L["scenario"], L["prob"]], [[k, f"{v:.2f}"] for k, v in r["probabilities"].items()]), ""]
    else:
        parts += [L["no_probs"], ""]
    parts += [_table(head, rows), ""]
    picks = []
    if "expected_value" in r["picks"]:
        picks.append([L["rule_ev"], r["picks"]["expected_value"]])
    picks += [[L["rule_maximin"], r["picks"]["maximin"]], [L["rule_regret"], r["picks"]["minimax_regret"]]]
    parts += [_table([L["rule"], L["pick"]], picks)]
    if r["sensitivity"]:
        srows = [[s["scenario"], f"{s['from']:.2f} → {s['to']:.2f}" if s["to"] is not None else "-",
                  s["overtaken_by"] or L["robust_p"]] for s in r["sensitivity"]]
        parts += ["", f"### {L['prob_sens']}", _table([L["scenario"], L["prob_change"], L["overtakes"]], srows)]
    return "\n".join(parts)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

RUNNERS = {"choose": (run_choose, md_choose), "cost": (run_cost, md_cost), "risk": (run_risk, md_risk)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Decision-engineering calculator for everyday decisions.")
    ap.add_argument("command", choices=sorted(RUNNERS))
    ap.add_argument("input", help="JSON input file, or - for stdin")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--lang", choices=["en", "ja"], default=None,
                    help="Output language (default: 'lang' in the input, else en)")
    args = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        spec = json.loads(text)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: could not read input: {e}", file=sys.stderr)
        return 2
    run, render = RUNNERS[args.command]
    try:
        result = run(spec)
    except (InputError, KeyError, TypeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        lang = args.lang or spec.get("lang", "en")
        print(render(result, LABELS.get(lang, LABELS["en"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

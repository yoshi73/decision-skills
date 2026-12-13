---
name: decision-engineering
description: Structured help for everyday decisions using decision-engineering methods (AHP, weighted scoring, total cost of ownership, break-even, expected value, minimax regret, sensitivity analysis). Use when the user is torn between options or asks which to pick, whether to buy or rent, whether to do something now or later, or whether to take a risky step — e.g. choosing a car, apartment, job offer, school, trip, or gadget; buy vs lease vs subscribe; changing jobs or starting a business. Also triggers on 迷っている, どっちがいい, どれにするか, 買うか借りるか, 決められない, 意思決定.
license: MIT
metadata:
  author: yoshi73
  version: "0.2.0"
---

# Decision Engineering

Help the user make a decision they can explain and stand behind. Classify the
decision, collect only the inputs that matter, compute with the script (never by
hand), check how robust the answer is, and hand back a short decision memo. The
user decides; you make the trade-offs visible.

Reply in the user's language. Pass `--lang ja` or `--lang en` to the script.

## Step 1 — Frame the decision

Get these in one short exchange (infer what you can from the conversation):

- **What** is being decided, and **by when**.
- **Options**: at least 2. Suggest adding "wait / do nothing" or "try small first" when it is realistic — it is often the best option and people forget it.
- **Reversibility**: can it be undone cheaply? Reversible decisions deserve less analysis; say so.

## Step 2 — Classify the decision type

| Type | Signals | Command | Reference |
|---|---|---|---|
| **Choose** one of several | "which one", several candidates, many criteria | `choose` | [references/choose.md](references/choose.md) |
| **Cost**: buy vs rent, now vs later | money and usage dominate; ownership vs subscription | `cost` | [references/cost.md](references/cost.md) |
| **Risk**: do it or not, outcome uncertain | "what if it fails", scenarios, career or business moves | `risk` | [references/risk.md](references/risk.md) |

Real decisions often chain: a car purchase is **cost** (own vs car-share) and
then **choose** (which model). Run them in that order and say why. Read only the
reference for the type you are running.

## Step 3 — Collect inputs (draft first, then ask)

- Propose a **draft** for judgments — criterion weights, pairwise comparisons, ratings, probabilities — based on what the user said, label it as a draft, and ask them to correct only what feels wrong. Asked one by one, 8 options × 5 criteria is 150 pairwise questions; nobody finishes that.
- **Facts** (prices, fees, distances) must come from the user or a source you cite. If you estimate, label it as an estimate in the memo. Never invent a number silently. When the user has real records (last 3 months of bills, listings, quotes), use those over any estimate.
- **Compare like for like**: rent for a home of the same size, age and location as the one to buy; the same car class for sharing and owning. Point out a mismatched baseline before computing.
- Keep it small: at most 5 criteria and 5 options for pairwise comparisons. Beyond that, use `ratings` or measured `values` instead of `pairs`.
- Hard requirements ("must be under ¥2M", "must fit 4 golf bags") go in `must`, not in the weights.

## Step 4 — Compute with the script

Write the inputs to a JSON file and run:

```bash
python3 scripts/decide.py choose input.json --lang en      # or: cost, risk
python3 scripts/decide.py choose input.json --format json  # machine-readable
```

Python 3.9+, standard library only. Input schemas are in each reference file.
If the script reports an input error, fix the JSON rather than computing by hand.

## Step 5 — Check robustness before recommending

- **Consistency** (choose): if C.R. > 0.10, show the most inconsistent comparison the script names and ask the user to revisit it. Above 0.15, do not recommend from that matrix.
- **Sensitivity** (choose, risk): report the smallest weight or probability change that flips the winner. A flip within ±0.05 means "too close to call on these numbers" — say so and name what would settle it.
- **Rules disagree** (risk): when expected value, maximin and minimax regret pick different options, explain that this is a question of risk appetite, not arithmetic, and tie it to reversibility and the user's stated situation.
- **Break-even** (cost): translate the break-even usage, month or sweep value into the user's life ("cheaper only if you drive more than 7 times a month", "renting wins above a 2.4% loan rate"). If the user's usage is close to the break-even, say the money is a wash and the decision rests on non-monetary value.

## Step 6 — Hand back a decision memo

Use [assets/memo-template.md](assets/memo-template.md). Keep it to one screen:
the recommendation, why, what would change it, open questions, and the next
action. Put the script's tables in an appendix, not the main text.

## Boundaries

- The output supports the user's judgment; it does not replace it. For money, legal or medical decisions, add one line that this is not professional advice.
- Do not score or rank real people from the user's personal life (dates, partners, friends, family). Offer instead to clarify the user's own values and priorities, which needs no one else's data.
- If the user is anxious or the decision is emotionally heavy, slow down: framing and values come before numbers.

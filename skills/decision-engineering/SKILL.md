---
name: decision-engineering
description: Structured help for work and life decisions using decision-engineering methods (AHP, weighted scoring, total cost of ownership, break-even, expected value, minimax regret, sensitivity analysis). Use when the user is torn between options or asks which to pick, whether to buy, rent or subscribe, whether to build or outsource, or whether to take a risky step — e.g. choosing a job offer, a software tool or vendor, an apartment, a school or a course; rent vs buy a home; SaaS vs in-house; launch now vs pilot first; changing jobs or starting a business. Also triggers on 迷っている, どっちがいい, どれにするか, 買うか借りるか, 外注か内製か, 決められない, 意思決定.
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
- **Options**: at least 2. Always keep the **status quo** ("stay", "keep what we have") as the baseline, so a new option has to beat something real rather than nothing. Suggest **"try small first"** when it exists (a trial, a pilot, a single course before a full degree, two weeks before a year): it buys information before committing and often wins.
- **Reversibility**: can it be undone cheaply? Reversible decisions deserve less analysis; say so.
- **What the user is really optimizing.** If they have stated goals or priorities before, check the criteria against them. Criteria that quietly contradict the goal, or that every option scores the same on, should be raised before any numbers.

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
- Hard requirements ("must be under ¥2M", "must be remote-friendly") go in `must`, not in the weights.
- **Audit the criteria** before weighting: merge two criteria that measure the same thing (price and monthly payment), and watch for one that is the hidden opposite of another (a fast-growing company and a calm workload). If adding or dropping a criterion would change the winner, say so: the list of criteria is itself a judgment.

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
the recommendation with a plain confidence ("about 70% sure"), why, what would
change it, open questions, and the next action. Put the script's tables in an
appendix, not the main text.

Turn the sensitivity results into **switch conditions** the user can check
later: "If the offer turns out to be mostly stock, or the role is really sales,
stay instead." Add a **review date** when the decision depends on something that
will become known (an earnings report, three months of usage, a trial).

Write for a busy person who is not a statistician: lead with the answer and the
reason in everyday words; name a method only in brackets after saying what it does.

## Boundaries

- The output supports the user's judgment; it does not replace it. For money, legal or medical decisions, add one line that this is not professional advice.
- Do not score or rank real people from the user's personal life (dates, partners, friends, family). Offer instead to clarify the user's own values and priorities, which needs no one else's data.
- If the user is anxious or the decision is emotionally heavy, slow down: framing and values come before numbers.

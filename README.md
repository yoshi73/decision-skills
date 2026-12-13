# decision-skills

**English** | [日本語](README.ja.md)

An [Agent Skill](https://agentskills.io) that helps people make everyday decisions
with the methods of decision engineering — and shows the math instead of guessing.

**[▶ Try the live demo](https://yoshi73.github.io/decision-skills/)** — no install, runs in your browser.

![Demo: pairwise sliders flip the winner, a contradiction is flagged, break-even charts and decision rules](docs/demo-en.gif)

"Which apartment should I rent?" "Buy a car or keep car-sharing?" "Should I quit
my job to start a company?" Ask your agent, and this skill will:

1. **Classify the decision** — choose one of several, buy vs rent, or a risky step.
2. **Draft the inputs for you** — weights, pairwise comparisons, probabilities — so you only correct what feels wrong.
3. **Compute with a script, not by eye** — AHP with a consistency check, total cost of ownership with loans and resale, expected value and regret.
4. **Test how robust the answer is** — how far a weight, probability, usage level or loan rate must move before the winner changes.
5. **Hand back a one-screen decision memo** — recommendation, why, what would change it, next action.

## Why another decision skill?

Most decision skills build a weighted pros-and-cons table for every question.
Real decisions come in different shapes, and each shape has a method that fits:

| Decision type | Examples | Method | Command |
|---|---|---|---|
| **Choose** one of several | car, apartment, job offer, school | AHP (Saaty) + weighted scoring, consistency ratio, weight sensitivity | `choose` |
| **Cost**: buy vs rent, now vs later | own vs car-share, rent vs buy a home | Total cost of ownership with loans, resale and selling costs; break-even usage, horizon and any input (e.g. loan rate) | `cost` |
| **Risk**: do it or not | change jobs, start a business | Payoff table, expected value, maximin, minimax regret, probability sensitivity | `risk` |

What it does that a plain prompt usually does not:

- **Catches contradictions.** If you say A > B, B > C and C > A, it computes the consistency ratio and names the judgment to revisit.
- **Tells you when it's too close to call.** "The suburb takes the lead if *space* goes from 0.22 to 0.32" is more useful than one score.
- **Finds the tipping point.** "Buying beats car-sharing above 7 trips a month." "Renting wins above a 2.4% mortgage rate."
- **Keeps money and feelings apart.** Non-monetary value ("I like having my own car") is entered separately, so you can see how much of the answer is money and how much is preference.
- **Separates facts from judgments, and compares like for like.** Prices come from you or a source; estimates are labelled; rent is compared with a home of the same size, age and location.

## Where it came from

The methods are textbook operations research, from my management-engineering
(経営工学) studies. The skill grew out of using them on my own decisions with an AI
assistant, and each one taught a rule that is now in the skill:

- **Choosing a job offer with AHP.** 8 companies × 5 criteria meant 150 pairwise
  comparisons. Nobody finishes that, so the skill drafts the comparisons from the
  conversation and you correct only what feels wrong.
- **Buying a car vs car-sharing.** The answer flipped when the usage assumption
  changed from "a full day twice a week" to "golf once a month", and the cost of
  sharing had to be corrected twice before real bills settled it. Hence break-even
  usage, "use your actual bills", and a separate field for what owning is worth to you.
- **Renting vs buying a home.** The first comparison used a rent that didn't match
  the home being bought. Hence "compare like for like", loans with balances owed at
  sale, and a sweep that finds the break-even mortgage rate.

## Install

**Any agent that supports Agent Skills** (Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot, and more), via the [skills CLI](https://skills.sh):

```bash
npx skills add yoshi73/decision-skills
```

**Claude Code** plugin marketplace:

```
/plugin marketplace add yoshi73/decision-skills
/plugin install decision-engineering@decision-skills
```

**Claude apps (claude.ai / desktop)**: download `decision-engineering.zip` from
[Releases](../../releases) and upload it as a custom skill
([how to](https://support.claude.com/en/articles/12512180-using-skills-in-claude)).

**Manual**: copy `skills/decision-engineering/` into your agent's skills folder
(e.g. `~/.claude/skills/` or `~/.codex/skills/`).

Then just ask: *"I can't decide between these three apartments…"*

## Use the calculator directly

The script is standalone (Python 3.9+, standard library only):

```bash
python3 skills/decision-engineering/scripts/decide.py choose examples/apartment-choose.en.json
python3 skills/decision-engineering/scripts/decide.py cost   examples/rent-vs-buy-cost.en.json
python3 skills/decision-engineering/scripts/decide.py risk   examples/startup-risk.en.json --format json
```

Input schemas: [choose](skills/decision-engineering/references/choose.md) ·
[cost](skills/decision-engineering/references/cost.md) ·
[risk](skills/decision-engineering/references/risk.md)

## Repository layout

```
skills/decision-engineering/
├── SKILL.md            # workflow the agent follows
├── scripts/decide.py   # the calculator (AHP, TCO, payoff analysis)
├── references/         # method notes, input schemas, lessons; loaded on demand
└── assets/             # decision memo template (EN / JA)
docs/                   # browser demo (GitHub Pages): decide.js is a port of decide.py
examples/               # fictional inputs, EN and JA (also the demo's presets)
tests/                  # unit tests + Python/JS parity, run in CI
tools/                  # builds docs/presets.js from examples/
```

## Roadmap

From the same toolbox of decision methods:

- `allocate` — split limited time or money across options (linear programming)
- `vote` — group decisions such as where friends go on a trip (Borda count, Condorcet)
- `efficiency` — compare options that turn several inputs into several outputs (DEA), e.g. side projects or videos
- Multi-level AHP — criteria grouped under goals (e.g. "career" and "life")

## About

Built by yoshi73, a presales solutions engineer with a background in
management engineering and decision engineering.
This is a thinking aid, not financial, legal or medical advice.

## License

[MIT](LICENSE)

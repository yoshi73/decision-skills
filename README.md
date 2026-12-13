# decision-skills

**English** | [日本語](README.ja.md)

An [Agent Skill](https://agentskills.io) that helps people make everyday decisions
with the methods of decision engineering — and shows the math instead of guessing.

"Which car should I buy?" "Should I keep renting?" "Should I quit my job to start
a company?" Ask your agent, and this skill will:

1. **Classify the decision** — choose one of several, buy vs rent, or a risky step.
2. **Draft the inputs for you** — weights, pairwise comparisons, probabilities — so you only correct what feels wrong.
3. **Compute with a script, not by eye** — AHP with a consistency check, total cost of ownership, expected value and regret.
4. **Test how robust the answer is** — how far a weight or probability must move before the winner changes.
5. **Hand back a one-screen decision memo** — recommendation, why, what would change it, next action.

## Why another decision skill?

Most decision skills build a weighted pros-and-cons table for every question.
Real decisions come in different shapes, and each shape has a method that fits:

| Decision type | Examples | Method | Command |
|---|---|---|---|
| **Choose** one of several | car, apartment, job offer, school | AHP (Saaty) + weighted scoring, consistency ratio, weight sensitivity | `choose` |
| **Cost**: buy vs rent, now vs later | own vs car-share, home gym vs membership | Total cost of ownership, break-even usage, break-even horizon, discounting | `cost` |
| **Risk**: do it or not | change jobs, start a business, move abroad | Payoff table, expected value, maximin, minimax regret, probability sensitivity | `risk` |

Other things it does that a plain prompt usually does not:

- **Catches contradictions.** If you say A > B, B > C and C > A, it computes the consistency ratio and names the judgment to revisit.
- **Tells you when it's too close to call.** "The winner flips if *space* goes from 0.20 to 0.40" is more useful than a single score.
- **Separates facts from judgments.** Prices come from you or a source; estimates are labelled.
- **Shows when the rules disagree.** If expected value says "quit" but regret says "side project first", it explains that this is about risk appetite, not arithmetic.

## Example

`examples/startup-risk.en.json` — quit now, keep the job, or build on the side first?

```
| Option             | Expected value | Worst case | Best case | Max regret |
|--------------------|----------------|------------|-----------|------------|
| Quit now           | 66             | -90        | 600       | 210        |
| Keep job           | 120            | 120        | 120       | 480        |
| Side project first | 150.5          | 90         | 400       | 200        |

| Rule                              | Pick               |
|-----------------------------------|--------------------|
| Highest expected value            | Side project first |
| Best worst case (maximin)         | Keep job           |
| Least max regret (minimax regret) | Side project first |

Probability sensitivity: if "Product takes off" falls from 0.15 to 0.05,
"Keep job" takes the lead on expected value.
```

All numbers in `examples/` are fictional.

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
python3 skills/decision-engineering/scripts/decide.py cost   examples/home-gym-cost.en.json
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
├── references/         # method notes and input schemas, loaded on demand
└── assets/             # decision memo template (EN / JA)
examples/               # fictional inputs, EN and JA
tests/                  # unit tests, run in CI
```

## Roadmap

- `allocate` — split limited time or money across options (linear programming)
- `vote` — group decisions such as where friends go on a trip (Borda count, Condorcet)

## About

Built by yoshi73, a presales solutions engineer with a background in
management engineering (経営工学) and decision engineering. The methods are
textbook operations research; the aim is to make them usable for the decisions
people actually face.

This is a thinking aid, not financial, legal or medical advice.

## License

[MIT](LICENSE)

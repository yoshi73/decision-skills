# decision-skills: a better way to decide, with your AI

**English** | [日本語](README.ja.md)

Which job offer to take. Which tool your team should adopt. Rent or buy. Launch now or pilot first.
Ask an AI and you usually get a pros-and-cons list and "it depends on your priorities".
This agent skill brings the methods of decision engineering to those questions — and shows the math instead of guessing.

**[▶ Try the live demo](https://yoshi73.github.io/decision-skills/)** — no install, takes a minute.

![Demo: weight sliders flip the winner, a contradiction is flagged, tipping points and three ways to decide](docs/demo-en.gif)

## Questions it helps with

- Three job offers: the best salary is at C, the best growth at B, the most stability at A.
- Two tools look equally good for the team.
- Subscribe to a SaaS, outsource the build, or build it ourselves?
- Launch the new service nationwide, or pilot it in one region first?
- Keep renting, or buy?

## What a conversation looks like

(Fictional example.)

> **You**: I have three offers. A is a large, stable manufacturer. B is a growing SaaS company where I'd learn a lot. C is a global consultancy with the highest salary. Only B is remote-friendly.
>
> **AI**: This is a "choose one" decision. From what you said, here's a draft of what matters to you:
> room to grow 36%, flexibility 33%, salary 16%, stability 15%.
> Correct anything that feels off.
>
> **You**: Looks about right.
>
> **AI**: B comes first (B 0.39, A 0.30, C 0.30).
> But **if stability's weight rises from 15% to 37%, A takes the lead.** If stability matters more than anything right now, A is a fair choice.
>
> **Recommendation**: B (about 70% sure)
> **Switch if**: stability becomes your top priority → A
> **Next step**: ask B about its latest funding round and staff turnover

It doesn't stop at a score: it tells you **what would change the answer** and **what to check next**.

## How it differs from just asking an AI

1. **It identifies the kind of decision** — choosing, buy-vs-rent, or do-it-or-not — and uses the method that fits.
2. **It drafts the weights; you only correct them.** No answering "how much more does A matter than B?" dozens of times.
3. **It computes with a program,** not by eyeballing numbers.
4. **It shows what would change the answer.** If it's too close to call, it says so and names what would settle it.
5. **It catches contradictions** like "A over B, B over C, but C over A", and says which judgment to revisit.
6. **It always compares against "stay as we are" and "try small first".** A new option has to beat the status quo; a trial or pilot buys information before you commit.

## Three kinds of decisions

| Kind | Examples | What you get |
|---|---|---|
| **Choose one** | job offers, tools, apartments, schools | ranking, consistency check, what would flip the winner |
| **Buy, rent, build or outsource** | rent vs buy, SaaS vs outsource vs in-house, subscription vs one-off | total cost over the period, tipping points (usage, time, price, interest rate) |
| **Do it or not** | a launch, a job move, a side business, a startup | three ways to decide (best on average, least bad worst case, least regret), how far the odds must move |

## Examples (all numbers fictional)

**Choosing a work tool**: the standard tool X and the feature-rich Z are nearly tied (0.357 vs 0.353). The skill says the numbers can't settle it and suggests trialling both for ease of use — the deciding factor.

**Subscribe, outsource or build**: over 5 years the SaaS is cheapest ($93k). But **if its price rises from $1,500 to above $1,950 a month, outsourcing wins** — a concrete reason to check the price-increase clause before signing.

**Launch nationwide or pilot first**: "best on average" and "least regret" both pick the pilot; "least bad worst case" says don't launch. When the rules disagree, it's about risk appetite, not arithmetic. And **if the chance of weak demand falls below 26% (from 30%), launching nationwide becomes best on average** — that's the number market research should pin down.

**Rent or buy**: for a comparable home sold after 10 years, buying is about $45k cheaper at a 1.5% mortgage rate — but **above 2.41%, renting wins**.

## Where it came from

The methods are textbook decision science from my management-engineering degree. I've used them on my own decisions with an AI assistant, and each time something went wrong it became a rule in this skill:

- **Choosing among job offers**: 8 companies × 5 criteria is 150 pairwise questions. Nobody finishes that — so **the AI drafts the judgments and you correct them**.
- **Picking an online MBA**: comparing 19 programs on 12 criteria, adding just two criteria changed the winner. **The choice of criteria is itself a judgment**, so the skill audits the criteria and tells you when adding or dropping one would change the answer.
- **My job-search criteria**: four criteria I had settled on quietly contradicted values I'd stated earlier. **Criteria are checked against your actual goal** before any numbers.
- **Buying a car vs car-sharing**: correcting one usage assumption flipped the answer. Hence **real bills over estimates, and always a tipping point**.
- **Renting vs buying**: the first comparison used rent for a different kind of home. Hence **compare like for like**.
- **A year off vs two weeks of leave; an MBA vs a single course; switching jobs vs trying the product first**: each time, **the "try small first" option** was the sensible answer.

## Install

**Any agent that supports Agent Skills** (Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and more):

```bash
npx skills add yoshi73/decision-skills
```

**Claude Code** plugin:

```
/plugin marketplace add yoshi73/decision-skills
/plugin install decision-engineering@decision-skills
```

**Claude apps (claude.ai / desktop)**: download `decision-engineering.zip` from
[Releases](../../releases) and upload it as a custom skill
([how to](https://support.claude.com/en/articles/12512180-using-skills-in-claude)).

Then just say: *"I can't decide between…"*

## Under the hood (for engineers)

- **Methods**: AHP (pairwise comparison, principal eigenvector, consistency ratio), weighted scoring, total cost of ownership (loans, resale, present value), break-even search (bisection), expected value, maximin, minimax regret, weight and probability sensitivity.
- **Calculator**: `skills/decision-engineering/scripts/decide.py` (Python 3.9+, standard library only). The agent writes the inputs to JSON and runs it.
- **Demo**: a single HTML page in `docs/`. Its engine `decide.js` is a port of `decide.py`; tests check both give the same numbers. Demo presets are generated from `examples/`.

```bash
python3 skills/decision-engineering/scripts/decide.py choose examples/job-offer-choose.en.json
python3 skills/decision-engineering/scripts/decide.py cost   examples/build-or-buy-cost.en.json
python3 skills/decision-engineering/scripts/decide.py risk   examples/rollout-risk.en.json
```

Input schemas: [choose](skills/decision-engineering/references/choose.md) ·
[cost](skills/decision-engineering/references/cost.md) ·
[risk](skills/decision-engineering/references/risk.md)

## Roadmap

- Allocating limited time or budget (linear programming)
- Group decisions — team priorities, where friends go on a trip (Borda count, Condorcet)
- Comparing efficiency when options have several inputs and outputs (DEA), e.g. initiatives or stores
- Multi-level AHP — criteria grouped under goals such as "career" and "life"

## About

Built by yoshi73, a presales solutions engineer with a background in management engineering.
This is a thinking aid, not financial, legal or medical advice.

## License

[MIT](LICENSE)

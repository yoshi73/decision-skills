# Risk: do it or not, when the outcome is uncertain

Methods: a payoff table (options × scenarios), evaluated with three decision
rules — expected value, maximin (best worst case) and minimax regret — plus
probability sensitivity for the expected-value leader.

## Input schema

```json
{
  "lang": "en",
  "question": "Change jobs now, stay, or test on the side first? (satisfaction in 5 years, 0-100)",
  "better": "higher",
  "scenarios": [
    {"name": "New company grows", "p": 0.4},
    {"name": "Status quo", "p": 0.4},
    {"name": "New company struggles", "p": 0.2}
  ],
  "options": [
    {"name": "Stay", "payoffs": {"New company grows": 55, "Status quo": 60, "New company struggles": 60}},
    {"name": "Move", "payoffs": {"New company grows": 90, "Status quo": 65, "New company struggles": 30}}
  ]
}
```

- Payoffs can be money, or a 0–100 score when the outcome is not only money
  (satisfaction, career value). Use one unit for the whole table.
- `"better": "lower"` for costs or losses.
- Probabilities are optional. Without them, only maximin and minimax regret run.
  They must sum to 1 when given.

## Drafting scenarios and probabilities

- 2–4 scenarios that differ in what matters for this decision ("product takes
  off / modest traction / no traction"), not a long list of everything that
  could happen.
- Elicit probabilities with plain questions: "Out of 10 people in your position,
  how many would see this happen?" Round to 0.05.
- Suggest a "try small first" option when one exists (side project, trial
  period, rent before buying). It often wins on regret because it buys
  information before committing.

## Reading the output

| Rule | Picks the option that... | Fits when |
|---|---|---|
| Expected value | is best on average | the decision repeats, or the downside is affordable |
| Maximin | has the least bad worst case | the worst case would be hard to recover from |
| Minimax regret | you would regret least, whatever happens | the user is worried about "what if I had..." |

When the rules agree, the decision is robust. When they disagree, the choice
depends on risk appetite: name the trade-off in one sentence and connect it to
reversibility and the user's situation (savings, dependants, age, other
options). Do not pick for them on arithmetic alone.

**Probability sensitivity** shows how far each probability must move (others
rescaled proportionally) before another option leads on expected value. If a
shift of 0.05 flips it, say the numbers cannot settle it and ask what
information would narrow the probability.

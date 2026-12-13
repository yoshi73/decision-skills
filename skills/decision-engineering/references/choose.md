# Choose one of several options

Methods: AHP (Analytic Hierarchy Process, Saaty) for judgments, weighted
scoring for measured data, both combined in one additive model. Each
criterion's scores are normalized to sum to 1 across options (AHP's
distributive mode), then combined with the criterion weights.

## Input schema

```json
{
  "lang": "en",
  "question": "Which apartment should I rent?",
  "options": ["A", "B", "C"],
  "criteria": [
    {"name": "Rent", "values": {"A": 1450, "B": 1100, "C": 1600}, "better": "lower"},
    {"name": "Light", "ratings": {"A": 8, "B": 6, "C": 7}},
    {"name": "Vibe", "pairs": [["A", "B", 3], ["A", "C", 2], ["C", "B", 2]]}
  ],
  "criteria_weights": {"pairs": [["Rent", "Light", 3], ["Rent", "Vibe", 2], ["Vibe", "Light", 2]]},
  "must": [{"criterion": "Rent", "max": 1700}],
  "exclude": {"C": "landlord does not allow pets"}
}
```

Each criterion takes exactly one of:

| Field | Use when | Notes |
|---|---|---|
| `values` | You have a measured number (price, minutes, m², km/L) | Ratio scale, must be > 0. `"better": "lower"` uses reciprocals, so half the price scores twice as well. |
| `ratings` | A quick 1–10 gut score is enough | Must be > 0. Treated as a ratio scale, so 8 counts as twice 4. |
| `pairs` | The judgment is subtle and you want a consistency check | Every pair once: `[a, b, x]` means a is x times as good as b. Use x < 1 or swap the order for the reverse. |

`criteria_weights` is either `{"pairs": [...]}` (AHP over criteria, with a
consistency check) or direct weights `{"Rent": 4, "Light": 2, ...}` (normalized
automatically).

`must` removes options that break a hard limit (`min` / `max` on a `values` or
`ratings` criterion). `exclude` removes options for a stated reason.

## Pairwise scale (Saaty 1–9)

| Value | Meaning | 意味 |
|---|---|---|
| 1 | Equal | 同じくらい |
| 3 | Moderately more | やや重要／やや良い |
| 5 | Strongly more | かなり重要／かなり良い |
| 7 | Very strongly more | 非常に重要 |
| 9 | Extremely more | 極めて重要 |
| 2, 4, 6, 8 | In between | 中間 |

When drafting comparisons for the user, start from what they said ("price
matters most, then safety") and keep drafts mild (2–5). Extreme values are
rarely meant literally.

## Reading the output

- **Ranking**: total scores sum to 1. Differences under ~0.03 are noise.
- **Consistency**: C.I. = (λmax − n)/(n − 1); C.R. = C.I. / random index.
  C.R. ≤ 0.10 is Saaty's threshold; some Japanese textbooks use C.I. ≤ 0.10.
  When C.R. is too high, the script names the comparison furthest from what the
  rest of the matrix implies, e.g. `Rent vs Vibe (5 → ~1.4)`. Ask about that one.
- **Sensitivity**: for each criterion, the weight at which the current winner is
  overtaken (other weights rescaled proportionally). A small move means the
  result depends on a judgment the user should double-check. "No change" means
  the result is robust to that criterion.

## Pitfalls to mention when relevant

- Double counting: "price" and "monthly payment" measure the same thing. Merge them.
- Dominated options (worse on every criterion) can be dropped up front.
- Adding or removing an option can reorder the others in additive models (rank
  reversal). If the user adds an option late, rerun and point out any reordering.

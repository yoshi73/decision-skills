# Cost: buy vs rent, own vs subscribe, now vs later

Method: total cost of ownership (TCO) over a horizon, optionally discounted,
with loans, resale and selling costs, plus three break-even analyses: usage per
month, horizon in months, and any input you choose (a "sweep", e.g. the loan
rate at which buying stops paying off).

## Input schema

```json
{
  "lang": "en",
  "question": "Keep renting or buy the same kind of home? (sell after 10 years)",
  "horizon_months": 120,
  "uses_per_month": 0,
  "discount_rate": 0.0,
  "options": [
    {"name": "Buy", "initial": 102000, "monthly": 540,
     "loan": {"amount": 540000, "rate": 0.015, "years": 35},
     "asset_value": 600000, "annual_depreciation": 0.0, "sell_cost_rate": 0.04, "credits": 20000},
    {"name": "Rent", "monthly": 1900}
  ],
  "sweep": {"option": "Buy", "field": "loan.rate", "from": 0.005, "to": 0.035, "steps": 30}
}
```

| Field | Meaning |
|---|---|
| `horizon_months` | Comparison period (default 60). |
| `uses_per_month` | Shared usage level (trips, visits). An option may override it with its own `uses_per_month`. |
| `discount_rate` | Annual rate for present value (default 0). Use ~0.02–0.05 if money now matters more than money later. |
| `initial` | One-time cost at the start: price paid in cash, or down payment + fees when there is a loan. |
| `monthly` / `yearly` | Fixed recurring costs (insurance, parking, management fee, tax). Yearly is spread over months. |
| `per_use` | Cost per use (fuel, booking fee, ticket). |
| `loan` | `{amount, rate, years}`: level monthly payments (annuity). Payments during the horizon are counted, and the balance still owed is repaid from the sale at the end. |
| `annual_depreciation` + `asset_value` | Resale value at the end = asset_value × (1 − rate)^years. `asset_value` defaults to `initial`; set it when resale differs from what you paid (fees, installation, or a home price bought with a loan). Use 0 for a flat price and a negative rate for appreciation. |
| `residual` | A fixed resale value at the stated horizon. The break-even horizon scan is skipped for that option, because a fixed value is only true at one horizon. |
| `sell_cost_rate` | Share of the resale value lost when selling (agent fees ≈ 0.03–0.04 for a home). |
| `credits` | Money received over the horizon (subsidies, mortgage tax credits). |
| `value_per_month` | The user's own money value for non-monetary benefits (no booking, gear stays in the car). Reported separately: totals are shown with and without it. Only use a figure the user states. |
| `sweep` | Vary one input and find where the cheapest option switches. With `option`, `field` is that option's field (dotted for nested: `loan.rate`). Without `option`, `field` is `uses_per_month`, `horizon_months` or `discount_rate`. |

## Reading the output

- **Total / per month**: cost over the horizon after resale and loan balance.
  With `value_per_month`, a "money only" column is added and the memo must say
  which view the recommendation uses.
- **Break-even usage**: the usage at which two options cost the same. Translate
  it into the user's life ("buying wins only above 7 trips a month").
- **Break-even horizon**: the first month after which the order of two options
  flips. "None in range" means one is cheaper at every horizon up to 240 months.
- **Sweep**: the value at which the cheapest option switches, e.g. "renting
  becomes cheaper above a 2.4% loan rate". Use it for the input the user is least
  sure about.

## Lessons from real decisions

- **Usage assumptions decide most own-vs-share questions.** Two plausible usage
  patterns can flip the answer. Ask how often, then show the break-even usage.
  When the user already uses the service, use their **actual bills for the last
  2–3 months**, not a guess; suggest measuring for 3 months if there is no record.
- **Compare like for like.** Rent for the same size, age and distance to the
  station as the home being bought; the same car class for share and ownership.
  A mismatched baseline produces a confident wrong answer.
- **Don't double count a loan.** If the purchase price is already in `initial`
  or in the depreciation, do not also add the full loan payment. Either model the
  loan with `loan` (and put only the down payment and fees in `initial`), or pay
  cash in the model and add only the interest.
- **Fees don't come back.** Registration, inspection, brokerage and closing costs
  belong in `initial` but not in `asset_value`.
- **Ownership has hidden costs and hidden savings.** Repairs, tyres, time spent on
  maintenance and the risk of damage on one side; cheaper bulk shopping or fewer
  taxis on the other. Ask, put figures the user accepts into `monthly`, and keep
  feelings ("I like having my own car") in `value_per_month`, so the user can see
  how much of the answer is money and how much is preference.
- **Check facts.** Prices, fees and tax amounts change. Use the user's documents or
  a cited source; label anything else as an estimate. Japanese variable-rate
  mortgages often keep the payment fixed for 5 years (and cap increases at 125%),
  but interest still accrues: the sweep on `loan.rate` shows the real exposure.

Money is rarely the whole story. If the user also cares about convenience,
status or flexibility, run `choose` afterwards with cost as one criterion.

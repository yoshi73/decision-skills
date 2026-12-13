# Cost: buy vs rent, own vs subscribe, now vs later

Method: total cost of ownership (TCO) over a horizon, optionally discounted,
plus two break-even analyses: usage per month and horizon in months.

## Input schema

```json
{
  "lang": "en",
  "question": "Buy a car or keep car-sharing? (5 years)",
  "horizon_months": 60,
  "uses_per_month": 6,
  "discount_rate": 0.0,
  "options": [
    {"name": "Buy used", "initial": 13000, "monthly": 250, "yearly": 800, "per_use": 15,
     "asset_value": 13000, "annual_depreciation": 0.15},
    {"name": "Car share", "monthly": 9, "per_use": 55},
    {"name": "Lease", "monthly": 390, "per_use": 15}
  ]
}
```

| Field | Meaning |
|---|---|
| `horizon_months` | Comparison period (default 60). |
| `uses_per_month` | Shared usage level (trips, visits). An option may override it with its own `uses_per_month`. |
| `discount_rate` | Annual rate for present value (default 0). Use ~0.02–0.05 if money now matters more than money later. |
| `initial` | One-time cost at the start (price, down payment, fees, setup). |
| `monthly` / `yearly` | Fixed recurring costs (insurance, parking, membership, tax). Yearly is spread over months. |
| `per_use` | Cost per use (fuel, booking fee, ticket). |
| `annual_depreciation` + `asset_value` | Resale value at the end = asset_value × (1 − rate)^years. `asset_value` defaults to `initial`; set it lower when resale is worth less than what you paid (fees, installation). |
| `residual` | A fixed resale value at the stated horizon. The break-even horizon scan is skipped for that option, because a fixed value is only true at one horizon. |

## Reading the output

- **Total / per month**: cost over the horizon after subtracting resale value.
- **Break-even usage**: the usage at which two options cost the same. Only for
  options that share `uses_per_month`. Translate it into the user's life.
- **Break-even horizon**: the first month after which the order of two options
  flips. "None in range" means one is cheaper at every horizon up to 240 months.

## Checklist of costs people forget

- Ownership: insurance, parking, inspections, tax, maintenance, tires, depreciation, financing interest.
- Subscriptions: price increases, minimum terms, cancellation fees.
- Both: your time (travel to the gym, booking hassle) if the user says it matters — add it as a `per_use` cost at the user's own hourly value, labelled as such.

Money is rarely the whole story. If the user also cares about convenience,
status or flexibility, run `choose` afterwards with cost as one criterion.

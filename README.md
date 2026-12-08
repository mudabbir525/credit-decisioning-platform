# Credit Decisioning Platform

A small lending engine with three parts: a **readable scorecard** that decides an application and explains why in plain English, a **monitoring page** that shows when the model stops being trustworthy, and a **React front end** to try it all. Applications can be in GBP, INR, USD, EUR and other currencies; they are converted to pounds first.

**Live demo:** https://credit-decisioning-platform.vercel.app

All data is synthetic. The project shows the method, not real lending performance.

## What it does

- **Decides** an application: approve, refer to a person, or decline.
- **Explains** the decision: the three biggest reasons in plain English, and which single change would be enough to be approved.
- **Shows the whole model.** The scorecard page lists every band and the points it earns, with the default rate seen in the training data.
- **Watches itself.** A twelve-month history compares incoming applicants with the training population (Population Stability Index) and tracks Gini, predicted versus actual defaults and the approval rate. A simulated downturn starts in month 6, and the page turns amber in month 8 and red in month 10.
- **Keeps an audit trail.** The FastAPI service stores every decision, its inputs and its reasons in SQLite and answers portfolio questions in SQL.

## How the pieces connect

```
 React (Vite)  ──►  /api/decide      ┐
 web/               /api/model       ├─ Python functions on Vercel ──► decisioning/ (pure Python engine)
                    /api/monitoring  ┘                                     │
                                                                          ├─ scorecard.py   points table lookup
 FastAPI service (service/) ──► SQLite audit log ───────────────────────►├─ policy.py      approve / refer / decline
                                                                          ├─ reasons.py     plain-English reasons
 training/  (pandas, scikit-learn) ──► decisioning/model.json            ├─ fx.py          currency conversion
                                   └─► decisioning/monitoring.json       └─ monitoring.py  PSI, Gini, KS
```

The trained model is only a JSON table of points, so the live functions need no machine-learning libraries.

## Results (hold-out set of 10,000 applicants)

| Measure | Value |
|---|---|
| Gini | 0.556 |
| KS | 0.427 |
| Gradient-boosting challenger Gini | 0.565 |
| Approval rate | 53.9% |
| Default rate among approved | 3.3% (9.3% overall) |

The complex model is barely better than the scorecard, so the scorecard wins because it can be explained line by line.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-full.txt
pytest                                   # 31 tests

python -m training.train                 # retrain: rewrites decisioning/model.json and monitoring.json
python scripts/dev_server.py             # API on http://127.0.0.1:8000

cd web && npm install && npm run dev     # React app on http://localhost:5173
npm test                                 # front-end tests

uvicorn service.main:app --reload        # FastAPI service with the SQLite audit log
docker build -t decisioning . && docker run -p 8080:8080 -v decisions:/data decisioning
```

## Try the API

```bash
curl -X POST http://127.0.0.1:8000/api/decide -H 'Content-Type: application/json' -d '{
  "currency": "INR", "annual_income": 3400000, "loan_amount": 900000, "term_months": 36,
  "credit_score": 690, "credit_utilisation": 0.3, "missed_payments_12m": 0,
  "employment_years": 5, "home_ownership": "own"}'
```

## Documentation

- [docs/how-it-works.md](docs/how-it-works.md): the full step-by-step explanation and design reasons.
- [docs/model-card.md](docs/model-card.md): what the model is for, how it was built, how good it is and where it fails.
- [docs/decisions.md](docs/decisions.md): the main design choices and the alternatives considered.

## Limits

Synthetic data, a simple affordability measure that ignores interest, and a simulated downturn. A real lender would add credit-bureau data, fairness testing across groups, a champion-challenger process and regulatory review.

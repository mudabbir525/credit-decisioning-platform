# How it works

## What this is and why it exists

When someone applies for a loan, the lender has to decide quickly, consistently and in a way it can explain afterwards. This project is a small version of that system. It answers four questions a lender has to answer:

1. **Should we lend?** A scorecard turns the application into a score and a probability of default.
2. **What exactly do we do?** A policy turns the probability into approve, refer or decline, and hard rules can make it stricter.
3. **Can we explain it?** The reasons are derived from the points, so they are always true to what the model did.
4. **Is the model still any good?** Monitoring compares today's applicants with the ones the model learned from.

I built it as one connected system, not four separate scripts, because the real work in credit risk is the joins between these steps.

## Step by step: one application

1. **The browser sends the answers** to `/api/decide` as JSON (React `ApplyView`, `api.js`).
2. **Validation** (`decisioning/applicant.py`). Every field is checked for type and range, and every problem is reported at once. Booleans are rejected as numbers. Optional answers (credit utilisation, years in job) may be blank.
3. **Currency conversion** (`decisioning/fx.py`). Income and loan are divided by the saved ECB rate for that currency (units per pound), so 3,000,000 INR and the equivalent pounds give the same decision.
4. **Affordability** is calculated: loan divided by term, times twelve, divided by income. Interest is ignored to keep the demo simple.
5. **Scoring** (`decisioning/scorecard.py`). Each answer is looked up in its feature's list of bands. Each band has points. The points add to a starting value to give the score. A blank optional answer falls into a "Missing" band with its own points, learned from how missing values behaved in training.
6. **Probability of default.** The score is converted back to odds. 600 points means 50 good customers per bad one, and every 20 points doubles the odds. Probability = 1 / (1 + odds of good).
7. **Policy** (`decisioning/policy.py`). Probability below 7% is approve, above 20% is decline, otherwise refer. Then the hard rules run: repayments above 45% of income decline; income below the minimum declines; loans above £40,000 or four or more missed payments send an approval to a person. Rules can only make a decision stricter.
8. **Reasons** (`decisioning/reasons.py`). For each feature, compare the points earned with the best band's points. The three largest gaps become the reasons. The engine also asks, for each feature, whether moving that one answer to its best band would reach the approval score.
9. **The response** contains the decision, score, probability, rules, reasons, hints and a points breakdown, and the React `DecisionCard` shows them.

## How the scorecard was built (`training/train.py`)

1. **Generate data** (`training/data.py`): 40,000 synthetic applications with a known default process, so the right answer is known and the model can be checked against it.
2. **Split** 75% for training and 25% for testing, stratified on default.
3. **Bin each feature.** Numeric features get five bands cut at quantiles; missed payments use fixed bands (0, 1, 2, 3 or more); home is categorical.
4. **Weight of evidence.** For each band, WoE = ln(share of good customers in the band / share of bad customers in the band). Positive means the band is safer than average. Information value sums this across bands to rank features. Credit score is strong (0.62), utilisation medium (0.25).
5. **Fit a logistic regression** on the WoE values. Because every input is already a measure of risk, the coefficients are stable and the model stays simple.
6. **Turn coefficients into points.** Points for a band = -coefficient x WoE x scaling factor. The scaling factor is 20 / ln 2. This is what makes the model a table.
7. **Evaluate on the test set.** Gini 0.556 and KS 0.427, plus a calibration table of predicted against actual default by decile.
8. **Compare with a challenger.** A gradient-boosting model on the same inputs scores a Gini of 0.565. That is too small a gain to give up explainability.
9. **Choose the policy thresholds** and measure the result on the test set: 54% approved, 3.3% of the approved default.
10. **Build the monitoring history** (below) and write `model.json` and `monitoring.json`.

Age is generated in the data, because real data has it, but is deliberately not a model input.

## Monitoring

`training/train.py` simulates twelve monthly batches of 8,000 applications. Months 1 to 5 come from the training world. From month 6 a stress setting builds: credit scores fall, utilisation and missed payments rise, more people rent, and a hidden factor starts to matter that the model has never seen.

For each month it records:

- **Score PSI.** The share of applicants in each of ten score bands (cut at the training deciles) compared with the training shares. PSI = sum of (actual - expected) x ln(actual / expected). Under 0.10 is stable, 0.10 to 0.25 means watch, over 0.25 means review.
- **Feature PSI** for each input, to show where the shift comes from.
- **Gini and KS** against the real outcomes of that month.
- **Predicted against actual default rate** and the approval rate.

The result: PSI crosses 0.10 in month 8 and 0.25 in month 10. Gini drifts down from about 0.55 to 0.46, and by month 12 actual defaults (about 25%) are far above predicted ones (about 17%). The model is under-estimating risk, which is the signal to retrain.

## Why these design choices

| Choice | Reason |
|---|---|
| Scorecard instead of gradient boosting | Almost the same ranking power, but every decision can be explained and audited. |
| Pure Python in the live function | The model is a JSON table, so the function is tiny and starts fast with no heavy libraries. |
| Money as pounds before scoring | One consistent set of limits, whatever currency the customer uses. |
| Hard rules after the score | Affordability and minimum-income rules are policy, not statistics, and should be visible as rules. |
| Reasons from points | A reason that comes from the same arithmetic as the score cannot contradict it. |
| Age not used | A protected characteristic, and leaving it out costs almost nothing. |
| FastAPI service plus serverless functions | The same engine runs as a hosted demo and as a service with a persistent audit log. |

## Run it, step by step

1. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements-full.txt`
2. `pytest` (31 tests: scoring maths, policy rules, validation, currency, PSI and Gini against hand calculations, the HTTP functions, the SQLite service and a small training run).
3. `python -m training.train` to rebuild the model files. Change `POLICY` in `training/train.py` and rerun to see approval and default rates move.
4. `python scripts/dev_server.py` in one terminal, `cd web && npm install && npm run dev` in another, then open http://localhost:5173.
5. `uvicorn service.main:app --reload`, then POST an application to `/decisions` and read `/reports/summary`.

## Things you could extend

- Add a reject-inference step, since in real life you only see outcomes for people you approved.
- Add fairness checks that compare approval rates across groups.
- Add a retraining job that runs when PSI crosses 0.25.
- Replace the simple affordability measure with one that includes interest and living costs.

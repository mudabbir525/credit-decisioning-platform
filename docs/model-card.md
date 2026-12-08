# Model card: loan application scorecard

**Version:** 1.0 | **Type:** logistic regression on weight-of-evidence bands, expressed as a points table

## Intended use
Demonstrating an explainable credit decision and monitoring workflow. Not for real lending decisions.

## Data
40,000 synthetic loan applications from a known default process (overall default rate 9.3%). 75% used to train, 25% held out. No real personal data.

## Inputs
Credit score, share of credit limits used, missed payments in 12 months, repayments as a share of income, years in current job, and housing. Age is generated in the data but is not used.

## Performance (hold-out)
| Measure | Value |
|---|---|
| Gini | 0.556 |
| KS | 0.427 |
| AUC | 0.778 |
| Challenger (gradient boosting) Gini | 0.565 |

Calibration by decile is stored in `decisioning/model.json` under `metrics.calibration`.

## Policy on top of the model
Approve below 7% probability of default, decline above 20%, refer in between. Hard rules: repayments above 45% of income, income under £9,000, loans over £40,000 and four or more missed payments.

## Known limits
- Synthetic data: the relationships are simpler than in real borrowers.
- Only approved customers have outcomes in real life, so a real build needs reject inference.
- The monitoring history is simulated. In real use it would be fed by actual monthly applications and outcomes.
- Affordability ignores interest and living costs.
- Fairness across groups has not been tested because the data has no group labels.

## When to retrain
Score PSI above 0.25, Gini below the floor shown on the monitoring page, or predicted and actual default rates drifting apart.

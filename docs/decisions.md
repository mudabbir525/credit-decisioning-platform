# Design decisions

**1. Scorecard over a complex model.** On the same data the boosted model's Gini was 0.565 against 0.556. A lender must tell a customer why they were declined, and an auditor must be able to trace a decision. A points table does both.

**2. Weight of evidence bins.** Binning makes the relationship with risk visible, handles missing values with their own band, and limits the influence of outliers. The cost is a small loss of precision inside each band.

**3. Probability thresholds, not score thresholds.** The policy is written as probabilities (7% and 20%) because those are meaningful to the business. If the score scaling changes, the policy stays valid.

**4. Hard rules after the score.** Rules for affordability and minimum income are business policy. Keeping them separate, and letting them only make a decision stricter, keeps the statistical model clean and the rules easy to read and change.

**5. Reasons from the same points.** Reasons are the largest gaps between a customer's points and the best band's points. They cannot disagree with the score.

**6. Convert currency before scoring.** The model was trained on pounds, and policy limits are in pounds, so conversion is a separate, tested step. Rates are saved ECB reference rates.

**7. Two ways to run the same engine.** Serverless functions give a free live demo. The FastAPI service adds a persistent audit log. Both call the same `decisioning` package, so the behaviour cannot diverge.

**8. Synthetic monitoring history.** A real history does not exist for a demo, so a stress parameter drives a simulated downturn. This makes the page show what an alert looks like, and the training script is the single place that defines it.

**9. No machine-learning libraries in the live function.** The model is data, not code. That keeps deployment small and removes a class of version problems.

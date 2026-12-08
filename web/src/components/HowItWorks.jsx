const STEPS = [
  ["1. Validate", "The request is checked field by field. Every problem is reported at once, not one at a time."],
  ["2. Convert", "Income and loan amount are converted to pounds using saved European Central Bank rates, so an application in rupees or dollars is scored like any other."],
  ["3. Score", "Each answer falls into a band, and each band carries points learned from past borrowers. The points add up to a score. 600 means 50 good customers for every bad one; 20 more points doubles that."],
  ["4. Decide", "The score gives a probability of default. Below 7% is approved, above 20% is declined, and in between a person reviews it. Hard rules (affordability, minimum income, very large loans) can only make the decision stricter."],
  ["5. Explain", "The features where the applicant lost the most points become the reasons. The engine also checks which single change would be enough to flip the decision."],
  ["6. Monitor", "Every month the incoming applicants are compared with the training population. When the population shifts or the model stops ranking well, the status turns amber and then red."],
];

export default function HowItWorks() {
  return (
    <div className="card prose">
      <h2>How it works</h2>
      <ol className="steps">{STEPS.map(([h, t]) => <li key={h}><strong>{h}.</strong> {t.replace(/^\d\. /, "")}</li>)}</ol>
      <h3>Design choices</h3>
      <ul>
        <li><strong>A scorecard, not a black box.</strong> A boosted model scored only a little higher on the same data. The small gain is not worth losing the ability to explain each decision.</li>
        <li><strong>Age is not used.</strong> It is a protected characteristic, and leaving it out costs almost nothing.</li>
        <li><strong>Pure Python in the live function.</strong> The trained model is a JSON table, so the serverless function needs no machine-learning libraries and starts quickly.</li>
        <li><strong>One engine, two front doors.</strong> This page calls serverless functions. The same engine also runs behind a FastAPI service that keeps an audit log in SQLite.</li>
        <li><strong>Synthetic data.</strong> The applications and outcomes are generated, so results show the method, not real lending performance.</li>
      </ul>
      <p>The full write-up, the model card and the steps to run it are in the repository's <code>docs</code> folder.</p>
    </div>
  );
}

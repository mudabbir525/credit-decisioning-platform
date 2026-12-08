import { TONE, money, percent, scoreFraction } from "../lib.js";

const HEADLINE = { approve: "Approved", refer: "Referred to a person", decline: "Declined" };

export default function DecisionCard({ result }) {
  const frac = scoreFraction(result.score);
  const cut = scoreFraction(result.approve_score);
  const maxPoints = Math.max(...result.points.map((p) => p.best_points), 1);
  return (
    <div className="card">
      <div className="verdict">
        <span className={`badge ${TONE[result.decision]}`}>{HEADLINE[result.decision]}</span>
        <span className="score">{result.score}<small> points</small></span>
      </div>
      <p className="explain">{result.explanation}</p>

      <div className="meter" aria-label={`Score ${result.score}, approval line ${result.approve_score}`}>
        <div className="fill" style={{ width: `${frac * 100}%` }} />
        <div className="line" style={{ left: `${cut * 100}%` }} title="Approval line" />
      </div>
      <p className="meterkey">
        Approval line: {result.approve_score} points. Estimated chance of default: <strong>{percent(result.probability_of_default)}</strong>.
        Repayments would be {percent(result.applicant_gbp.repayment_to_income, 0)} of income
        {result.currency !== "GBP" && <> (loan converted to {money(result.applicant_gbp.loan_amount)})</>}.
      </p>

      {result.rules.length > 0 && (
        <>
          <h3>Rules that applied</h3>
          <ul>{result.rules.map((r) => <li key={r}>{r}</li>)}</ul>
        </>
      )}

      {result.reasons.length > 0 && (
        <>
          <h3>Main reasons</h3>
          <ol>
            {result.reasons.map((r) => (
              <li key={r.feature}>{r.text} <span className="muted">(your answer: {r.your_answer}; {r.points_lost} points lost)</span></li>
            ))}
          </ol>
        </>
      )}

      {result.hints.length > 0 && (
        <>
          <h3>What could change this</h3>
          <ul>
            {result.hints.map((h) => (
              <li key={h.feature}>
                {h.action[0].toUpperCase() + h.action.slice(1)}: up to +{h.points_gain} points
                {h.would_approve && <span className="badge good small"> enough to be approved</span>}
              </li>
            ))}
          </ul>
        </>
      )}

      <h3>Where the points came from</h3>
      <table className="plain">
        <tbody>
          {result.points.map((p) => (
            <tr key={p.feature}>
              <td>{p.label}<div className="muted">{p.bin}</div></td>
              <td className="bar"><div style={{ width: `${Math.max(2, (p.points / maxPoints) * 100)}%` }} /></td>
              <td className="num">{p.points}<span className="muted"> / {p.best_points}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">Model version {result.model_version}. Every answer maps to a fixed number of points, so the
        decision can be explained line by line.</p>
    </div>
  );
}

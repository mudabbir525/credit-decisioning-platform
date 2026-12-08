import { useEffect, useState } from "react";
import { getModel } from "../api.js";
import { percent } from "../lib.js";

export default function ScorecardView() {
  const [model, setModel] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { getModel().then(setModel).catch((e) => setError(e.message)); }, []);
  if (error) return <p className="errors">{error}</p>;
  if (!model) return <p>Loading the scorecard...</p>;
  const m = model.metrics;
  return (
    <div>
      <div className="stats">
        <Stat label="Gini (hold-out)" value={m.gini} note="0 is random, 1 is perfect" />
        <Stat label="KS" value={m.ks} note="Separation of good and bad" />
        <Stat label="Challenger Gini" value={m.challenger_gini} note="Gradient boosting, same data" />
        <Stat label="Approved default rate" value={percent(m.policy.default_rate_approved)} note={`vs ${percent(m.policy.default_rate_all)} overall`} />
      </div>
      <p className="lead">
        The model is a table of points. The gradient-boosting challenger scores only {(m.challenger_gini - m.gini).toFixed(3)} higher, so
        the readable scorecard is the better choice: a customer can be told exactly why, and a regulator can audit it.
        Age is not used at all.
      </p>
      {model.features.map((f) => (
        <div className="card" key={f.name}>
          <h3>{f.label} <span className="muted">information value {f.information_value}</span></h3>
          <table className="plain">
            <thead><tr><th>Band</th><th>Share of applicants</th><th>Defaulted</th><th>Points</th></tr></thead>
            <tbody>
              {f.bins.map((b) => (
                <tr key={b.label}>
                  <td>{b.label}</td>
                  <td>{percent(b.share, 0)}</td>
                  <td>{percent(b.bad_rate)}</td>
                  <td className="num"><strong>{b.points}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
      <p className="muted">
        Total score = {Math.round(model.intercept_points)} starting points + the points above. 600 points means 50 good
        customers for every bad one, and every extra {model.scaling.pdo} points doubles those odds.
      </p>
    </div>
  );
}

function Stat({ label, value, note }) {
  return (
    <div className="stat">
      <div className="v">{value}</div>
      <div className="l">{label}</div>
      <div className="muted">{note}</div>
    </div>
  );
}

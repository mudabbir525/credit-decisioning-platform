import { useEffect, useState } from "react";
import { getMonitoring } from "../api.js";
import { TONE, percent, psiStatus } from "../lib.js";
import LineChart from "./LineChart.jsx";

export default function MonitoringView() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { getMonitoring().then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <p className="errors">{error}</p>;
  if (!data) return <p>Loading monitoring...</p>;

  const months = data.months;
  const labels = months.map((m) => String(m.month));
  const last = months[months.length - 1];
  const t = data.thresholds;
  const firstAlert = months.find((m) => m.status === "alert");
  const worst = Object.entries(last.feature_psi).sort((a, b) => b[1] - a[1]);

  return (
    <div>
      <p className="lead">
        A model is only good while today's customers look like the ones it learned from. Each month the applicants are
        compared with the training population (the Population Stability Index, PSI) and the model is checked against
        what actually happened. {data.note}
      </p>
      <div className="stats">
        <div className="stat"><div className={`v ${TONE[last.status]}`}>{last.status.toUpperCase()}</div><div className="l">Status, month {last.month}</div>
          <div className="muted">{firstAlert ? `First alert in month ${firstAlert.month}` : "No alerts"}</div></div>
        <div className="stat"><div className="v">{last.psi_score.toFixed(2)}</div><div className="l">Score PSI</div><div className="muted">Above 0.25 means review</div></div>
        <div className="stat"><div className="v">{last.gini.toFixed(2)}</div><div className="l">Gini now</div><div className="muted">Was {data.baseline_gini} at build</div></div>
        <div className="stat"><div className="v">{percent(last.approval_rate, 0)}</div><div className="l">Approval rate</div><div className="muted">Was {percent(months[0].approval_rate, 0)}</div></div>
      </div>

      <div className="grid2">
        <LineChart title="Score stability (PSI) by month" labels={labels} format={(v) => v.toFixed(2)}
          series={[{ name: "Score PSI", values: months.map((m) => m.psi_score) }]}
          thresholds={[{ value: t.psi_watch, label: "watch 0.10", tone: "warn" }, { value: t.psi_alert, label: "alert 0.25", tone: "bad" }]} />
        <LineChart title="Ranking power (Gini) by month" labels={labels} yMin={0.3} yMax={0.65} format={(v) => v.toFixed(2)}
          series={[{ name: "Gini", values: months.map((m) => m.gini) }]}
          thresholds={[{ value: t.gini_floor, label: "floor", tone: "bad" }]} />
        <LineChart title="Predicted vs actual default rate" labels={labels} format={(v) => percent(v, 0)}
          series={[{ name: "Predicted", values: months.map((m) => m.predicted_pd) }, { name: "Actual", values: months.map((m) => m.actual_default_rate) }]} />
        <LineChart title="Approval rate" labels={labels} format={(v) => percent(v, 0)} yMin={0}
          series={[{ name: "Approval rate", values: months.map((m) => m.approval_rate) }]} />
      </div>

      <div className="card">
        <h3>Which inputs moved most (month {last.month})</h3>
        <table className="plain">
          <thead><tr><th>Input</th><th>PSI</th><th>Status</th></tr></thead>
          <tbody>
            {worst.map(([name, v]) => (
              <tr key={name}><td>{name.replaceAll("_", " ")}</td><td className="num">{v.toFixed(3)}</td>
                <td><span className={`badge small ${TONE[psiStatus(v)]}`}>{psiStatus(v)}</span></td></tr>
            ))}
          </tbody>
        </table>
        <p className="muted">By month {last.month} predicted defaults sit well below actual ones: the model is under-estimating
          risk, which is exactly the signal that says retrain it.</p>
      </div>
    </div>
  );
}

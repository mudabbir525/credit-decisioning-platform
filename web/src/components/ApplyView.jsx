import { useState } from "react";
import { decide } from "../api.js";
import { CURRENCIES, PRESETS, toPayload } from "../lib.js";
import DecisionCard from "./DecisionCard.jsx";

const FIELDS = [
  ["annual_income", "Annual income", "number", "Before tax, in the currency chosen"],
  ["loan_amount", "Loan amount", "number", "How much is being asked for"],
  ["term_months", "Term (months)", "number", "6 to 84"],
  ["credit_score", "Credit score", "number", "300 to 850"],
  ["credit_utilisation", "Share of credit limits used (%)", "number", "Leave blank if unknown"],
  ["missed_payments_12m", "Missed payments, last 12 months", "number", "0 or more"],
  ["employment_years", "Years in current job", "number", "Leave blank if unknown"],
];

export default function ApplyView() {
  const [form, setForm] = useState(PRESETS.borderline.values);
  const [result, setResult] = useState(null);
  const [errors, setErrors] = useState([]);
  const [busy, setBusy] = useState(false);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErrors([]);
    try {
      setResult(await decide(toPayload(form)));
    } catch (err) {
      setResult(null);
      setErrors(err.errors || [err.message]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="two">
      <form className="card" onSubmit={submit} noValidate>
        <h2>Application</h2>
        <div className="presets">
          {Object.entries(PRESETS).map(([id, p]) => (
            <button type="button" key={id} className="chip" onClick={() => setForm(p.values)}>
              {p.label}
            </button>
          ))}
        </div>

        <label>
          Currency
          <select value={form.currency} onChange={(e) => set("currency", e.target.value)}>
            {CURRENCIES.map((c) => <option key={c}>{c}</option>)}
          </select>
          <small>Amounts are converted to pounds with saved ECB rates, so a lender can compare like with like.</small>
        </label>

        {FIELDS.map(([name, label, type, hint]) => (
          <label key={name}>
            {label}
            <input type={type} value={form[name] ?? ""} onChange={(e) => set(name, e.target.value)} />
            <small>{hint}</small>
          </label>
        ))}

        <label>
          Home
          <select value={form.home_ownership} onChange={(e) => set("home_ownership", e.target.value)}>
            <option value="rent">Rent</option>
            <option value="mortgage">Mortgage</option>
            <option value="own">Own outright</option>
          </select>
        </label>

        <button className="primary" disabled={busy}>{busy ? "Scoring..." : "Get a decision"}</button>
        {errors.length > 0 && (
          <ul className="errors" role="alert">
            {errors.map((m) => <li key={m}>{m}</li>)}
          </ul>
        )}
      </form>

      <section aria-live="polite">
        {result ? <DecisionCard result={result} /> : (
          <div className="card empty">
            <h2>Decision</h2>
            <p>Pick an example or change the answers, then press the button. You get a decision, the score behind it,
              the reasons in plain English and what could change the outcome.</p>
          </div>
        )}
      </section>
    </div>
  );
}

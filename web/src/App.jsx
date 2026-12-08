import { useState } from "react";
import ApplyView from "./components/ApplyView.jsx";
import ScorecardView from "./components/ScorecardView.jsx";
import MonitoringView from "./components/MonitoringView.jsx";
import HowItWorks from "./components/HowItWorks.jsx";

const TABS = [
  ["apply", "Try an application"],
  ["scorecard", "The scorecard"],
  ["monitoring", "Monitoring"],
  ["how", "How it works"],
];

export default function App() {
  const [tab, setTab] = useState("apply");
  return (
    <div className="shell">
      <header className="top">
        <div>
          <h1>Credit Decisioning Platform</h1>
          <p className="sub">
            A small lending engine: score an application, explain the decision in plain English, and watch the model
            for drift. All data is synthetic.
          </p>
        </div>
        <a className="repo" href="https://github.com/mudabbir525/credit-decisioning-platform" target="_blank" rel="noreferrer">
          View code on GitHub
        </a>
      </header>
      <nav className="tabs" role="tablist">
        {TABS.map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? "tab on" : "tab"} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </nav>
      <main>
        {tab === "apply" && <ApplyView />}
        {tab === "scorecard" && <ScorecardView />}
        {tab === "monitoring" && <MonitoringView />}
        {tab === "how" && <HowItWorks />}
      </main>
      <footer className="foot">
        Demonstration project with synthetic data. Not a real lending product and not financial advice.
      </footer>
    </div>
  );
}

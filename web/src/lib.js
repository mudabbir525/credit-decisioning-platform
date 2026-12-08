// Small pure helpers, kept apart from the components so they can be tested.

export const CURRENCIES = ["GBP", "USD", "EUR", "INR", "JPY", "CHF", "AUD", "CAD"];

export const PRESETS = {
  strong: { label: "Strong applicant", values: { currency: "GBP", annual_income: 42000, loan_amount: 9000, term_months: 36, credit_score: 720, credit_utilisation: 20, missed_payments_12m: 0, employment_years: 6, home_ownership: "mortgage" } },
  borderline: { label: "Borderline", values: { currency: "GBP", annual_income: 28000, loan_amount: 9500, term_months: 36, credit_score: 640, credit_utilisation: 55, missed_payments_12m: 1, employment_years: 2, home_ownership: "rent" } },
  weak: { label: "Weak applicant", values: { currency: "GBP", annual_income: 24000, loan_amount: 12000, term_months: 24, credit_score: 540, credit_utilisation: 85, missed_payments_12m: 3, employment_years: 0.5, home_ownership: "rent" } },
};

export const money = (n, currency = "GBP") =>
  new Intl.NumberFormat("en-GB", { style: "currency", currency, maximumFractionDigits: 0 }).format(n);

export const percent = (x, digits = 1) => `${(x * 100).toFixed(digits)}%`;

export const TONE = { approve: "good", refer: "warn", decline: "bad", stable: "good", watch: "warn", alert: "bad" };

// The form shows utilisation as a percentage; the API wants a fraction.
export function toPayload(form) {
  const num = (v) => (v === "" || v === null || v === undefined ? null : Number(v));
  return {
    currency: form.currency,
    annual_income: num(form.annual_income),
    loan_amount: num(form.loan_amount),
    term_months: num(form.term_months),
    credit_score: num(form.credit_score),
    credit_utilisation: num(form.credit_utilisation) === null ? null : num(form.credit_utilisation) / 100,
    missed_payments_12m: num(form.missed_payments_12m),
    employment_years: num(form.employment_years),
    home_ownership: form.home_ownership,
  };
}

// Where a score sits between the lowest and highest the scorecard can give, as 0..1.
export function scoreFraction(score, min = 420, max = 700) {
  return Math.min(1, Math.max(0, (score - min) / (max - min)));
}

export function psiStatus(v, watch = 0.1, alert = 0.25) {
  return v < watch ? "stable" : v < alert ? "watch" : "alert";
}

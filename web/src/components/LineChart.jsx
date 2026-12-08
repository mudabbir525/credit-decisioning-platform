// A small hand-drawn SVG line chart: one or two lines, optional horizontal threshold lines.
export default function LineChart({ title, labels, series, thresholds = [], yMin = 0, yMax, format = (v) => v }) {
  const W = 560, H = 220, L = 44, R = 12, T = 14, B = 28;
  const all = series.flatMap((s) => s.values).concat(thresholds.map((t) => t.value));
  const hi = yMax ?? Math.max(...all) * 1.1;
  const x = (i) => L + (i * (W - L - R)) / Math.max(1, labels.length - 1);
  const y = (v) => T + (1 - (v - yMin) / (hi - yMin)) * (H - T - B);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * (hi - yMin));
  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="grid" />
            <text x={L - 6} y={y(t) + 4} textAnchor="end" className="axis">{format(Number(t.toFixed(2)))}</text>
          </g>
        ))}
        {thresholds.map((t) => (
          <g key={t.label}>
            <line x1={L} x2={W - R} y1={y(t.value)} y2={y(t.value)} className={`thr ${t.tone}`} />
            <text x={W - R} y={y(t.value) - 4} textAnchor="end" className={`thr-label ${t.tone}`}>{t.label}</text>
          </g>
        ))}
        {labels.map((l, i) => (i % 2 === 0 || labels.length < 8) && (
          <text key={l} x={x(i)} y={H - 8} textAnchor="middle" className="axis">{l}</text>
        ))}
        {series.map((s, k) => (
          <g key={s.name}>
            <polyline fill="none" strokeWidth="2.5" className={`line l${k}`}
              points={s.values.map((v, i) => `${x(i)},${y(v)}`).join(" ")} />
            {s.values.map((v, i) => <circle key={i} cx={x(i)} cy={y(v)} r="3" className={`dot l${k}`}><title>{`${s.name}, month ${labels[i]}: ${format(v)}`}</title></circle>)}
          </g>
        ))}
      </svg>
      {series.length > 1 && (
        <div className="legend">{series.map((s, k) => <span key={s.name}><i className={`sw l${k}`} />{s.name}</span>)}</div>
      )}
    </figure>
  );
}

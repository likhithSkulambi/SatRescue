import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

/** Link Budget Waterfall Chart showing Tx power, antenna gains, losses, and final Pr (dBW). */
export function WaterfallChart({ waterfall }) {
  if (!waterfall || waterfall.length === 0) return null;

  const data = waterfall.map((item, idx) => {
    if (item.kind === "start" || item.kind === "total") {
      return {
        label: item.label,
        base: Math.min(0, item.cumulative_dbw),
        span: Math.abs(item.cumulative_dbw),
        delta: item.delta_db,
        cumulative: item.cumulative_dbw,
        kind: item.kind,
      };
    }
    const prev = waterfall[idx - 1].cumulative_dbw;
    const curr = item.cumulative_dbw;
    return {
      label: item.label,
      base: Math.min(prev, curr),
      span: Math.max(0.2, Math.abs(curr - prev)),
      delta: item.delta_db,
      cumulative: curr,
      kind: item.kind,
    };
  });

  const colorFor = (kind) => {
    if (kind === "start") return "#0ea5e9";
    if (kind === "gain") return "#10b981";
    if (kind === "loss") return "#f43f5e";
    return "#8b5cf6";
  };

  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 16, right: 16, left: 4, bottom: 52 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
          <XAxis
            dataKey="label"
            angle={-28}
            textAnchor="end"
            interval={0}
            height={70}
            tick={{ fontSize: 10, fill: "#94a3b8" }}
          />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} unit=" dBW" />
          <ReferenceLine y={0} stroke="#64748b" />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0b192c",
              borderColor: "#1b365a",
              borderRadius: "8px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
            formatter={(_, __, props) => {
              const p = props.payload;
              return [`Step: ${p.delta >= 0 ? "+" : ""}${p.delta} dB | Level: ${p.cumulative} dBW`, p.label];
            }}
          />
          <Bar dataKey="base" stackId="wf" fill="transparent" isAnimationActive={false} />
          <Bar dataKey="span" stackId="wf" radius={[3, 3, 0, 0]} isAnimationActive={false}>
            {data.map((entry, idx) => (
              <Cell key={`cell-${idx}`} fill={colorFor(entry.kind)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

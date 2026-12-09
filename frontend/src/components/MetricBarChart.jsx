import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatDistance, formatElevationGain } from "../utils/format";
import {
  activeStackSeries,
  countField,
  distanceField,
  elevationField,
  sportStackBars,
} from "../utils/report";

/**
 * What each metric reads and how it is shown.
 *  - field:  field name builder from utils/report.js
 *  - scale:  stored unit -> drawn unit (distance: m -> km)
 *  - format: drawn value -> text (tooltip)
 *  - color/stroke: the single bar color, used when ONE sport is selected
 */
const METRICS = {
  distance: {
    field: distanceField,
    scale: 1 / 1000,
    yLabel: "Distance (km)",
    format: (km) => formatDistance(Math.round(km * 1000)),
    color: "#110a90",
    stroke: "#051d35",
  },
  elevation: {
    field: elevationField,
    scale: 1,
    yLabel: "Elevation Gain (m)",
    format: (m) => formatElevationGain(m),
    color: "#0d7c09",
    stroke: "#07430f",
  },
  count: {
    field: countField,
    scale: 1,
    yLabel: "Count",
    format: (n) => String(Math.round(n)),
    color: "#b710b1",
    stroke: "#480449",
  },
};

/**
 * Tooltip of the stacked chart: the sports present in that period, top
 * segment first (same order as on screen), and the total. Sports with 0
 * are left out, so the box stays short.
 */
function StackTooltip({ active, payload, title, format }) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0].payload;
  const items = payload.filter((item) => item.value > 0).reverse();

  return (
    <div
      style={{
        background: "#fff",
        border: "1px solid #ced4da",
        borderRadius: 6,
        padding: "8px 12px",
        fontSize: 13,
        lineHeight: 1.5,
        boxShadow: "0 4px 12px rgba(16, 24, 40, 0.12)",
        fontVariantNumeric: "tabular-nums",
      }}
    >
      <div style={{ fontWeight: 600, marginBottom: 4, color: "#111418" }}>
        {title(row.label)}
      </div>
      {items.map((item) => (
        <div key={item.dataKey} style={{ display: "flex", gap: 12, alignItems: "center" }}>
          <span
            style={{ display: "inline-block", width: 10, height: 10, background: item.color }}
          />
          <span style={{ flex: 1 }}>{item.name}</span>
          <span>{format(item.value)}</span>
        </div>
      ))}
      <div
        style={{
          display: "flex",
          gap: 12,
          marginTop: 4,
          paddingTop: 4,
          borderTop: "1px solid #e3e6ea",
          fontWeight: 600,
          color: "#111418",
        }}
      >
        <span style={{ flex: 1, paddingLeft: 22 }}>Total</span>
        <span>{format(row.total)}</span>
      </div>
    </div>
  );
}

/**
 * One bar per period (week, month...) for distance, elevation gain or
 * number of activities.
 *
 * With one sport selected the bar has a single color. With "Total"
 * (suffix null) the bar is split by sport, with the same colors as the
 * "Time per activity class" pie chart.
 *
 * Props:
 *  - periods: the rows from the API
 *  - suffix:  which sport to draw (null = all sports, stacked)
 *  - metric:  "distance" | "elevation" | "count"
 *  - labelOf: "YYYY-MM-DD" -> x-axis label
 *  - title:   x-axis label -> tooltip heading (e.g. l => `Week of ${l}`)
 */
export default function MetricBarChart({ periods, suffix, metric, labelOf, title }) {
  const m = METRICS[metric];
  const stacked = suffix === null;

  // Stacked: { period, running, cycling, ..., total }. Single: { period, value }.
  const bars = stacked
    ? sportStackBars(periods, m.field, m.scale)
    : periods.map((p) => ({
        period: p.period,
        value: (p[m.field(suffix)] ?? 0) * m.scale,
      }));
  const data = bars.map((bar) => ({ ...bar, label: labelOf(bar.period) }));
  const series = stacked ? activeStackSeries(data) : [];

  return (
    <div style={{ width: "100%", height: 320, marginTop: 16 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="label" minTickGap={14} />
          <YAxis
            allowDecimals={metric !== "count"}
            label={{
              value: m.yLabel,
              angle: -90,
              position: "insideLeft",
              style: { textAnchor: "middle" },
            }}
          />

          {/* Arrays rather than fragments: older Recharts versions only
              look at direct children of the chart. */}
          {stacked
            ? [
                <Tooltip
                  key="tooltip"
                  cursor={{ fill: "rgba(0, 0, 0, 0.04)" }}
                  content={<StackTooltip title={title} format={m.format} />}
                />,
                <Legend key="legend" />,
                ...series.map((s) => (
                  <Bar
                    key={s.key}
                    dataKey={s.key}
                    name={s.label}
                    stackId="sports"
                    fill={s.color}
                    isAnimationActive={false}
                  />
                )),
              ]
            : [
                <Tooltip
                  key="tooltip"
                  cursor={{ fill: "rgba(0, 0, 0, 0.04)" }}
                  labelFormatter={(label) => title(label)}
                  formatter={(value) => [m.format(value), m.yLabel]}
                />,
                <Bar
                  key="value"
                  dataKey="value"
                  fill={m.color}
                  stroke={m.stroke}
                  isAnimationActive={false}
                />,
              ]}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

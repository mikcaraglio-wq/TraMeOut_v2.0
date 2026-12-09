import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { withZoneColumns, zoneKey } from "../utils/series";
import { ZONES } from "../utils/zones";

/**
 * The box shown when hovering the chart. We write our own (instead of the
 * default one) because the chart contains one hidden Area per heart-rate
 * zone, and the default tooltip would list all of them.
 *
 * Recharts gives it `active` and `payload` (and `label`, the x value: that
 * is why the series name arrives under another name, `seriesName`).
 * Every entry of `payload` points to the SAME row of our data, so the
 * first one is enough.
 */
function SeriesTooltip({ active, payload, dataKey, seriesName, format, background }) {
  if (!active || !payload || payload.length === 0) return null;

  const row = payload[0].payload;
  const value = row[dataKey];
  const zone = row.zone === null || row.zone === undefined ? null : ZONES[row.zone];

  return (
    <div
      style={{
        background: "var(--surface, #fff)",
        color: "var(--text-h, #000)",
        border: "1px solid var(--border-strong, #ccc)",
        borderRadius: 6,
        boxShadow: "0 4px 12px rgba(16, 24, 40, 0.12)",
        padding: "6px 10px",
        textAlign: "left",
        fontSize: 13,
        lineHeight: 1.5,
        fontVariantNumeric: "tabular-nums",
      }}
    >
      <div style={{ fontWeight: 600 }}>{row.minutes.toFixed(1)} min</div>
      <div>
        {seriesName}: {value === null || value === undefined ? "-" : format(value)}
      </div>
      {background &&
        row[background.dataKey] !== null &&
        row[background.dataKey] !== undefined && (
          <div style={{ color: "#6c757d" }}>
            {background.label}: {background.format(row[background.dataKey])}
          </div>
        )}
      {zone && row.hr !== null && (
        <div>
          <span
            style={{
              display: "inline-block",
              width: 10,
              height: 10,
              marginRight: 6,
              background: zone.color,
            }}
          />
          {zone.label} · {Math.round(row.hr)} bpm
        </div>
      )}
    </div>
  );
}

/**
 * A generic line chart over time. ONE component, reused for heart rate,
 * pace, speed, elevation, cadence and power: only the props change.
 *
 * Props:
 *  - title:    heading above the chart
 *  - data:     array of rows like { minutes: 12.5, hr: 148, zone: 3, ... }
 *  - dataKey:  which field of each row to draw ("hr", "pace"...)
 *  - label:    name shown in the tooltip
 *  - color:    line color
 *  - format:   number -> text, used on the axis AND in the tooltip
 *  - reversed: draw the Y axis upside down. Pace needs this: a LOWER
 *              number is FASTER, and a faster run should be drawn higher.
 *  - domain:   Y axis range; ["auto", "auto"] lets Recharts decide
 *  - colorZones:     paint the area under the line with the color of the
 *                    heart-rate zone (needs `zone` in every row)
 *  - referenceLines: horizontal lines, [{ y, color, label }, ...]
 *                    (label is optional; `position` moves it, `solid` removes
 *                    the dashes)
 *  - fillOpacity: opacity of the zone colors (0 = invisible, 1 = solid)
 *  - background: a second series drawn BEHIND everything, as a grey
 *                area on its own axis on the right:
 *                { dataKey, label, format, color, domain }.
 *                The heart-rate chart uses it for the elevation profile.
 *  - baseline: where the colored area starts. By default the bottom of the
 *              chart; give a number (e.g. 0) to color the band between the
 *              curve and that value instead.
 */
export default function SeriesChart({
  title,
  data,
  dataKey,
  label,
  color,
  format = (v) => v,
  reversed = false,
  domain = ["auto", "auto"],
  colorZones = false,
  referenceLines = [],
  baseline = null,
  fillOpacity = 0.6,
  background = null,
}) {
  // One extra column per zone, so each zone can have its own Area.
  const chartData = colorZones ? withZoneColumns(data, dataKey) : data;

  return (
    <div style={{ marginBottom: 24 }}>
      <h3 style={{ margin: "0 0 8px" }}>
        {title}
        {background && (
          <span style={{ marginLeft: 10, fontSize: 12, fontWeight: 400, color: "#6c757d" }}>
            <span
              style={{
                display: "inline-block",
                width: 10,
                height: 10,
                marginRight: 4,
                background: background.color,
                opacity: 0.6,
              }}
            />
            {background.label} (right axis)
          </span>
        )}
      </h3>
      <div style={{ width: "100%", height: 220 }}>
        <ResponsiveContainer>
          <ComposedChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            {/* type="number" places points by their real time value;
                with the default (category) every point gets equal spacing. */}
            <XAxis
              dataKey="minutes"
              type="number"
              domain={["dataMin", "dataMax"]}
              tickFormatter={(m) => `${Math.round(m)} min`}
            />
            <YAxis
              reversed={reversed}
              domain={domain}
              tickFormatter={format}
              width={70}
            />
            {/* Right axis, only for the background series. Every other
                element keeps the default (left) axis. */}
            {background && (
              <YAxis
                yAxisId="background"
                orientation="right"
                domain={background.domain ?? ["auto", "auto"]}
                tickFormatter={background.format}
                width={60}
              />
            )}
            <Tooltip
              content={
                <SeriesTooltip
                  dataKey={dataKey}
                  seriesName={label}
                  format={format}
                  background={background}
                />
              }
            />

            {/* The background series comes first, so it is drawn under
                everything else. */}
            {background && (
              <Area
                yAxisId="background"
                type="monotone"
                dataKey={background.dataKey}
                baseValue="dataMin"
                stroke={background.color}
                strokeOpacity={0.7}
                fill={background.color}
                fillOpacity={0.25}
                dot={false}
                activeDot={false}
                isAnimationActive={false}
                legendType="none"
              />
            )}

            {/* One Area per zone: each one only has values where the
                athlete was in that zone. baseValue is where the colored
                area starts: a given number (`baseline`), or else the bottom
                of the chart. Despite its name, "dataMin" means the bottom
                of the Y axis domain; on a reversed axis the bottom is the
                MAX of the domain. */}
            {colorZones &&
              ZONES.map((zone) => (
                <Area
                  key={zone.id}
                  type="linear"
                  dataKey={zoneKey(zone.id)}
                  baseValue={baseline !== null ? baseline : reversed ? "dataMax" : "dataMin"}
                  stroke="none"
                  fill={zone.color}
                  fillOpacity={fillOpacity}
                  activeDot={false}
                  isAnimationActive={false}
                  legendType="none"
                />
              ))}

            {referenceLines.map((line) => (
              <ReferenceLine
                key={`${line.y}-${line.label ?? ""}`}
                y={line.y}
                stroke={line.color}
                strokeWidth={1.5}
                strokeDasharray={line.solid ? undefined : "6 4"}
                label={
                  line.label
                    ? {
                        value: line.label,
                        position: line.position ?? "insideTopRight",
                        fill: line.color,
                        fontSize: 12,
                      }
                    : undefined
                }
              />
            ))}

            {/* dot={false}: with ~2000 points dots would be unreadable.
                Animation off: it is slow with this many points. The Line
                comes last so it is drawn on top of the colored areas. */}
            <Line
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              dot={false}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
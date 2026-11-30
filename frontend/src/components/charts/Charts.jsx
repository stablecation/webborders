import { Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { STATUS_COLORS, bucketLabel, formatMs, formatRatio } from "@/lib/status";
import { EmptyState } from "@/components/common/Page";

const AXIS = { stroke: "hsl(var(--muted-foreground))", fontSize: 11, tickLine: false, axisLine: false };
const TOOLTIP = {
  contentStyle: { background: "hsl(var(--popover))", border: "1px solid hsl(var(--border))", borderRadius: 8, fontSize: 12 },
  labelStyle: { color: "hsl(var(--foreground))", fontWeight: 600 },
};
const SERIES_COLORS = ["#38BDF8", "#A78BFA", "#F472B6", "#FACC15", "#34D399", "#FB923C"];

const hasData = (series) => series?.some((p) => p.samples > 0);

export const AvailabilityChart = ({ series = [], bucket = "day", height = 260, testId = "availability-chart" }) => {
  if (!hasData(series)) return <EmptyState testId={`${testId}-empty`} title="No measurements in this period" description="Insufficient data. Charts never interpolate or invent values for periods without measurements." />;
  const data = series.map((p) => ({ ...p, label: bucketLabel(p.t, bucket) }));
  return (
    <div data-testid={testId} style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
          <CartesianGrid vertical={false} stroke="hsl(var(--border))" strokeDasharray="3 3" />
          <XAxis dataKey="label" {...AXIS} minTickGap={24} />
          <YAxis {...AXIS} allowDecimals={false} />
          <Tooltip {...TOOLTIP} cursor={{ fill: "hsl(var(--accent) / 0.4)" }} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="ok" name="Succeeded" stackId="a" fill={STATUS_COLORS.available} />
          <Bar dataKey="partial" name="Partial" stackId="a" fill={STATUS_COLORS.partial} />
          <Bar dataKey="failed" name="Failed" stackId="a" fill={STATUS_COLORS.unreachable} radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const LatencyChart = ({ series = [], bucket = "day", height = 260, testId = "latency-chart" }) => {
  if (!hasData(series)) return <EmptyState testId={`${testId}-empty`} title="No latency data in this period" description="Median phase timings appear once measurements exist." />;
  const data = series.map((p) => ({ ...p, label: bucketLabel(p.t, bucket) }));
  return (
    <div data-testid={testId} style={{ height }}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -8 }}>
          <CartesianGrid vertical={false} stroke="hsl(var(--border))" strokeDasharray="3 3" />
          <XAxis dataKey="label" {...AXIS} minTickGap={24} />
          <YAxis {...AXIS} tickFormatter={(v) => `${v}`} unit="ms" />
          <Tooltip {...TOOLTIP} formatter={(v) => formatMs(v)} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {[["dns_ms", "DNS", "#38BDF8"], ["tcp_ms", "TCP", "#A78BFA"], ["tls_ms", "TLS", "#F472B6"], ["http_ms", "HTTP", "#FACC15"]].map(([key, name, color]) => (
            <Area key={key} type="monotone" dataKey={key} name={name} stackId="1" stroke={color} fill={color} fillOpacity={0.25} connectNulls={false} />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export const CompareChart = ({ items = [], bucket = "day", metric = "ok_ratio", height = 300, testId = "compare-chart" }) => {
  if (!items.some((i) => hasData(i.series))) return <EmptyState testId={`${testId}-empty`} title="No measurements for this selection" description="Every selected combination currently has insufficient data." />;
  const points = items[0].series.map((p, index) => {
    const row = { label: bucketLabel(p.t, bucket) };
    items.forEach((item, i) => { row[`s${i}`] = item.series[index]?.[metric] ?? null; });
    return row;
  });
  const isRatio = metric === "ok_ratio";
  return (
    <div data-testid={testId} style={{ height }}>
      <ResponsiveContainer>
        <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: -8 }}>
          <CartesianGrid vertical={false} stroke="hsl(var(--border))" strokeDasharray="3 3" />
          <XAxis dataKey="label" {...AXIS} minTickGap={24} />
          <YAxis {...AXIS} domain={isRatio ? [0, 1] : ["auto", "auto"]} tickFormatter={(v) => (isRatio ? `${Math.round(v * 100)}%` : v)} />
          <Tooltip {...TOOLTIP} formatter={(v) => (isRatio ? formatRatio(v) : formatMs(v))} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {items.map((item, i) => (
            <Line key={`${item.service_slug}-${item.country}`} type="monotone" dataKey={`s${i}`} name={`${item.service_name} · ${item.country}`}
              stroke={SERIES_COLORS[i % SERIES_COLORS.length]} strokeWidth={2} dot={false} connectNulls={false} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

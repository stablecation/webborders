import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { PageHeader, Panel, Loading, StatCard } from "@/components/common/Page";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useApi } from "@/hooks/useApi";
import { formatNumber } from "@/lib/status";

const Section = ({ id, title, children }) => (
  <section id={id} className="scroll-mt-24 border-b py-8 last:border-0">
    <h2 className="text-xl font-semibold">{title}</h2>
    <div className="mt-3 space-y-3 text-sm leading-relaxed text-muted-foreground">{children}</div>
  </section>
);

const DataQuality = () => {
  const { data, isLoading } = useApi("/v1/data-quality", { days: 14 });
  if (isLoading) return <Loading />;
  const reasons = Object.entries(data.totals.rejected).sort((a, b) => b[1] - a[1]);
  const chart = data.daily.map((d) => ({ day: d.day.slice(5), accepted: d.accepted, rejected: Object.values(d.rejected).reduce((a, b) => a + b, 0) }));
  return (
    <div className="space-y-6" data-testid="data-quality-section">
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard testId="dq-accepted" label="Accepted (14d)" value={formatNumber(data.totals.accepted)} />
        <StatCard testId="dq-rejected" label="Rejected (14d)" value={formatNumber(reasons.reduce((a, [, n]) => a + n, 0))} />
        <StatCard testId="dq-excluded" label="Excluded by moderation" value={formatNumber(data.excluded_measurements)} />
      </div>
      {chart.length > 0 && (
        <div style={{ height: 220 }}>
          <ResponsiveContainer>
            <BarChart data={chart} margin={{ left: -16 }}>
              <CartesianGrid vertical={false} stroke="hsl(var(--border))" strokeDasharray="3 3" />
              <XAxis dataKey="day" stroke="hsl(var(--muted-foreground))" fontSize={11} tickLine={false} axisLine={false} />
              <YAxis stroke="hsl(var(--muted-foreground))" fontSize={11} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ background: "hsl(var(--popover))", border: "1px solid hsl(var(--border))", borderRadius: 8, fontSize: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="accepted" stackId="a" fill="#10B981" name="Accepted" />
              <Bar dataKey="rejected" stackId="a" fill="#EF4444" name="Rejected" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
      <div className="grid gap-6 md:grid-cols-2">
        <div>
          <p className="wb-eyebrow mb-2">Rejections by reason</p>
          {reasons.length ? <ul className="space-y-1 font-mono text-xs">{reasons.map(([r, n]) => <li key={r} className="flex justify-between"><span>{r}</span><span>{n}</span></li>)}</ul> : <p className="text-sm">No rejected submissions in this period.</p>}
        </div>
        <div>
          <p className="wb-eyebrow mb-2">Flags on accepted measurements</p>
          {Object.keys(data.totals.flags).length ? <ul className="space-y-1 font-mono text-xs">{Object.entries(data.totals.flags).map(([f, n]) => <li key={f} className="flex justify-between"><span>{f}</span><span>{n}</span></li>)}</ul> : <p className="text-sm">No flags raised.</p>}
        </div>
      </div>
    </div>
  );
};

export default function Methodology() {
  const { data: m } = useApi("/v1/methodology");
  return (
    <div className="wb-container">
      <PageHeader eyebrow={`Methodology ${m ? `v${m.version}` : ""}`} title="Methodology and transparency" description="How a raw connectivity test becomes a status on the map, which values are configurable, and what WebBorders deliberately does not claim." />
      <div className="mt-6 grid gap-10 lg:grid-cols-[220px_1fr]">
        <nav className="hidden lg:block" aria-label="On this page">
          <ul className="sticky top-24 space-y-2 text-sm">
            {[["measurement", "Measurements"], ["classification", "Classification"], ["status", "Status rules"], ["vantage", "Vantage types"], ["validation", "Validation"], ["claims", "What we do not claim"], ["privacy", "Privacy"], ["limits", "Limitations"], ["quality", "Data quality"]].map(([id, label]) => (
              <li key={id}><a className="text-muted-foreground hover:text-foreground" href={`#${id}`}>{label}</a></li>
            ))}
          </ul>
        </nav>
        <div>
          <Section id="measurement" title="1. What an agent measures">
            <p>Agents fetch the list of approved targets from the server. For each target they resolve DNS with the system resolver, open a TCP connection to the first public address, complete a verified TLS handshake (TLS 1.2+), send one HTTP/1.1 request and read at most the target's byte limit. Timeout per phase: {m?.agent_timeout_seconds ?? "–"}s. Schedule: every {m ? m.agent_interval_seconds / 60 : "–"} minutes plus random jitter.</p>
            <p>Agents refuse non-HTTPS targets, IP literals, non-443 ports and any DNS answer that is not a public address. Redirects are followed only to hosts explicitly allowed by the adapter.</p>
          </Section>
          <Section id="classification" title="2. Classifying one measurement">
            <p>The server, not the agent, classifies every measurement: <strong>failed</strong> if any phase failed (the failing stage and reason are kept), <strong>partial</strong> if the response arrived but the status code was unexpected, the expected public marker was missing, or the total time exceeded {m?.slow_threshold_ms ?? "–"} ms, and <strong>succeeded</strong> otherwise.</p>
          </Section>
          <Section id="status" title="3. From measurements to a status">
            <p>For each service, country and vantage type, accepted measurements from the last {m?.status_window_hours ?? "–"} hours are aggregated.</p>
            <ul className="space-y-2">
              <li className="flex flex-wrap items-center gap-2"><StatusBadge status="insufficient_data" /> fewer than {m?.min_samples ?? "–"} measurements. Never shown as unreachable.</li>
              <li className="flex flex-wrap items-center gap-2"><StatusBadge status="available" confidence="corroborated" /> at least {m ? m.available_ratio * 100 : "–"}% succeeded and agents of at least {m?.min_corroborating_owners ?? "–"} independent owners agree.</li>
              <li className="flex flex-wrap items-center gap-2"><StatusBadge status="available" /> the same, but from a single owner's agents.</li>
              <li className="flex flex-wrap items-center gap-2"><StatusBadge status="unreachable" /> at least {m ? m.unreachable_ratio * 100 : "–"}% failed.</li>
              <li className="flex flex-wrap items-center gap-2"><StatusBadge status="partial" /> anything in between.</li>
            </ul>
          </Section>
          <Section id="vantage" title="4. Community vs datacenter vantage points">
            <p>Agents declaring a datacenter network, including the optional reference agent run by an instance operator, are reported in a separate datacenter layer. They act as a control: if a service fails from a community network but succeeds from a datacenter in the same country, that difference is informative. Datacenter results never contribute to a country's community status.</p>
          </Section>
          <Section id="validation" title="5. Validating untrusted submissions">
            <p>Agents are run by volunteers and cannot be fully trusted. Every measurement passes a validation pipeline; failures are rejected with a reason and counted publicly below.</p>
            <ul className="space-y-1">{(m?.validators || []).map((v) => <li key={v.name}><code className="font-mono text-xs text-foreground">{v.name}</code>: {v.description}</li>)}</ul>
            <p>Each agent may submit at most {m?.agent_max_measurements_per_hour ?? "–"} measurements per hour, and measurements older than {m?.max_measurement_age_hours ?? "–"} hours are refused. Moderators can suspend an agent, which excludes all of its measurements from every aggregate.</p>
          </Section>
          <Section id="claims" title="6. Observations, not explanations">
            <p>WebBorders reports what was observed: for example “TCP connection reset for 9 of 10 measurements”. It never labels a service as government-blocked or censored on the basis of failed connectivity tests. Outages, routing incidents, misconfiguration, rate limiting and deliberate interference can all look identical from one vantage point. Attributing a cause requires corroborating evidence from independent sources, such as OONI's web connectivity data, operator statements or legal documents.</p>
          </Section>
          <Section id="privacy" title="7. Privacy">
            <p>Volunteer IP addresses are never stored. Rate limiting uses a keyed hash of the address that rotates daily. Agents are published only under random pseudonymous ids with country, network type and hour-rounded activity. Agent keys are stored as SHA-256 hashes. Measurements contain only the resolved addresses of the public service, never of the volunteer.</p>
          </Section>
          <Section id="limits" title="8. Known limitations">
            <ul className="list-disc space-y-1 pl-5">
              <li>Country and network type are self-declared by volunteers. Server-side verification is a proposed contributor task.</li>
              <li>A determined attacker could register several accounts. Corroboration counts distinct owners, rate limits apply, and moderators can suspend agents, but sybil resistance is not complete.</li>
              <li>Only the system resolver is used; resolver comparison and QUIC/HTTP3 checks are not yet implemented.</li>
              <li>Regions are reported at country level only.</li>
            </ul>
          </Section>
          <Section id="quality" title="9. Live data quality">
            <DataQuality />
            <p>Data licence for exports: {m?.data_license ?? "–"}. See also the <Link className="wb-link" to="/docs/methodology">full methodology document</Link>.</p>
          </Section>
        </div>
      </div>
    </div>
  );
}

import { Link } from "react-router-dom";
import { ArrowRight, EyeOff, FileCode2, Network, Scale, Server, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useApi } from "@/hooks/useApi";
import { WorldMap, MapLegend } from "@/components/map/WorldMap";
import { StatsWidget } from "@/visualizations/widgets/StatsWidget";
import { StatusBadge } from "@/components/common/StatusBadge";

const PIPELINE = [
  ["DNS", "Resolve the hostname with the volunteer's own resolver and record every answer."],
  ["TCP", "Open a connection to the first public address and time the handshake."],
  ["TLS", "Complete a fully verified TLS handshake and record version, cipher and certificate issuer."],
  ["HTTP", "Send one small GET request and check the status code and an expected public marker."],
];

const PRINCIPLES = [
  [Scale, "Observations, not accusations", "A failed test is evidence of what happened, not why. WebBorders never labels a service as blocked or censored from connectivity failures alone."],
  [Server, "Datacenter is not countrywide", "Cloud reference agents are always shown in a separate layer and never count towards a country's community status."],
  [EyeOff, "Volunteers stay private", "No volunteer IP addresses, names or emails are published. Agents appear only as pseudonymous ids."],
  [FileCode2, "Open by default", "Apache-2.0 code, documented REST API, JSON and CSV exports, and a public methodology with live thresholds."],
];

const COMPARISON = [
  ["Primary question", "Is this specific service usable from here, right now?", "Is a URL interfered with (censorship research)?", "How do networks route and perform?"],
  ["Unit of reporting", "Named services and APIs, status per country and vantage type", "Individual measurements and anomalies", "Raw ping, traceroute, DNS, TLS results"],
  ["Contribution", "Beginner-friendly service adapters, one file each", "Test lists and probe apps", "Hardware probes and anchors"],
  ["Alerting", "Public alert feed, RSS and signed webhooks", "Not the main focus", "User-defined measurements"],
];

export default function Landing() {
  const { data: stats } = useApi("/v1/stats");
  const { data: map } = useApi("/v1/map", { vantage: "community" });
  return (
    <div>
      <section className="relative overflow-hidden border-b">
        <div className="grid-backdrop pointer-events-none absolute inset-0" aria-hidden="true" />
        <div className="wb-container relative grid gap-12 py-16 lg:grid-cols-[1.05fr_1fr] lg:py-24">
          <div className="animate-fade-up">
            <p className="wb-eyebrow mb-5">Open internet availability intelligence</p>
            <h1 className="text-4xl font-extrabold leading-[1.05] sm:text-5xl lg:text-6xl" data-testid="landing-title">
              One internet.<br />Different experiences.<br /><span className="text-primary">Know the difference.</span>
            </h1>
            <p className="mt-6 max-w-xl text-base text-muted-foreground">
              WebBorders measures how websites, APIs and digital services behave across countries and networks, using volunteer
              agents that run small, polite DNS, TCP, TLS and HTTP checks against approved public endpoints.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild size="lg" data-testid="landing-open-dashboard"><Link to="/dashboard">Open the live dashboard <ArrowRight /></Link></Button>
              <Button asChild size="lg" variant="outline" data-testid="landing-run-agent"><Link to="/contribute">Run a monitoring agent</Link></Button>
            </div>
            <div className="mt-8 flex flex-wrap gap-2">
              {["available", "partial", "unreachable", "insufficient_data"].map((s) => <StatusBadge key={s} status={s} confidence="corroborated" />)}
            </div>
          </div>
          <div className="animate-fade-up [animation-delay:120ms]">
            <WorldMap countries={map?.countries} vantage="community" windowHours={map?.window_hours} height={380} testId="landing-map" />
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <MapLegend />
              <Link to="/map" className="text-xs font-medium text-primary hover:underline" data-testid="landing-map-link">Explore the map</Link>
            </div>
            <p className="mt-2 text-xs text-muted-foreground">Community layer. Countries are hatched until volunteer agents there submit enough measurements.</p>
          </div>
        </div>
      </section>

      <section className="wb-container py-12">
        <StatsWidget stats={stats} />
        <p className="mt-3 text-xs text-muted-foreground">Live figures from this deployment's database. No demo or simulated data is ever shown.</p>
      </section>

      <section className="wb-container grid gap-10 py-12 lg:grid-cols-[0.8fr_1.2fr]">
        <div>
          <p className="wb-eyebrow mb-3">What a measurement contains</p>
          <h2 className="text-2xl font-bold sm:text-3xl">Four phases, recorded separately</h2>
          <p className="mt-4 text-muted-foreground">
            Every measurement keeps per-phase timings and errors, so a failure can be located precisely: a missing DNS answer, a
            reset connection, an untrusted certificate or an unexpected response. The server re-classifies each result itself.
          </p>
          <Link to="/methodology" className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline" data-testid="landing-methodology-link">Read the methodology <ArrowRight className="h-4 w-4" /></Link>
        </div>
        <ol className="grid gap-4 sm:grid-cols-2">
          {PIPELINE.map(([name, text], i) => (
            <li key={name} className="wb-panel p-5">
              <div className="flex items-center gap-3">
                <span className="flex h-8 w-8 items-center justify-center rounded-md border border-primary/40 bg-primary/10 font-mono text-xs text-primary">0{i + 1}</span>
                <span className="font-display text-lg font-semibold">{name}</span>
              </div>
              <p className="mt-3 text-sm text-muted-foreground">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y bg-surface/50">
        <div className="wb-container grid gap-6 py-14 sm:grid-cols-2 lg:grid-cols-4">
          {PRINCIPLES.map(([Icon, title, text]) => (
            <div key={title}>
              <Icon className="h-5 w-5 text-primary" aria-hidden="true" />
              <h3 className="mt-3 text-base font-semibold">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="wb-container py-14">
        <p className="wb-eyebrow mb-3">Standing on shoulders</p>
        <h2 className="text-2xl font-bold sm:text-3xl">How WebBorders differs from OONI and RIPE Atlas</h2>
        <p className="mt-3 max-w-3xl text-muted-foreground">
          OONI and RIPE Atlas are mature, respected projects. WebBorders does not try to replace them. It focuses on a narrower,
          service-level question and links to their data wherever deeper investigation is needed.
        </p>
        <div className="mt-8 overflow-x-auto rounded-xl border">
          <table className="w-full min-w-[720px] text-sm" data-testid="landing-comparison-table">
            <thead className="bg-muted/50 text-left">
              <tr><th className="p-4" /><th className="p-4 text-primary">WebBorders</th><th className="p-4">OONI</th><th className="p-4">RIPE Atlas</th></tr>
            </thead>
            <tbody>
              {COMPARISON.map(([label, ...cells]) => (
                <tr key={label} className="border-t align-top">
                  <th className="p-4 text-left font-medium">{label}</th>
                  {cells.map((c, i) => <td key={i} className={`p-4 ${i === 0 ? "text-foreground" : "text-muted-foreground"}`}>{c}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="wb-container">
        <div className="wb-panel flex flex-col items-start justify-between gap-6 p-8 md:flex-row md:items-center">
          <div className="flex items-start gap-4">
            <Network className="mt-1 h-6 w-6 text-primary" aria-hidden="true" />
            <div>
              <h2 className="text-xl font-bold">Coverage comes from people, not from us</h2>
              <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Run a lightweight agent, add a service adapter, translate the interface or improve the methodology. Small contributions are welcome.</p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button asChild data-testid="landing-cta-contribute"><Link to="/contribute">Become a contributor</Link></Button>
            <Button asChild variant="outline" data-testid="landing-cta-security"><Link to="/docs/security"><ShieldCheck /> Security model</Link></Button>
          </div>
        </div>
      </section>
    </div>
  );
}

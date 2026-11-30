import { Link } from "react-router-dom";
import { CheckCircle2, Circle, CircleDot } from "lucide-react";
import { PageHeader, Panel, Loading } from "@/components/common/Page";
import { useApi } from "@/hooks/useApi";
import { formatDateTime, formatNumber, timeAgo } from "@/lib/status";

export const MILESTONES = [
  ["done", "M0 · Foundations", ["Repository layout, Apache-2.0 licence, contributor docs", "CI workflows for backend, agent and frontend"]],
  ["done", "M1 · Minimal viable platform", ["Stdlib-only agent with DNS/TCP/TLS/HTTP checks", "Authenticated ingestion with validation, duplicate detection and rate limits", "10 reviewed service adapters", "Dashboard, map, directory, history, compare, exports, alerts and webhooks"]],
  ["next", "M2 · Trust and verification", ["Optional GeoIP/ASN verification of declared locations", "Agent diversity requirements for corroboration", "Signed agent releases and reproducible builds"]],
  ["planned", "M3 · Depth", ["Sub-national regions", "Resolver comparison and DNS-over-HTTPS checks", "HTTP/3 (QUIC) reachability"]],
  ["planned", "M4 · Ecosystem", ["Translations", "Links to OONI measurements for corroboration", "Helm chart and additional deployment targets"]],
];

const ICON = { done: CheckCircle2, next: CircleDot, planned: Circle };
const LABEL = { done: "Complete", next: "Next", planned: "Planned" };

export default function Roadmap() {
  const { data: health, isLoading } = useApi("/v1/health", null, { refetchInterval: 60_000 });
  const { data: stats } = useApi("/v1/stats");
  const { data: tasks } = useApi("/v1/contributor-tasks");
  const ref = health?.reference_agent;
  return (
    <div className="wb-container">
      <PageHeader eyebrow="Project status" title="Status and roadmap" description="Live health of this instance and the project's milestones. Milestones describe intent, not commitments with dates." />
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_1.3fr]">
        <Panel title="This instance" testId="roadmap-health-panel">
          {isLoading ? <Loading /> : (
            <dl className="grid grid-cols-2 gap-y-3 text-sm">
              <dt className="text-muted-foreground">API status</dt><dd data-testid="roadmap-api-status" className="font-mono text-emerald-600 dark:text-emerald-400">{health.status}</dd>
              <dt className="text-muted-foreground">Version</dt><dd className="font-mono">{health.version}</dd>
              <dt className="text-muted-foreground">Methodology</dt><dd className="font-mono">{health.methodology_version}</dd>
              <dt className="text-muted-foreground">Reference agent</dt><dd className="font-mono">{ref.enabled ? `enabled${ref.country ? ` · ${ref.country}` : ""}` : "disabled"}</dd>
              <dt className="text-muted-foreground">Last reference run</dt><dd className="font-mono">{ref.last_run_at ? `${timeAgo(ref.last_run_at)}` : "not yet in this process"}</dd>
              <dt className="text-muted-foreground">Total measurements</dt><dd className="font-mono">{formatNumber(stats?.measurements_total)}</dd>
              <dt className="text-muted-foreground">Last measurement</dt><dd className="font-mono">{formatDateTime(stats?.last_measurement_at)}</dd>
              <dt className="text-muted-foreground">Open proposals</dt><dd className="font-mono">{tasks ? `${tasks.tasks.length} tasks` : "—"}</dd>
            </dl>
          )}
        </Panel>
        <Panel title="Milestones" actions={<Link to="/docs/roadmap" className="text-xs text-primary hover:underline" data-testid="roadmap-doc-link">ROADMAP.md</Link>} testId="roadmap-milestones">
          <ol className="space-y-6">
            {MILESTONES.map(([state, title, items]) => {
              const Icon = ICON[state];
              return (
                <li key={title} className="flex gap-3">
                  <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${state === "done" ? "text-emerald-500" : state === "next" ? "text-primary" : "text-muted-foreground"}`} aria-hidden="true" />
                  <div>
                    <p className="font-semibold">{title} <span className="ml-2 text-xs font-normal text-muted-foreground">{LABEL[state]}</span></p>
                    <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-muted-foreground">{items.map((i) => <li key={i}>{i}</li>)}</ul>
                  </div>
                </li>
              );
            })}
          </ol>
          <p className="mt-6 text-sm text-muted-foreground">Want to move a milestone forward? Pick one of the <Link to="/contribute#tasks" className="wb-link">proposed contributor tasks</Link>.</p>
        </Panel>
      </div>
    </div>
  );
}

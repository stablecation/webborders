import { Link } from "react-router-dom";
import { PageHeader } from "@/components/common/Page";
import { DatacenterNotice, Notice } from "@/components/common/Notice";
import { useApi } from "@/hooks/useApi";
import { timeAgo } from "@/lib/status";
import { DASHBOARD_WIDGETS } from "@/visualizations/registry";
import { StatsWidget } from "@/visualizations/widgets/StatsWidget";

const LiveIndicator = ({ last }) => (
  <span data-testid="dashboard-live-indicator" className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs text-muted-foreground">
    <span className="relative flex h-2 w-2">
      <span className="absolute inline-flex h-full w-full animate-pulse-ring rounded-full bg-emerald-500" />
      <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
    </span>
    Last measurement {timeAgo(last)}
  </span>
);

export default function Dashboard() {
  const { data: stats } = useApi("/v1/stats", null, { refetchInterval: 60_000 });
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Global monitoring"
        title="Global availability dashboard"
        description="Current status of every approved service, built only from accepted measurements. Community and datacenter vantage points are reported separately."
        actions={stats && <LiveIndicator last={stats.last_measurement_at} />}
      />
      <div className="mt-8 space-y-6">
        <StatsWidget stats={stats} />
        {stats && stats.agents_online.community === 0 && (
          <Notice tone="warn" title="No community agents are online yet" testId="dashboard-no-community-notice">
            Countrywide status needs volunteers. Until community agents submit measurements, every country shows insufficient data.{" "}
            <Link to="/contribute" className="wb-link" data-testid="dashboard-contribute-link">Run an agent</Link>.
          </Notice>
        )}
        <DatacenterNotice />
        <div className="grid gap-6 lg:grid-cols-3">
          {DASHBOARD_WIDGETS.map(({ id, component: Widget, span }) => (
            <div key={id} className={span === 2 ? "lg:col-span-2" : ""}><Widget /></div>
          ))}
        </div>
      </div>
    </div>
  );
}

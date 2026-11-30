import { Activity, Globe2, Radio, Server, Users } from "lucide-react";
import { StatCard } from "@/components/common/Page";
import { formatNumber, timeAgo } from "@/lib/status";

export const StatsWidget = ({ stats }) => (
  <div data-testid="stats-widget" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
    <StatCard testId="stat-services" label="Services" value={formatNumber(stats?.services_monitored)} hint="Approved adapters, enabled" icon={Radio} />
    <StatCard testId="stat-community-agents" label="Community agents" value={formatNumber(stats?.agents_online?.community)} hint="Online in the last 24h" icon={Users} />
    <StatCard testId="stat-datacenter-agents" label="Datacenter agents" value={formatNumber(stats?.agents_online?.datacenter)} hint="Reference vantage points" icon={Server} />
    <StatCard testId="stat-countries" label="Countries with data" value={`${formatNumber(stats?.countries_with_data?.community)} / ${formatNumber(stats?.countries_with_data?.datacenter)}`} hint={`Community / datacenter, last ${stats?.window_hours ?? "–"}h`} icon={Globe2} />
    <StatCard testId="stat-measurements" label="Measurements 24h" value={formatNumber(stats?.measurements_24h)} hint={`Last: ${timeAgo(stats?.last_measurement_at)}`} icon={Activity} />
  </div>
);

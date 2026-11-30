import { useState } from "react";
import { Link } from "react-router-dom";
import { Rss, Webhook } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PageHeader, Panel, Loading, ErrorState } from "@/components/common/Page";
import { Notice } from "@/components/common/Notice";
import { CopyButton } from "@/components/common/CodeBlock";
import { ServiceSelect } from "@/components/common/Filters";
import { EventList } from "@/components/EventList";
import { useApi } from "@/hooks/useApi";
import { API_BASE } from "@/lib/config";
import { useT } from "@/i18n";

const ALL = "__all__";
const RSS_URL = `${API_BASE}/v1/alerts/rss`;

export default function Alerts() {
  const t = useT();
  const [service, setService] = useState("");
  const [vantage, setVantage] = useState("");
  const { data, isLoading, error } = useApi("/v1/alerts", { service: service || undefined, vantage: vantage || undefined, limit: 100 }, { refetchInterval: 60_000 });
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Alerts"
        title="Significant availability changes"
        description="An event is recorded when the status of a service, for one country and vantage type, moves between available, partial and unreachable."
        actions={<>
          <Button asChild variant="outline" size="sm" data-testid="alerts-rss-link"><a href={RSS_URL} target="_blank" rel="noreferrer"><Rss /> RSS feed</a></Button>
          <CopyButton value={RSS_URL} label="Copy RSS URL" testId="alerts-rss-copy" />
          <Button asChild size="sm" data-testid="webhook-subscribe-button"><Link to="/account?tab=webhooks"><Webhook /> Subscribe via webhook</Link></Button>
        </>}
      />
      <Notice className="mt-6" title="Observations, not explanations">{t("common.observation_disclaimer")} Moving to or from insufficient data never triggers an alert.</Notice>
      <div className="mt-6 flex flex-wrap gap-3">
        <ServiceSelect value={service} onChange={setService} testId="alerts-service-filter" />
        <Select value={vantage || ALL} onValueChange={(v) => setVantage(v === ALL ? "" : v)}>
          <SelectTrigger className="w-48" data-testid="alerts-vantage-filter" aria-label="Vantage"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value={ALL}>All vantage types</SelectItem><SelectItem value="community">Community</SelectItem><SelectItem value="datacenter">Datacenter</SelectItem></SelectContent>
        </Select>
      </div>
      <Panel className="mt-6" testId="alerts-feed">
        {isLoading ? <Loading /> : error ? <ErrorState error={error} /> : <EventList items={data.items} testId="alerts-list" />}
      </Panel>
    </div>
  );
}

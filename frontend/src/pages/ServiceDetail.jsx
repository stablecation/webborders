import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ExternalLink } from "lucide-react";
import { useInfiniteQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PageHeader, Panel, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { DatacenterNotice } from "@/components/common/Notice";
import { CountrySelect, DaysSelect, VantageToggle } from "@/components/common/Filters";
import { ExportButtons } from "@/components/common/ExportButtons";
import { CountryStatusTable } from "@/components/StatusTables";
import { EventList } from "@/components/EventList";
import { EvidenceTable } from "@/components/evidence/EvidenceTable";
import { AvailabilityChart, LatencyChart } from "@/components/charts/Charts";
import { useApi } from "@/hooks/useApi";
import { fetchJson } from "@/lib/api";
import { REPOSITORY_PUBLISHED, repoLink } from "@/lib/config";
import { useT } from "@/i18n";

const ALL = "__all__";

const Overview = ({ data }) => {
  const t = useT();
  return (
    <div className="space-y-6">
      <Panel title="Community vantage points" description={t("vantage.community_hint")} testId="service-community-panel">
        {data.status.community.length ? <CountryStatusTable rows={data.status.community} vantage="community" testId="service-community-table" /> : (
          <EmptyState title="Insufficient data" description={`No community agent has measured this service in the last ${data.window_hours}h. Countries stay in this state until volunteers contribute.`} action={<Link to="/contribute" className="wb-link text-sm" data-testid="service-contribute-link">Run an agent</Link>} />
        )}
      </Panel>
      <Panel title="Datacenter reference" description={t("vantage.datacenter_hint")} testId="service-datacenter-panel">
        {data.status.datacenter.length ? <CountryStatusTable rows={data.status.datacenter} vantage="datacenter" testId="service-datacenter-table" /> : <EmptyState title="Insufficient data" description="No datacenter reference measurements in the current window." />}
      </Panel>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Observed problems" description={`Non-successful measurements in the last ${data.window_hours}h`} testId="service-failures-panel">
          {data.failures.length ? (
            <ul className="divide-y text-sm">
              {data.failures.map((f) => (
                <li key={`${f.vantage}-${f.stage}-${f.reason}`} className="flex items-center justify-between py-2">
                  <span>{t(`stage.${f.stage}`)}: {t(`reason.${f.reason}`)} <span className="text-xs text-muted-foreground">({t(`vantage.${f.vantage}`)})</span></span>
                  <span className="font-mono text-xs">{f.count}</span>
                </li>
              ))}
            </ul>
          ) : <p className="text-sm text-muted-foreground">No failed or partial measurements in this window.</p>}
        </Panel>
        <Panel title="Status changes" testId="service-events-panel"><EventList items={data.recent_events} compact testId="service-events" /></Panel>
      </div>
    </div>
  );
};

const HistoryTab = ({ slug }) => {
  const [country, setCountry] = useState("");
  const [vantage, setVantage] = useState("datacenter");
  const [days, setDays] = useState(7);
  const { data, isLoading } = useApi(`/v1/services/${slug}/history`, { country: country || undefined, vantage, days });
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <CountrySelect value={country} onChange={setCountry} testId="service-history-country" />
        <VantageToggle value={vantage} onChange={setVantage} testId="service-history-vantage" />
        <DaysSelect value={days} onChange={setDays} testId="service-history-days" />
        <ExportButtons params={{ service: slug, country, vantage, days }} testPrefix="service-history-export" />
      </div>
      {vantage === "datacenter" && <DatacenterNotice />}
      {isLoading ? <Loading /> : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel title="Measurement outcomes" description={`Per ${data.bucket}`}><AvailabilityChart series={data.series} bucket={data.bucket} testId="service-availability-chart" /></Panel>
          <Panel title="Median phase latency" description="Stacked DNS, TCP, TLS and HTTP medians"><LatencyChart series={data.series} bucket={data.bucket} testId="service-latency-chart" /></Panel>
        </div>
      )}
    </div>
  );
};

const EvidenceTab = ({ slug }) => {
  const [vantage, setVantage] = useState("");
  const [outcome, setOutcome] = useState("");
  const query = useInfiniteQuery({
    queryKey: ["evidence", slug, vantage, outcome],
    queryFn: ({ pageParam }) => fetchJson(`/v1/services/${slug}/measurements`, { vantage: vantage || undefined, outcome: outcome || undefined, before: pageParam || undefined, limit: 25 }),
    initialPageParam: null,
    getNextPageParam: (last) => last.next_before,
  });
  const items = query.data?.pages.flatMap((p) => p.items) || [];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <Select value={vantage || ALL} onValueChange={(v) => setVantage(v === ALL ? "" : v)}>
          <SelectTrigger className="w-48" data-testid="evidence-vantage-filter" aria-label="Vantage"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value={ALL}>All vantage types</SelectItem><SelectItem value="community">Community</SelectItem><SelectItem value="datacenter">Datacenter</SelectItem></SelectContent>
        </Select>
        <Select value={outcome || ALL} onValueChange={(v) => setOutcome(v === ALL ? "" : v)}>
          <SelectTrigger className="w-44" data-testid="evidence-outcome-filter" aria-label="Outcome"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value={ALL}>All outcomes</SelectItem><SelectItem value="ok">Succeeded</SelectItem><SelectItem value="partial">Partial</SelectItem><SelectItem value="failed">Failed</SelectItem></SelectContent>
        </Select>
      </div>
      <p className="text-xs text-muted-foreground">Click a row to inspect phase-level evidence. Agents are pseudonymous; volunteer IP addresses are never stored or shown.</p>
      {query.isLoading ? <Loading /> : query.error ? <ErrorState error={query.error} /> : items.length ? <EvidenceTable items={items} /> : <EmptyState title="No measurements match" />}
      {query.hasNextPage && <Button variant="outline" size="sm" onClick={() => query.fetchNextPage()} disabled={query.isFetchingNextPage} data-testid="evidence-load-more">Load older measurements</Button>}
    </div>
  );
};

const Definition = ({ service }) => (
  <div className="space-y-4" data-testid="service-definition">
    {service.targets.map((t) => (
      <div key={t.id} className="wb-panel p-5">
        <div className="flex flex-wrap items-center gap-2"><span className="font-mono text-sm font-semibold">{t.id}</span><span className="text-sm text-muted-foreground">{t.description}</span></div>
        <dl className="mt-3 grid gap-3 font-mono text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div><dt className="text-muted-foreground">Request</dt><dd className="break-all">{t.method} {t.url}</dd></div>
          <div><dt className="text-muted-foreground">Expected status</dt><dd>{t.expected_status.join(", ")}</dd></div>
          <div><dt className="text-muted-foreground">Expected marker</dt><dd>{t.body_marker ? `"${t.body_marker}"` : "not checked"}</dd></div>
          <div><dt className="text-muted-foreground">Redirects followed</dt><dd>{t.allow_redirect_hosts.length ? t.allow_redirect_hosts.join(", ") : "none"}</dd></div>
        </dl>
      </div>
    ))}
    {service.notes && <p className="text-sm text-muted-foreground">Note: {service.notes}</p>}
    <p className="text-sm text-muted-foreground">
      Adapter source: <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">{service.source_file}</code>
      {REPOSITORY_PUBLISHED && <> · <a className="wb-link" href={repoLink(`/blob/main/${service.source_file}`)} target="_blank" rel="noreferrer">view on GitHub</a></>}
      {" "}· <Link className="wb-link" to="/docs/adapters">How adapters work</Link>
    </p>
  </div>
);

export default function ServiceDetail() {
  const { slug } = useParams();
  const { data, isLoading, error } = useApi(`/v1/services/${slug}`);
  if (isLoading) return <div className="wb-container"><Loading /></div>;
  if (error) return <div className="wb-container py-10"><ErrorState error={error} /></div>;
  const s = data.service;
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow={`${s.kind} · ${s.category}`}
        title={s.name}
        description={s.description}
        actions={<>
          <Button asChild variant="outline" size="sm" data-testid="service-homepage-link"><a href={s.homepage} target="_blank" rel="noreferrer">Homepage <ExternalLink /></a></Button>
          <Button asChild variant="outline" size="sm" data-testid="service-compare-link"><Link to={`/compare?service=${s.slug}`}>Compare regions</Link></Button>
          <ExportButtons params={{ service: s.slug, days: 30 }} />
        </>}
      />
      {!s.active && <p className="mt-4 text-sm text-amber-600">Measurements for this service are currently paused by moderators.</p>}
      <Tabs defaultValue="overview" className="mt-6">
        <TabsList>
          <TabsTrigger value="overview" data-testid="service-tab-overview">Regional status</TabsTrigger>
          <TabsTrigger value="history" data-testid="service-tab-history">History</TabsTrigger>
          <TabsTrigger value="evidence" data-testid="service-tab-evidence">Evidence</TabsTrigger>
          <TabsTrigger value="definition" data-testid="service-tab-definition">Adapter</TabsTrigger>
        </TabsList>
        <TabsContent value="overview" className="mt-6"><Overview data={data} /></TabsContent>
        <TabsContent value="history" className="mt-6"><HistoryTab slug={slug} /></TabsContent>
        <TabsContent value="evidence" className="mt-6"><EvidenceTab slug={slug} /></TabsContent>
        <TabsContent value="definition" className="mt-6"><Definition service={s} /></TabsContent>
      </Tabs>
    </div>
  );
}

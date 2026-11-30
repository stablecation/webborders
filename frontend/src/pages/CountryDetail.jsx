import { Link, useParams } from "react-router-dom";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { PageHeader, Panel, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { DatacenterNotice } from "@/components/common/Notice";
import { StatusBadge } from "@/components/common/StatusBadge";
import { ExportButtons } from "@/components/common/ExportButtons";
import { EventList } from "@/components/EventList";
import { useApi } from "@/hooks/useApi";
import { formatMs, formatRatio, timeAgo } from "@/lib/status";
import { useT } from "@/i18n";

const ServicesTable = ({ rows, vantage }) => (
  <div className="overflow-x-auto rounded-lg border">
    <Table data-testid={`country-services-${vantage}`}>
      <TableHeader>
        <TableRow>
          <TableHead>Service</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Success</TableHead>
          <TableHead className="text-right">Median</TableHead><TableHead className="text-right">Samples</TableHead><TableHead className="text-right">Last</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((r) => (
          <TableRow key={r.service_slug}>
            <TableCell><Link className="wb-link" to={`/services/${r.service_slug}`}>{r.service_name}</Link></TableCell>
            <TableCell><StatusBadge status={r.status} confidence={r.confidence} vantage={vantage} /></TableCell>
            <TableCell className="text-right font-mono text-xs">{formatRatio(r.ok_ratio)}</TableCell>
            <TableCell className="text-right font-mono text-xs">{formatMs(r.median_ms)}</TableCell>
            <TableCell className="text-right font-mono text-xs">{r.samples}</TableCell>
            <TableCell className="text-right text-xs text-muted-foreground">{r.last_at ? timeAgo(r.last_at) : "—"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  </div>
);

export default function CountryDetail() {
  const t = useT();
  const { code } = useParams();
  const { data, isLoading, error } = useApi(`/v1/countries/${code}`);
  if (isLoading) return <div className="wb-container"><Loading /></div>;
  if (error) return <div className="wb-container py-10"><ErrorState error={error} /></div>;
  const c = data.country;
  const communityAgents = data.agents_online.filter((a) => a.vantage === "community");
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow={`${c.subregion} · ${code.toUpperCase()}`}
        title={c.name}
        description={`Status of every approved service as observed from ${c.name} in the last ${data.window_hours}h.`}
        actions={<>
          <Button asChild variant="outline" size="sm" data-testid="country-history-link"><Link to={`/history?country=${c.code}`}>Historical availability</Link></Button>
          <ExportButtons params={{ country: c.code, days: 30 }} testPrefix="country-export" />
        </>}
      />
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_320px] [&>*]:min-w-0">
        <Tabs defaultValue="community">
          <TabsList>
            <TabsTrigger value="community" data-testid="country-tab-community">{t("vantage.community")}</TabsTrigger>
            <TabsTrigger value="datacenter" data-testid="country-tab-datacenter">{t("vantage.datacenter")}</TabsTrigger>
          </TabsList>
          <TabsContent value="community" className="mt-4 space-y-4">
            {!communityAgents.length && (
              <EmptyState title="No community agents online in this country" description="All services show insufficient data for community vantage points here. A single volunteer agent changes that."
                action={<Link to="/contribute" className="wb-link text-sm" data-testid="country-contribute-link">Run an agent from {c.name}</Link>} />
            )}
            <ServicesTable rows={data.services.community} vantage="community" />
          </TabsContent>
          <TabsContent value="datacenter" className="mt-4 space-y-4">
            <DatacenterNotice />
            <ServicesTable rows={data.services.datacenter} vantage="datacenter" />
          </TabsContent>
        </Tabs>
        <div className="space-y-6">
          <Panel title="Agents online (24h)" testId="country-agents-panel">
            {data.agents_online.length ? (
              <ul className="space-y-2 text-sm">
                {data.agents_online.map((a) => (
                  <li key={`${a.vantage}-${a.network_type}`} className="flex justify-between"><span>{t(`vantage.${a.vantage}`)} · {a.network_type}</span><span className="font-mono">{a.count}</span></li>
                ))}
              </ul>
            ) : <p className="text-sm text-muted-foreground">No agents online.</p>}
          </Panel>
          <Panel title="Recent status changes" testId="country-events-panel"><EventList items={data.recent_events} compact testId="country-events" /></Panel>
        </div>
      </div>
    </div>
  );
}

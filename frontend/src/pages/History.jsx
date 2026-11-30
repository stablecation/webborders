import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { PageHeader, Panel, Loading, ErrorState } from "@/components/common/Page";
import { DatacenterNotice } from "@/components/common/Notice";
import { CountrySelect, DaysSelect, ServiceSelect, VantageToggle } from "@/components/common/Filters";
import { ExportButtons } from "@/components/common/ExportButtons";
import { AvailabilityChart, LatencyChart } from "@/components/charts/Charts";
import { EventList } from "@/components/EventList";
import { useApi } from "@/hooks/useApi";
import { formatNumber, formatRatio } from "@/lib/status";

export default function History() {
  const [params] = useSearchParams();
  const [service, setService] = useState(params.get("service") || "");
  const [country, setCountry] = useState(params.get("country") || "");
  const [vantage, setVantage] = useState(params.get("vantage") || "community");
  const [days, setDays] = useState(7);
  const { data, isLoading, error } = useApi("/v1/history", { service: service || undefined, country: country || undefined, vantage, days });
  const totals = (data?.series || []).reduce((acc, p) => ({ samples: acc.samples + p.samples, ok: acc.ok + p.ok }), { samples: 0, ok: 0 });
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Historical availability"
        title="How availability changed over time"
        description="Outcome counts and median phase latency per period. Periods without measurements stay empty; nothing is interpolated."
        actions={<ExportButtons params={{ service, country, vantage, days }} testPrefix="history-export" />}
      />
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <ServiceSelect value={service} onChange={setService} testId="history-service-select" />
        <CountrySelect value={country} onChange={setCountry} testId="history-country-select" />
        <VantageToggle value={vantage} onChange={setVantage} testId="history-vantage-toggle" />
        <DaysSelect value={days} onChange={setDays} testId="history-days-select" />
      </div>
      {vantage === "datacenter" && <DatacenterNotice className="mt-4" />}
      {isLoading ? <Loading /> : error ? <ErrorState error={error} className="mt-6" /> : (
        <div className="mt-6 space-y-6">
          <p className="text-sm text-muted-foreground" data-testid="history-summary">
            {formatNumber(totals.samples)} measurements in this range · {totals.samples ? formatRatio(totals.ok / totals.samples) : "—"} fully succeeded
          </p>
          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title="Measurement outcomes" description={`Per ${data.bucket}`}><AvailabilityChart series={data.series} bucket={data.bucket} testId="history-availability-chart" /></Panel>
            <Panel title="Median phase latency" description="DNS, TCP, TLS and HTTP medians"><LatencyChart series={data.series} bucket={data.bucket} testId="history-latency-chart" /></Panel>
          </div>
          <Panel title="Timeline of status changes" description="Significant transitions in the selected range" testId="history-timeline">
            <EventList items={data.events} testId="history-events" />
          </Panel>
        </div>
      )}
    </div>
  );
}

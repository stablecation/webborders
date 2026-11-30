import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { X } from "lucide-react";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PageHeader, Panel, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { DatacenterNotice } from "@/components/common/Notice";
import { CountrySelect, DaysSelect, ServiceSelect, VantageToggle } from "@/components/common/Filters";
import { StatusBadge } from "@/components/common/StatusBadge";
import { CompareChart } from "@/components/charts/Charts";
import { useApi } from "@/hooks/useApi";
import { formatMs, formatRatio } from "@/lib/status";

const Chips = ({ values, onRemove, testPrefix }) => (
  <div className="flex flex-wrap gap-2">
    {values.map((v) => (
      <span key={v} className="inline-flex items-center gap-1 rounded-full border bg-muted/40 px-2.5 py-1 font-mono text-xs">
        {v}
        <button type="button" onClick={() => onRemove(v)} aria-label={`Remove ${v}`} data-testid={`${testPrefix}-remove-${v}`} className="rounded-full p-0.5 hover:bg-accent"><X className="h-3 w-3" /></button>
      </span>
    ))}
  </div>
);

export default function Compare() {
  const [params] = useSearchParams();
  const [mode, setMode] = useState("regions");
  const [service, setService] = useState(params.get("service") || "wikipedia");
  const [countries, setCountries] = useState([]);
  const [country, setCountry] = useState("");
  const [services, setServices] = useState([]);
  const [vantage, setVantage] = useState("datacenter");
  const [days, setDays] = useState(7);
  const add = (list, setList, max) => (v) => v && !list.includes(v) && list.length < max && setList([...list, v]);

  const query = mode === "regions"
    ? { services: service, countries: countries.join(",") }
    : { services: services.join(","), countries: country };
  const ready = Boolean(query.services && query.countries);
  const { data, isLoading, error } = useApi("/v1/compare", { ...query, vantage, days }, { enabled: ready });

  return (
    <div className="wb-container">
      <PageHeader eyebrow="Compare" title="Compare services and regions" description="See the same service across several countries, or several services in one country, side by side." />
      <Tabs value={mode} onValueChange={setMode} className="mt-6">
        <TabsList className="h-auto flex-wrap justify-start">
          <TabsTrigger value="regions" data-testid="compare-mode-regions">One service, many regions</TabsTrigger>
          <TabsTrigger value="services" data-testid="compare-mode-services">Many services, one region</TabsTrigger>
        </TabsList>
      </Tabs>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        {mode === "regions" ? (
          <>
            <ServiceSelect value={service} onChange={(v) => setService(v || "wikipedia")} allowAll={false} testId="compare-service-select-a" />
            <CountrySelect value="" onChange={add(countries, setCountries, 6)} allowAll={false} placeholder="Add a country (max 6)" testId="compare-region-select" />
          </>
        ) : (
          <>
            <CountrySelect value={country} onChange={setCountry} allowAll={false} placeholder="Choose a country" testId="compare-region-select" />
            <ServiceSelect value="" onChange={add(services, setServices, 4)} allowAll={false} placeholder="Add a service (max 4)" testId="compare-service-select-b" />
          </>
        )}
        <VantageToggle value={vantage} onChange={setVantage} testId="compare-vantage-toggle" />
        <DaysSelect value={days} onChange={setDays} options={[1, 7, 30]} testId="compare-days-select" />
      </div>
      <div className="mt-3">
        {mode === "regions" ? <Chips values={countries} onRemove={(v) => setCountries(countries.filter((c) => c !== v))} testPrefix="compare-country" />
          : <Chips values={services} onRemove={(v) => setServices(services.filter((s) => s !== v))} testPrefix="compare-service" />}
      </div>
      {vantage === "datacenter" && <DatacenterNotice className="mt-4" />}
      <div className="mt-6 space-y-6">
        {!ready ? (
          <EmptyState testId="compare-prompt" title={mode === "regions" ? "Add at least one country" : "Choose a country and add services"} description="Combinations without recent measurements are shown as insufficient data." />
        ) : isLoading ? <Loading /> : error ? <ErrorState error={error} /> : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="compare-results">
              {data.items.map((item) => (
                <div key={`${item.service_slug}-${item.country}`} className="wb-panel p-5" data-testid={`compare-card-${item.service_slug}-${item.country}`}>
                  <p className="text-sm font-semibold">{item.service_name}</p>
                  <p className="text-xs text-muted-foreground">{item.country_name} ({item.country})</p>
                  <div className="mt-3"><StatusBadge status={item.current.status} confidence={item.current.confidence} vantage={vantage} /></div>
                  <dl className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                    <div><dt className="text-muted-foreground">Success</dt><dd>{formatRatio(item.current.ok_ratio)}</dd></div>
                    <div><dt className="text-muted-foreground">Median</dt><dd>{formatMs(item.current.median_ms)}</dd></div>
                    <div><dt className="text-muted-foreground">Samples</dt><dd>{item.current.samples}</dd></div>
                  </dl>
                </div>
              ))}
            </div>
            <Panel title="Share of fully successful measurements" description={`Per ${data.bucket}`}><CompareChart items={data.items} bucket={data.bucket} testId="compare-ratio-chart" /></Panel>
            <Panel title="Median total response time" description={`Per ${data.bucket}`}><CompareChart items={data.items} bucket={data.bucket} metric="median_ms" testId="compare-latency-chart" /></Panel>
          </>
        )}
      </div>
    </div>
  );
}

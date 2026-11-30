import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { PageHeader, Panel, Loading, ErrorState } from "@/components/common/Page";
import { DatacenterNotice, Notice } from "@/components/common/Notice";
import { ServiceSelect, VantageToggle } from "@/components/common/Filters";
import { StatusBadge } from "@/components/common/StatusBadge";
import { WorldMap, MapLegend } from "@/components/map/WorldMap";
import { useApi } from "@/hooks/useApi";
import { formatMs, formatRatio } from "@/lib/status";
import { useT } from "@/i18n";

const CountryList = ({ countries, vantage, service }) => (
  <ul className="divide-y" data-testid="map-country-list">
    {countries.map((c) => (
      <li key={c.country} className="flex items-center justify-between gap-3 py-2.5">
        <Link to={`/countries/${c.country}`} className="text-sm hover:underline">{c.country_name} <span className="font-mono text-xs text-muted-foreground">{c.country}</span></Link>
        <div className="flex shrink-0 items-center gap-2">
          {service && <span className="whitespace-nowrap font-mono text-[11px] text-muted-foreground">{formatRatio(c.ok_ratio)} · {formatMs(c.median_ms)}</span>}
          <StatusBadge status={c.status} confidence={c.confidence} vantage={vantage} />
        </div>
      </li>
    ))}
  </ul>
);

export default function MapPage() {
  const t = useT();
  const navigate = useNavigate();
  const [service, setService] = useState("");
  const [vantage, setVantage] = useState("community");
  const { data, isLoading, error } = useApi("/v1/map", { service: service || undefined, vantage });
  const countries = data?.countries || [];
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Interactive world map"
        title="Availability by country"
        description={service ? "Status of the selected service per country." : "Overview across all services: a country is available only when every service with data is available."}
        actions={<><ServiceSelect value={service} onChange={setService} testId="map-service-select" /><VantageToggle value={vantage} onChange={setVantage} testId="map-vantage-toggle" /></>}
      />
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-3">
          {error ? <ErrorState error={error} /> : <WorldMap countries={countries} vantage={vantage} windowHours={data?.window_hours} onSelect={(code) => navigate(`/countries/${code}`)} height={560} />}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <MapLegend />
            <span className="text-xs text-muted-foreground">Hover for details · click a country to open it · window: last {data?.window_hours ?? "–"}h</span>
          </div>
        </div>
        <div className="space-y-4">
          {vantage === "datacenter" ? <DatacenterNotice /> : (
            <Notice title={t("vantage.community")}>{t("vantage.community_hint")} {t("common.observation_disclaimer")}</Notice>
          )}
          <Panel title={`Countries with ${t(`vantage.${vantage}`).toLowerCase()} data`} testId="map-countries-panel">
            {isLoading ? <Loading /> : countries.length ? <CountryList countries={countries} vantage={vantage} service={service} /> : (
              <div className="space-y-3 text-sm text-muted-foreground" data-testid="map-no-data">
                <p>No {vantage} measurements in the last {data?.window_hours}h. Every country shows <strong>insufficient data</strong>.</p>
                {vantage === "community" && (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" onClick={() => setVantage("datacenter")} data-testid="map-switch-datacenter">View datacenter layer</Button>
                    <Button size="sm" asChild data-testid="map-contribute"><Link to="/contribute">Run an agent</Link></Button>
                  </div>
                )}
              </div>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}

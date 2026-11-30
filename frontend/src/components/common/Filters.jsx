import { useApi } from "@/hooks/useApi";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { useT } from "@/i18n";

const ALL = "__all__";

export const ServiceSelect = ({ value, onChange, allowAll = true, testId = "service-select", className = "w-full sm:w-56", placeholder = "Service" }) => {
  const { data } = useApi("/v1/services");
  return (
    <Select value={value || (allowAll ? ALL : "")} onValueChange={(v) => onChange(v === ALL ? "" : v)}>
      <SelectTrigger data-testid={testId} className={className} aria-label="Service">
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        {allowAll && <SelectItem value={ALL}>All services</SelectItem>}
        {(data?.items || []).map((s) => (
          <SelectItem key={s.slug} value={s.slug}>{s.name}</SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
};

export const CountrySelect = ({ value, onChange, allowAll = true, testId = "country-select", className = "w-full sm:w-56", placeholder = "Country" }) => {
  const { data } = useApi("/v1/countries");
  const items = [...(data?.items || [])].sort((a, b) => a.name.localeCompare(b.name));
  return (
    <Select value={value || (allowAll ? ALL : "")} onValueChange={(v) => onChange(v === ALL ? "" : v)}>
      <SelectTrigger data-testid={testId} className={className} aria-label="Country">
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent className="max-h-80">
        {allowAll && <SelectItem value={ALL}>All countries</SelectItem>}
        {items.map((c) => (
          <SelectItem key={c.code} value={c.code}>{c.name} ({c.code})</SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
};

export const VantageToggle = ({ value, onChange, testId = "vantage-toggle" }) => {
  const t = useT();
  return (
    <ToggleGroup type="single" value={value} onValueChange={(v) => v && onChange(v)} data-testid={testId} className="rounded-lg border p-1">
      {["community", "datacenter"].map((v) => (
        <ToggleGroupItem key={v} value={v} data-testid={`${testId}-${v}`} className="h-8 px-3 text-xs data-[state=on]:bg-primary data-[state=on]:text-primary-foreground">
          {t(`vantage.${v}`)}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  );
};

export const DaysSelect = ({ value, onChange, options = [1, 7, 30, 90], testId = "days-select" }) => (
  <Select value={String(value)} onValueChange={(v) => onChange(Number(v))}>
    <SelectTrigger data-testid={testId} className="w-36" aria-label="Time range">
      <SelectValue />
    </SelectTrigger>
    <SelectContent>
      {options.map((d) => (
        <SelectItem key={d} value={String(d)}>{d === 1 ? "Last 24 hours" : `Last ${d} days`}</SelectItem>
      ))}
    </SelectContent>
  </Select>
);

import { useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PageHeader, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { StatusBadge } from "@/components/common/StatusBadge";
import { ExportButtons } from "@/components/common/ExportButtons";
import { useApi } from "@/hooks/useApi";
import { formatMs } from "@/lib/status";

const ALL = "__all__";

const ServiceRow = ({ s }) => {
  const dc = s.datacenter.rows || [];
  const c = s.community;
  return (
    <Link to={`/services/${s.slug}`} data-testid={`service-card-${s.slug}`} className="wb-panel group grid gap-4 p-5 transition-colors hover:border-primary/50 md:grid-cols-[1.4fr_1fr_1fr] md:items-center">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-base font-semibold group-hover:text-primary">{s.name}</h2>
          <span className="rounded border px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{s.kind}</span>
          <span className="rounded border px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{s.category}</span>
          {!s.active && <span className="rounded border border-amber-500/40 px-1.5 py-0.5 text-[10px] text-amber-600">paused</span>}
        </div>
        <p className="mt-1.5 text-sm text-muted-foreground">{s.description}</p>
      </div>
      <div>
        <p className="wb-eyebrow mb-1.5">Community</p>
        {c.countries_measured ? (
          <p className="text-sm"><span className="font-mono">{c.countries_measured}</span> countries · <span className="text-emerald-600 dark:text-emerald-400">{c.counts.available} available</span> · <span className="text-amber-600 dark:text-amber-400">{c.counts.partial} partial</span> · <span className="text-rose-600 dark:text-rose-400">{c.counts.unreachable} unreachable</span></p>
        ) : <StatusBadge status="insufficient_data" />}
      </div>
      <div>
        <p className="wb-eyebrow mb-1.5">Datacenter reference</p>
        {dc.length ? dc.slice(0, 2).map((r) => (
          <div key={r.country} className="flex items-center gap-2">
            <StatusBadge status={r.status} vantage="datacenter" />
            <span className="font-mono text-xs text-muted-foreground">{r.country} · {formatMs(r.median_ms)}</span>
          </div>
        )) : <StatusBadge status="insufficient_data" />}
      </div>
    </Link>
  );
};

export default function Services() {
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const { data, isLoading, error } = useApi("/v1/services", { q: q || undefined, category: category || undefined });
  const { data: all } = useApi("/v1/services");
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Service directory"
        title="Monitored websites, APIs and services"
        description="Each service is defined by a small, reviewed adapter file listing the public endpoints agents may measure and the response expected from them."
        actions={<ExportButtons params={{ days: 30 }} testPrefix="services-export" />}
      />
      <div className="mt-6 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search services, tags or categories" className="pl-9" data-testid="service-search-input" aria-label="Search services" />
        </div>
        <Select value={category || ALL} onValueChange={(v) => setCategory(v === ALL ? "" : v)}>
          <SelectTrigger className="sm:w-52" data-testid="service-category-filter" aria-label="Category"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All categories</SelectItem>
            {(all?.categories || []).map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>
      <div className="mt-6 space-y-3" data-testid="service-list">
        {isLoading ? <Loading /> : error ? <ErrorState error={error} /> : data.items.length ? data.items.map((s) => <ServiceRow key={s.slug} s={s} />) : (
          <EmptyState title="No services match your search" description="Missing a service? Anyone can propose one by adding a single adapter file." action={<Link to="/docs/adapters" className="wb-link text-sm" data-testid="services-adapter-guide">Read the adapter guide</Link>} />
        )}
      </div>
      <p className="mt-4 text-xs text-muted-foreground">{data ? `${data.items.length} of ${data.total} services · status window: last ${data.window_hours}h` : ""}</p>
    </div>
  );
}

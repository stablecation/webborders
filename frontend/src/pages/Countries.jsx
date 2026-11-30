import { useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader, Loading, ErrorState } from "@/components/common/Page";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useApi } from "@/hooks/useApi";

export default function Countries() {
  const [q, setQ] = useState("");
  const { data, isLoading, error } = useApi("/v1/countries");
  const items = (data?.items || []).filter((c) => !q || c.name.toLowerCase().includes(q.toLowerCase()) || c.code === q.toUpperCase());
  const withData = (data?.items || []).filter((c) => c.community.samples || c.datacenter.samples).length;
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Countries"
        title="Coverage and status by country"
        description={`${withData} of ${data?.items.length ?? "–"} countries have any measurements in the last ${data?.window_hours ?? "–"}h. All others show insufficient data.`}
      />
      <div className="relative mt-6 max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by name or ISO code" className="pl-9" data-testid="country-search-input" aria-label="Search countries" />
      </div>
      <div className="mt-6 overflow-x-auto rounded-lg border">
        {isLoading ? <Loading className="px-4" /> : error ? <ErrorState error={error} /> : (
          <Table data-testid="country-table">
            <TableHeader>
              <TableRow>
                <TableHead>Country</TableHead>
                <TableHead>Region</TableHead>
                <TableHead>Community status</TableHead>
                <TableHead className="text-right">Community agents</TableHead>
                <TableHead>Datacenter reference</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((c) => (
                <TableRow key={c.code} data-testid={`country-row-${c.code}`}>
                  <TableCell><Link className="wb-link" to={`/countries/${c.code}`}>{c.name}</Link> <span className="ml-1 font-mono text-xs text-muted-foreground">{c.code}</span></TableCell>
                  <TableCell className="text-xs text-muted-foreground">{c.subregion}</TableCell>
                  <TableCell><StatusBadge status={c.community.status} vantage="community" /></TableCell>
                  <TableCell className="text-right font-mono text-xs">{c.community.agents_online}</TableCell>
                  <TableCell><StatusBadge status={c.datacenter.status} vantage="datacenter" /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>
      <p className="mt-3 text-xs text-muted-foreground">Country list derived from Natural Earth admin-0 boundaries (public domain). Sub-national regions are on the roadmap.</p>
    </div>
  );
}

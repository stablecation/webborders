import { Link } from "react-router-dom";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader, Panel, StatCard, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { VantageBadge } from "@/components/common/VantageBadge";
import { useApi } from "@/hooks/useApi";
import { formatNumber, timeAgo } from "@/lib/status";

export default function Coverage() {
  const { data, isLoading, error } = useApi("/v1/coverage");
  if (isLoading) return <div className="wb-container"><Loading /></div>;
  if (error) return <div className="wb-container py-10"><ErrorState error={error} /></div>;
  const { totals, countries, agents } = data;
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Contributor dashboard"
        title="Verified monitoring coverage"
        description="Coverage counts only measurements that passed validation. Agents are listed by pseudonymous id: no names, emails, labels, IP addresses or exact timestamps are published."
      />
      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard testId="coverage-total-agents" label="Registered agents" value={formatNumber(totals.agents)} />
        <StatCard testId="coverage-online-agents" label="Online (24h)" value={formatNumber(totals.online)} />
        <StatCard testId="coverage-community-countries" label="Community countries" value={formatNumber(totals.community_countries)} />
        <StatCard testId="coverage-accepted" label="Accepted measurements" value={formatNumber(totals.accepted_measurements)} />
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_1.4fr] [&>*]:min-w-0">
        <Panel title="Coverage by country" testId="coverage-countries-panel">
          {countries.length ? (
            <ul className="divide-y text-sm">
              {countries.map((c) => (
                <li key={`${c.country}-${c.vantage}`} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="flex items-center gap-2"><Link className="wb-link" to={`/countries/${c.country}`}>{c.country_name}</Link><VantageBadge vantage={c.vantage} /></span>
                  <span className="font-mono text-xs text-muted-foreground">{c.online}/{c.agents} online · {formatNumber(c.accepted_measurements)} accepted</span>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="No agents registered yet" action={<Link to="/contribute" className="wb-link text-sm">Run the first one</Link>} />}
        </Panel>
        <Panel title="Agents" description="Pseudonymous identifiers only" testId="coverage-agents-panel">
          <div className="overflow-x-auto">
            <Table data-testid="coverage-agents-table">
              <TableHeader>
                <TableRow><TableHead>Agent</TableHead><TableHead>Country</TableHead><TableHead>Network</TableHead><TableHead>Trust</TableHead><TableHead className="text-right">Accepted</TableHead><TableHead className="text-right">Last seen</TableHead></TableRow>
              </TableHeader>
              <TableBody>
                {agents.map((a) => (
                  <TableRow key={a.public_id}>
                    <TableCell className="font-mono text-xs">{a.public_id}{a.status === "suspended" && <span className="ml-2 text-amber-600">suspended</span>}</TableCell>
                    <TableCell className="text-xs">{a.country}</TableCell>
                    <TableCell><VantageBadge vantage={a.vantage} /> <span className="ml-1 text-xs text-muted-foreground">{a.network_type}</span></TableCell>
                    <TableCell className="text-xs">{a.trust}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{formatNumber(a.accepted_count)}</TableCell>
                    <TableCell className="text-right text-xs text-muted-foreground">{a.last_seen_hour ? timeAgo(a.last_seen_hour) : "never"}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <p className="mt-3 text-xs text-muted-foreground">New volunteer agents start in probation and become established after 7 days and 100 accepted measurements. Last-seen times are rounded to the hour.</p>
        </Panel>
      </div>
    </div>
  );
}

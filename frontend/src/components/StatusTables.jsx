import { Link } from "react-router-dom";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { StatusBadge } from "@/components/common/StatusBadge";
import { formatMs, formatRatio, timeAgo } from "@/lib/status";

// Rows from /v1/services/{slug}: per-country status for one vantage.
export const CountryStatusTable = ({ rows, vantage, testId }) => (
  <div data-testid={testId} className="overflow-x-auto rounded-lg border">
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Country</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Success</TableHead>
          <TableHead className="text-right">Median</TableHead>
          <TableHead className="text-right">Samples</TableHead>
          <TableHead className="text-right">Agents</TableHead>
          <TableHead className="text-right">Last</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((r) => (
          <TableRow key={r.country}>
            <TableCell><Link to={`/countries/${r.country}`} className="wb-link">{r.country_name}</Link> <span className="ml-1 font-mono text-xs text-muted-foreground">{r.country}</span></TableCell>
            <TableCell><StatusBadge status={r.status} confidence={r.confidence} vantage={vantage} testId={`status-${vantage}-${r.country}`} /></TableCell>
            <TableCell className="text-right font-mono text-xs">{formatRatio(r.ok_ratio)}</TableCell>
            <TableCell className="text-right font-mono text-xs">{formatMs(r.median_ms)}</TableCell>
            <TableCell className="text-right font-mono text-xs">{r.samples}</TableCell>
            <TableCell className="text-right font-mono text-xs">{r.agents}</TableCell>
            <TableCell className="text-right text-xs text-muted-foreground">{timeAgo(r.last_at)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  </div>
);

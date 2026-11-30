import { Fragment, useState } from "react";
import { ChevronDown, ChevronRight, CircleCheck, CircleX, Minus } from "lucide-react";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { OutcomeBadge } from "@/components/common/StatusBadge";
import { VantageBadge } from "@/components/common/VantageBadge";
import { formatDateTime, formatMs, STAGES } from "@/lib/status";
import { useT } from "@/i18n";

const PhaseCell = ({ phase }) => {
  if (!phase) return <span className="inline-flex items-center gap-1 text-muted-foreground"><Minus className="h-3.5 w-3.5" /> skipped</span>;
  const Icon = phase.ok ? CircleCheck : CircleX;
  return (
    <span className={`inline-flex items-center gap-1 font-mono text-xs ${phase.ok ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"}`}>
      <Icon className="h-3.5 w-3.5" aria-label={phase.ok ? "passed" : "failed"} /> {formatMs(phase.duration_ms)}
    </span>
  );
};

const Detail = ({ label, value }) => (
  <div className="min-w-0">
    <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">{label}</dt>
    <dd className="truncate font-mono text-xs" title={typeof value === "string" ? value : undefined}>{value ?? "—"}</dd>
  </div>
);

const EvidenceDetails = ({ m }) => {
  const t = useT();
  return (
    <dl className="grid gap-4 p-4 sm:grid-cols-2 lg:grid-cols-4">
      <Detail label="Measurement" value={m.id} />
      <Detail label="Agent (pseudonymous)" value={m.agent} />
      <Detail label="Network type" value={`${m.network_type}${m.asn ? ` · AS${m.asn}` : ""}`} />
      <Detail label="Agent version" value={m.agent_version} />
      <Detail label="DNS answers" value={m.dns?.addresses?.join(", ") || (m.dns?.error ? t(`reason.${m.dns.error}`) : "—")} />
      <Detail label="TCP peer" value={m.tcp?.address ? `${m.tcp.address}:${m.tcp.port}` : m.tcp?.error && t(`reason.${m.tcp.error}`)} />
      <Detail label="TLS" value={m.tls ? (m.tls.ok ? `${m.tls.version} · ${m.tls.cipher}` : t(`reason.${m.tls.error}`)) : null} />
      <Detail label="Certificate" value={m.tls?.ok ? `${m.tls.cert_subject} · ${m.tls.cert_issuer}` : null} />
      <Detail label="HTTP status" value={m.http?.status_code} />
      <Detail label="Time to first byte" value={m.http?.ttfb_ms !== undefined ? formatMs(m.http?.ttfb_ms) : null} />
      <Detail label="Body inspected" value={m.http ? `${m.http.body_bytes} bytes${m.http.body_truncated ? " (truncated)" : ""}` : null} />
      <Detail label="Expected content" value={m.http?.marker_found === null || m.http?.marker_found === undefined ? "not checked" : m.http.marker_found ? "found" : "missing"} />
      <Detail label="Body SHA-256" value={m.http?.body_sha256} />
      <Detail label="Redirect" value={m.http?.redirect_host} />
      <Detail label="Flags" value={m.flags?.length ? m.flags.join(", ") : "none"} />
    </dl>
  );
};

export const EvidenceTable = ({ items = [], testId = "evidence-table-container" }) => {
  const t = useT();
  const [open, setOpen] = useState(null);
  return (
    <div data-testid={testId} className="overflow-x-auto rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-8" />
            <TableHead>Time</TableHead>
            <TableHead>Origin</TableHead>
            <TableHead>Outcome</TableHead>
            {STAGES.map((s) => <TableHead key={s} data-testid={`evidence-stage-${s}`}>{t(`stage.${s}`)}</TableHead>)}
            <TableHead className="text-right">Total</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {items.map((m) => (
            <Fragment key={m.id}>
              <TableRow data-testid={`evidence-row-${m.id}`} className="cursor-pointer" onClick={() => setOpen(open === m.id ? null : m.id)}>
                <TableCell>{open === m.id ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}</TableCell>
                <TableCell className="whitespace-nowrap text-xs">{formatDateTime(m.started_at)}</TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs">{m.country}</span>
                    <VantageBadge vantage={m.vantage} />
                  </div>
                </TableCell>
                <TableCell>
                  <div className="flex flex-col gap-1">
                    <OutcomeBadge outcome={m.outcome} />
                    {m.failure_reason && <span className="text-[11px] text-muted-foreground">{t(`stage.${m.failure_stage}`)}: {t(`reason.${m.failure_reason}`)}</span>}
                  </div>
                </TableCell>
                {STAGES.map((s) => <TableCell key={s}><PhaseCell phase={m[s]} /></TableCell>)}
                <TableCell className="text-right font-mono text-xs">{formatMs(m.total_ms)}</TableCell>
              </TableRow>
              {open === m.id && (
                <TableRow className="bg-muted/30 hover:bg-muted/30">
                  <TableCell colSpan={9} className="p-0"><EvidenceDetails m={m} /></TableCell>
                </TableRow>
              )}
            </Fragment>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

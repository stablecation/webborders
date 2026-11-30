import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader, Panel, StatCard, Loading, ErrorState } from "@/components/common/Page";
import { VantageBadge } from "@/components/common/VantageBadge";
import { DeploymentCheck } from "@/components/admin/DeploymentCheck";
import { useApi } from "@/hooks/useApi";
import { api, formatApiError } from "@/lib/api";
import { formatNumber, timeAgo } from "@/lib/status";

const SuspendDialog = ({ agent, onClose, onDone }) => {
  const [reason, setReason] = useState("");
  const submit = async () => {
    try {
      const { data } = await api.post(`/v1/admin/agents/${agent.public_id}/suspend`, { reason });
      toast.success(`Suspended; ${data.excluded_measurements} measurements excluded`);
      onDone();
      onClose();
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  return (
    <Dialog open={Boolean(agent)} onOpenChange={(o) => !o && onClose()}>
      <DialogContent data-testid="suspend-dialog">
        <DialogHeader><DialogTitle>Suspend {agent?.public_id}</DialogTitle><DialogDescription>All of this agent's measurements are excluded from aggregates until it is reinstated. The owner sees the reason.</DialogDescription></DialogHeader>
        <Input placeholder="Reason (visible to the owner)" maxLength={200} value={reason} onChange={(e) => setReason(e.target.value)} data-testid="suspend-reason-input" />
        <DialogFooter><Button variant="destructive" onClick={submit} data-testid="suspend-confirm-button">Suspend agent</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const AgentsAdmin = () => {
  const qc = useQueryClient();
  const [target, setTarget] = useState(null);
  const { data, isLoading, error } = useApi("/v1/admin/agents");
  const refresh = () => { qc.invalidateQueries({ queryKey: ["/v1/admin/agents"] }); qc.invalidateQueries({ queryKey: ["/v1/admin/overview"] }); };
  const reinstate = async (id) => {
    try {
      await api.post(`/v1/admin/agents/${id}/reinstate`);
      toast.success("Agent reinstated");
      refresh();
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  if (isLoading) return <Loading />;
  if (error) return <ErrorState error={error} />;
  return (
    <div className="overflow-x-auto rounded-lg border">
      <SuspendDialog agent={target} onClose={() => setTarget(null)} onDone={refresh} />
      <Table data-testid="admin-agents-table">
        <TableHeader><TableRow><TableHead>Agent</TableHead><TableHead>Owner</TableHead><TableHead>Location</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Accepted / rejected</TableHead><TableHead>Last seen</TableHead><TableHead /></TableRow></TableHeader>
        <TableBody>
          {data.items.map((a) => (
            <TableRow key={a.public_id} data-testid={`admin-agent-${a.public_id}`}>
              <TableCell><p className="font-mono text-xs">{a.public_id}</p><p className="text-xs text-muted-foreground">{a.kind} · {a.trust}</p></TableCell>
              <TableCell className="text-xs">{a.owner_email || "instance operator"}</TableCell>
              <TableCell><span className="mr-2 text-xs">{a.country}</span><VantageBadge vantage={a.vantage} /></TableCell>
              <TableCell className="text-xs">{a.status}</TableCell>
              <TableCell className="text-right font-mono text-xs">{formatNumber(a.accepted_count)} / {formatNumber(a.rejected_count)}</TableCell>
              <TableCell className="text-xs text-muted-foreground">{a.last_seen_at ? timeAgo(a.last_seen_at) : "never"}</TableCell>
              <TableCell className="text-right">
                {a.status === "active" && <Button size="sm" variant="outline" onClick={() => setTarget(a)} data-testid={`admin-suspend-${a.public_id}`}>Suspend</Button>}
                {a.status === "suspended" && <Button size="sm" variant="outline" onClick={() => reinstate(a.public_id)} data-testid={`admin-reinstate-${a.public_id}`}>Reinstate</Button>}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

const ServicesAdmin = () => {
  const qc = useQueryClient();
  const { data, isLoading, error } = useApi("/v1/admin/services");
  const toggle = async (slug, active) => {
    try {
      await api.post(`/v1/admin/services/${slug}/active`, { active });
      toast.success(`${slug} ${active ? "enabled" : "paused"}`);
      qc.invalidateQueries({ queryKey: ["/v1/admin/services"] });
      qc.invalidateQueries({ queryKey: ["/v1/services"] });
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  if (isLoading) return <Loading />;
  if (error) return <ErrorState error={error} />;
  return (
    <ul className="divide-y rounded-lg border" data-testid="admin-services-list">
      {data.items.map((s) => (
        <li key={s.slug} className="flex items-center justify-between px-4 py-3">
          <div><p className="text-sm font-medium">{s.name}</p><p className="font-mono text-xs text-muted-foreground">{s.slug}{s.retired && " · retired (adapter removed)"}</p></div>
          <Switch checked={s.active} disabled={s.retired} onCheckedChange={(v) => toggle(s.slug, v)} data-testid={`admin-service-toggle-${s.slug}`} aria-label={`Toggle ${s.name}`} />
        </li>
      ))}
    </ul>
  );
};

export default function Admin() {
  const { data } = useApi("/v1/admin/overview");
  return (
    <div className="wb-container">
      <PageHeader eyebrow="Moderation" title="Instance moderation" description="Suspend misbehaving agents and pause services. Every action affects public aggregates immediately." />
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard testId="admin-users" label="Accounts" value={formatNumber(data?.users)} />
        <StatCard testId="admin-active-agents" label="Active agents" value={formatNumber(data?.agents?.active || 0)} />
        <StatCard testId="admin-suspended-agents" label="Suspended" value={formatNumber(data?.agents?.suspended || 0)} />
        <StatCard testId="admin-measurements" label="Measurements" value={formatNumber(data?.measurements)} />
        <StatCard testId="admin-events" label="Alert events" value={formatNumber(data?.alert_events)} />
      </div>
      <Tabs defaultValue="agents" className="mt-6">
        <TabsList>
          <TabsTrigger value="agents" data-testid="admin-tab-agents">Agents</TabsTrigger>
          <TabsTrigger value="services" data-testid="admin-tab-services">Services</TabsTrigger>
          <TabsTrigger value="deployment" data-testid="admin-tab-deployment">Deployment</TabsTrigger>
        </TabsList>
        <TabsContent value="agents" className="mt-4"><Panel title="All agents"><AgentsAdmin /></Panel></TabsContent>
        <TabsContent value="services" className="mt-4"><Panel title="Service adapters" description="Paused services are excluded from agent task lists and new submissions."><ServicesAdmin /></Panel></TabsContent>
        <TabsContent value="deployment" className="mt-4"><Panel title="Deployment security check" description="Verifies that visitor addresses are taken from your reverse proxy and cannot be forged. Nothing shown here is stored."><DeploymentCheck /></Panel></TabsContent>
      </Tabs>
    </div>
  );
}

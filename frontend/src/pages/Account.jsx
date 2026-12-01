import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { KeyRound, Plus, Send, Trash2, Webhook } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "@/components/ui/alert-dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader, Panel, Loading, ErrorState, EmptyState } from "@/components/common/Page";
import { CodeBlock } from "@/components/common/CodeBlock";
import { CountrySelect } from "@/components/common/Filters";
import { VantageBadge } from "@/components/common/VantageBadge";
import { useApi } from "@/hooks/useApi";
import { useAuth } from "@/context/AuthContext";
import { API_BASE } from "@/lib/config";
import { api, formatApiError } from "@/lib/api";
import { formatDateTime, timeAgo } from "@/lib/status";
import { agentCommands } from "@/pages/Contribute";

const NETWORK_TYPES = [["residential", "Home broadband"], ["mobile", "Mobile network"], ["education", "University / school"], ["business", "Office / business"], ["datacenter", "Cloud / datacenter / VPS"], ["other", "Other"]];

const SecretDialog = ({ secret, onClose }) => (
  <Dialog open={Boolean(secret)} onOpenChange={(open) => !open && onClose()}>
    <DialogContent className="max-w-2xl" data-testid="secret-dialog">
      <DialogHeader>
        <DialogTitle>{secret?.title}</DialogTitle>
        <DialogDescription>{secret?.notice}</DialogDescription>
      </DialogHeader>
      <CodeBlock code={secret?.value || ""} language="secret" testId="secret-value" copyTestId="secret-copy-button" />
      {secret?.commands && (
        <div className="space-y-2">
          <p className="text-sm text-muted-foreground">Start the agent (after downloading it as shown on the Contribute page):</p>
          <CodeBlock code={secret.commands.docker} copyTestId="secret-docker-copy" />
          <CodeBlock code={secret.commands.python} copyTestId="secret-python-copy" />
        </div>
      )}
      <DialogFooter><Button onClick={onClose} data-testid="secret-dialog-done">I have stored it safely</Button></DialogFooter>
    </DialogContent>
  </Dialog>
);

const CreateAgentDialog = ({ open, setOpen, onCreated }) => {
  const [form, setForm] = useState({ label: "", country: "", network_type: "residential", asn: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    if (!form.country) return setError("Choose the country this agent will run in.");
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/v1/me/agents", { label: form.label, country: form.country, network_type: form.network_type, asn: form.asn ? Number(form.asn) : null });
      setOpen(false);
      setForm({ label: "", country: "", network_type: "residential", asn: "" });
      onCreated(data);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent data-testid="create-agent-dialog">
        <DialogHeader>
          <DialogTitle>Create an agent key</DialogTitle>
          <DialogDescription>Declare where the agent will run. Measurements are attributed to this country and network type.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="space-y-2"><Label htmlFor="agent-label">Private label</Label><Input id="agent-label" required maxLength={60} placeholder="e.g. Raspberry Pi at home" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} data-testid="agent-label-input" /><p className="text-xs text-muted-foreground">Only you can see this label.</p></div>
          <div className="space-y-2"><Label>Country</Label><CountrySelect value={form.country} onChange={(v) => setForm({ ...form, country: v })} allowAll={false} placeholder="Choose a country" className="w-full" testId="agent-country-select" /></div>
          <div className="space-y-2"><Label>Network type</Label>
            <Select value={form.network_type} onValueChange={(v) => setForm({ ...form, network_type: v })}>
              <SelectTrigger data-testid="agent-network-select"><SelectValue /></SelectTrigger>
              <SelectContent>{NETWORK_TYPES.map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}</SelectContent>
            </Select>
            {form.network_type === "datacenter" && <p className="text-xs text-amber-600">Datacenter agents are reported in the separate datacenter layer.</p>}
          </div>
          <div className="space-y-2"><Label htmlFor="agent-asn">ASN (optional)</Label><Input id="agent-asn" inputMode="numeric" pattern="[0-9]*" placeholder="e.g. 3320" value={form.asn} onChange={(e) => setForm({ ...form, asn: e.target.value })} data-testid="agent-asn-input" /><p className="text-xs text-muted-foreground">Your provider's autonomous system number. It stays private: only you and this instance's administrators can see it. Leave empty if unsure.</p></div>
          {error && <p role="alert" className="text-sm text-rose-600 dark:text-rose-400" data-testid="create-agent-error">{error}</p>}
          <DialogFooter><Button type="submit" disabled={busy} data-testid="create-agent-submit">{busy ? "Creating…" : "Create key"}</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const AgentsTab = ({ onSecret }) => {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const { data, isLoading, error } = useApi("/v1/me/agents");
  const revoke = async (id) => {
    try {
      await api.post(`/v1/me/agents/${id}/revoke`);
      toast.success("Agent key revoked");
      qc.invalidateQueries({ queryKey: ["/v1/me/agents"] });
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  const active = (data?.items || []).filter((a) => a.status !== "revoked").length;
  return (
    <Panel title="My agents" description={data ? `${active} of ${data.max_active} active agents` : ""}
      actions={<Button size="sm" onClick={() => setOpen(true)} disabled={data && active >= data.max_active} data-testid="create-agent-key-button"><Plus /> New agent key</Button>}>
      <CreateAgentDialog open={open} setOpen={setOpen} onCreated={(res) => {
        qc.invalidateQueries({ queryKey: ["/v1/me/agents"] });
        onSecret({ title: `Agent key for ${res.agent.public_id}`, notice: res.notice, value: res.key, commands: agentCommands(res.key) });
      }} />
      {isLoading ? <Loading /> : error ? <ErrorState error={error} /> : !data.items.length ? (
        <EmptyState title="No agents yet" description="Create a key, then run the agent on a network you are allowed to use." />
      ) : (
        <div className="overflow-x-auto">
          <Table data-testid="my-agents-table">
            <TableHeader><TableRow><TableHead>Agent</TableHead><TableHead>Location</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Accepted / rejected</TableHead><TableHead>Last seen</TableHead><TableHead /></TableRow></TableHeader>
            <TableBody>
              {data.items.map((a) => (
                <TableRow key={a.public_id} data-testid={`my-agent-${a.public_id}`}>
                  <TableCell><p className="font-medium">{a.label}</p><p className="font-mono text-xs text-muted-foreground">{a.public_id} · {a.key_hint || "key removed"}</p></TableCell>
                  <TableCell><span className="mr-2 text-sm">{a.country}</span><VantageBadge vantage={a.vantage} /></TableCell>
                  <TableCell><span className={`text-xs font-medium ${a.status === "active" ? "text-emerald-600 dark:text-emerald-400" : a.status === "suspended" ? "text-amber-600" : "text-muted-foreground"}`}>{a.status}</span>{a.suspended_reason && <p className="text-xs text-muted-foreground">{a.suspended_reason}</p>}</TableCell>
                  <TableCell className="text-right font-mono text-xs">{a.accepted_count} / {a.rejected_count}</TableCell>
                  <TableCell className="text-xs text-muted-foreground">{a.last_seen_at ? timeAgo(a.last_seen_at) : "never"}</TableCell>
                  <TableCell className="text-right">
                    {a.status !== "revoked" && (
                      <AlertDialog>
                        <AlertDialogTrigger asChild><Button size="sm" variant="outline" data-testid="revoke-agent-key-button">Revoke</Button></AlertDialogTrigger>
                        <AlertDialogContent>
                          <AlertDialogHeader><AlertDialogTitle>Revoke {a.public_id}?</AlertDialogTitle><AlertDialogDescription>The key stops working immediately. Measurements already accepted remain in the dataset.</AlertDialogDescription></AlertDialogHeader>
                          <AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={() => revoke(a.public_id)} data-testid="revoke-agent-confirm">Revoke key</AlertDialogAction></AlertDialogFooter>
                        </AlertDialogContent>
                      </AlertDialog>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </Panel>
  );
};

const CreateWebhookDialog = ({ open, setOpen, onCreated }) => {
  const { data: services } = useApi("/v1/services");
  const [form, setForm] = useState({ url: "", description: "", service_slugs: [], countries: "", vantages: [] });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toggle = (key, value) => setForm((f) => ({ ...f, [key]: f[key].includes(value) ? f[key].filter((v) => v !== value) : [...f[key], value] }));
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const countries = form.countries.split(",").map((c) => c.trim().toUpperCase()).filter(Boolean);
      const { data } = await api.post("/v1/me/webhooks", { ...form, countries });
      setOpen(false);
      setForm({ url: "", description: "", service_slugs: [], countries: "", vantages: [] });
      onCreated(data);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="max-w-xl" data-testid="create-webhook-dialog">
        <DialogHeader><DialogTitle>New alert webhook</DialogTitle><DialogDescription>WebBorders sends a signed JSON POST when a matching service changes status. Leave filters empty to receive everything.</DialogDescription></DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="space-y-2"><Label htmlFor="wh-url">HTTPS endpoint</Label><Input id="wh-url" type="url" required placeholder="https://hooks.example.org/webborders" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} data-testid="webhook-url-input" /></div>
          <div className="space-y-2"><Label htmlFor="wh-desc">Description (optional)</Label><Input id="wh-desc" maxLength={80} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} data-testid="webhook-description-input" /></div>
          <div className="space-y-2"><Label>Services</Label>
            <div className="grid max-h-40 grid-cols-2 gap-2 overflow-y-auto rounded-md border p-3">
              {(services?.items || []).map((s) => (
                <label key={s.slug} className="flex items-center gap-2 text-sm"><Checkbox checked={form.service_slugs.includes(s.slug)} onCheckedChange={() => toggle("service_slugs", s.slug)} data-testid={`webhook-service-${s.slug}`} />{s.name}</label>
              ))}
            </div>
          </div>
          <div className="space-y-2"><Label htmlFor="wh-countries">Countries (ISO codes, comma separated)</Label><Input id="wh-countries" placeholder="DE, BR, IN" value={form.countries} onChange={(e) => setForm({ ...form, countries: e.target.value })} data-testid="webhook-countries-input" /></div>
          <div className="flex gap-4">
            {["community", "datacenter"].map((v) => <label key={v} className="flex items-center gap-2 text-sm"><Checkbox checked={form.vantages.includes(v)} onCheckedChange={() => toggle("vantages", v)} data-testid={`webhook-vantage-${v}`} />{v}</label>)}
          </div>
          {error && <p role="alert" className="text-sm text-rose-600 dark:text-rose-400" data-testid="create-webhook-error">{error}</p>}
          <DialogFooter><Button type="submit" disabled={busy} data-testid="create-webhook-submit">{busy ? "Validating URL…" : "Create webhook"}</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const DeliveriesDialog = ({ hook, onClose }) => {
  const { data, isLoading } = useApi(hook ? `/v1/me/webhooks/${hook.id}/deliveries` : null, null, { enabled: Boolean(hook) });
  return (
    <Dialog open={Boolean(hook)} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-xl" data-testid="deliveries-dialog">
        <DialogHeader><DialogTitle>Recent deliveries</DialogTitle><DialogDescription className="break-all">{hook?.url}</DialogDescription></DialogHeader>
        {isLoading ? <Loading /> : !data?.items.length ? <p className="text-sm text-muted-foreground">No deliveries yet.</p> : (
          <ul className="divide-y text-sm">{data.items.map((d) => (
            <li key={d.id} className="flex flex-wrap justify-between gap-2 py-2"><span className="min-w-0 break-all">{d.event_type} · <span className={d.ok ? "text-emerald-600" : "text-rose-600"}>{d.ok ? `HTTP ${d.status_code}` : d.error || `HTTP ${d.status_code}`}</span></span><span className="text-xs text-muted-foreground">{formatDateTime(d.attempted_at)}</span></li>
          ))}</ul>
        )}
      </DialogContent>
    </Dialog>
  );
};

const WebhooksTab = ({ onSecret }) => {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [deliveries, setDeliveries] = useState(null);
  const { data, isLoading, error } = useApi("/v1/me/webhooks");
  const refresh = () => qc.invalidateQueries({ queryKey: ["/v1/me/webhooks"] });
  const test = async (id) => {
    try {
      const { data: r } = await api.post(`/v1/me/webhooks/${id}/test`);
      r.ok ? toast.success(`Test delivered (HTTP ${r.status_code})`) : toast.error(`Test failed: ${r.error || `HTTP ${r.status_code}`}`);
      refresh();
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  const remove = async (id) => {
    try {
      await api.delete(`/v1/me/webhooks/${id}`);
      toast.success("Webhook deleted");
      refresh();
    } catch (e) {
      toast.error(formatApiError(e));
    }
  };
  return (
    <Panel title="Alert webhooks" description="Signed with HMAC-SHA256. Private and internal addresses are refused."
      actions={<Button size="sm" onClick={() => setOpen(true)} disabled={data && data.items.length >= data.max} data-testid="webhook-create-button"><Webhook /> New webhook</Button>}>
      <CreateWebhookDialog open={open} setOpen={setOpen} onCreated={(res) => { refresh(); onSecret({ title: "Webhook signing secret", notice: res.notice, value: res.secret }); }} />
      <DeliveriesDialog hook={deliveries} onClose={() => setDeliveries(null)} />
      {isLoading ? <Loading /> : error ? <ErrorState error={error} /> : !data.items.length ? <EmptyState title="No webhooks" description="Receive a POST request whenever a service you care about changes status." /> : (
        <ul className="divide-y" data-testid="my-webhooks-list">
          {data.items.map((h) => (
            <li key={h.id} className="flex flex-wrap items-center justify-between gap-3 py-3" data-testid={`webhook-${h.id}`}>
              <div className="min-w-0 max-w-full flex-1 basis-64">
                <p className="break-all font-mono text-sm">{h.url}</p>
                <p className="text-xs text-muted-foreground">
                  {h.active ? "active" : "disabled after repeated failures"} · services: {h.service_slugs.join(", ") || "all"} · countries: {h.countries.join(", ") || "all"} · vantage: {h.vantages.join(", ") || "all"}
                  {h.last_status && ` · last delivery: ${h.last_status}`}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => test(h.id)} data-testid={`webhook-test-${h.id}`}><Send /> Test</Button>
                <Button size="sm" variant="outline" onClick={() => setDeliveries(h)} data-testid={`webhook-deliveries-${h.id}`}>Deliveries</Button>
                <AlertDialog>
                  <AlertDialogTrigger asChild><Button size="sm" variant="ghost" aria-label="Delete webhook" data-testid={`webhook-delete-${h.id}`}><Trash2 /></Button></AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader><AlertDialogTitle>Delete this webhook?</AlertDialogTitle><AlertDialogDescription><span className="break-all font-mono text-xs">{h.url}</span> will stop receiving alerts. This cannot be undone.</AlertDialogDescription></AlertDialogHeader>
                    <AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={() => remove(h.id)} data-testid={`webhook-delete-confirm-${h.id}`}>Delete webhook</AlertDialogAction></AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
};

export default function Account() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const [secret, setSecret] = useState(null);
  const tab = ["webhooks", "settings"].includes(params.get("tab")) ? params.get("tab") : "agents";
  return (
    <div className="wb-container">
      <PageHeader eyebrow="Contributor account" title="My agents and alerts" description={`Signed in as ${user.email}. Your email is private and never shown publicly.`} />
      <SecretDialog secret={secret} onClose={() => setSecret(null)} />
      <Tabs value={tab} onValueChange={(v) => setParams({ tab: v })} className="mt-6">
        <TabsList>
          <TabsTrigger value="agents" data-testid="account-tab-agents"><KeyRound className="mr-1.5 h-4 w-4" /> Agents</TabsTrigger>
          <TabsTrigger value="webhooks" data-testid="account-tab-webhooks"><Webhook className="mr-1.5 h-4 w-4" /> Webhooks</TabsTrigger>
          <TabsTrigger value="settings">Settings</TabsTrigger>
        </TabsList>
        <TabsContent value="settings" className="mt-6"><Panel title="Sign-in settings"><p>{user.email}</p>{user.github_login ? <p>Connected to GitHub as @{user.github_login}</p> : <Button asChild><a href={API_BASE + "/auth/github"}>Connect GitHub</a></Button>}</Panel></TabsContent>
        <TabsContent value="agents" className="mt-6"><AgentsTab onSecret={setSecret} /></TabsContent>
        <TabsContent value="webhooks" className="mt-6"><WebhooksTab onSecret={setSecret} /></TabsContent>
      </Tabs>
    </div>
  );
}

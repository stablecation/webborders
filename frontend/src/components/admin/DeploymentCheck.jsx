import { useCallback, useEffect, useState } from "react";
import { RefreshCw, ShieldAlert, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Loading, ErrorState } from "@/components/common/Page";
import { Notice } from "@/components/common/Notice";
import { api } from "@/lib/api";

const ENDPOINT = "/v1/admin/deployment-check";

const Fact = ({ label, value, testId }) => (
  <div className="min-w-0">
    <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">{label}</dt>
    <dd className="break-all font-mono text-xs" data-testid={testId}>{value || "—"}</dd>
  </div>
);

const Verdict = ({ ok, testId, children }) => {
  const Icon = ok ? ShieldCheck : ShieldAlert;
  return (
    <p data-testid={testId} data-ok={ok} className={`flex items-start gap-2 text-sm ${ok ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"}`}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" /><span>{children}</span>
    </p>
  );
};

export const DeploymentCheck = () => {
  const [state, setState] = useState({ loading: true });
  const run = useCallback(async () => {
    setState({ loading: true });
    try {
      const { data } = await api.get(ENDPOINT);
      const forged = { headers: { "X-Forwarded-For": data.client.probe_address } };
      const probe = await api.get(ENDPOINT, forged).then((r) => r.data.client, () => null);
      setState({ data, probe });
    } catch (error) {
      setState({ error });
    }
  }, []);
  useEffect(() => { run(); }, [run]);

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} />;
  const { client, config, notes } = state.data;
  const attributed = !client.server_rewrote_peer && (client.source === "forwarded" || config.trusted_proxies.length === 0);
  return (
    <div className="space-y-6" data-testid="deployment-check">
      <div className="space-y-2">
        <Verdict ok={attributed} testId="deployment-client-verdict">
          This request was attributed to <span className="font-mono" data-testid="deployment-resolved-address">{client.resolved}</span>: {client.reason}. It should be your own public IP address, not the address of a proxy.
        </Verdict>
        {state.probe ? (
          <Verdict ok={!state.probe.spoofable && !state.probe.server_rewrote_peer} testId="deployment-spoof-verdict">
            {state.probe.spoofable && "A forged X-Forwarded-For header was believed. Lower TRUSTED_PROXY_HOPS or tighten TRUSTED_PROXIES."}
            {!state.probe.spoofable && state.probe.server_rewrote_peer && "A forged X-Forwarded-For header was not believed, but the ASGI server replaced the connecting address before WebBorders could check it, so such requests share one rate-limit identity. Start uvicorn with --no-proxy-headers."}
            {!state.probe.spoofable && !state.probe.server_rewrote_peer && "A forged X-Forwarded-For header sent by this browser was ignored."}
          </Verdict>
        ) : <p className="text-sm text-muted-foreground" data-testid="deployment-spoof-verdict">The forged-header test could not run from this browser.</p>}
      </div>
      <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Fact label="Connecting address" value={client.peer} testId="deployment-peer" />
        <Fact label="X-Forwarded-For received" value={client.forwarded_for.join(", ")} testId="deployment-forwarded-for" />
        <Fact label="Trusted proxies" value={config.trusted_proxies.join(", ") || "none"} testId="deployment-trusted-proxies" />
        <Fact label="Trusted proxy hops" value={String(config.trusted_proxy_hops)} testId="deployment-hops" />
        <Fact label="Public base URL" value={config.public_base_url || "not set"} testId="deployment-public-url" />
        <Fact label="Secure cookies / HSTS" value={`${config.cookie_secure ? "on" : "off"} / ${config.hsts_max_age > 0 ? `${config.hsts_max_age}s` : "off"}`} testId="deployment-transport" />
      </dl>
      {notes.length > 0 && (
        <Notice title="Configuration notes">
          <ul className="list-disc space-y-1 pl-4" data-testid="deployment-notes">{notes.map((note) => <li key={note}>{note}</li>)}</ul>
        </Notice>
      )}
      <Button variant="outline" size="sm" onClick={run} data-testid="deployment-check-rerun"><RefreshCw /> Run again</Button>
    </div>
  );
};

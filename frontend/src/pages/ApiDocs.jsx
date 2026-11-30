import { useState } from "react";
import { ExternalLink, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader, Panel } from "@/components/common/Page";
import { CodeBlock } from "@/components/common/CodeBlock";
import { api, formatApiError } from "@/lib/api";
import { API_BASE, SERVER_URL } from "@/lib/config";

const GROUPS = [
  ["Services", [
    ["GET", "/v1/services", "List services with current community and datacenter summaries. Query: q, category, kind.", "/v1/services"],
    ["GET", "/v1/services/{slug}", "Adapter definition, per-country status for each vantage type, observed failures and recent events.", "/v1/services/wikipedia"],
    ["GET", "/v1/services/{slug}/history", "Time series of outcomes and median phase latency. Query: country, vantage, days (1-90).", "/v1/services/wikipedia/history?vantage=datacenter&days=1"],
    ["GET", "/v1/services/{slug}/measurements", "Raw measurement evidence, newest first. Query: country, vantage, outcome, limit, before (cursor).", "/v1/services/wikipedia/measurements?limit=2"],
    ["GET", "/v1/targets", "Every approved public endpoint agents may measure.", "/v1/targets"],
  ]],
  ["Geography & comparison", [
    ["GET", "/v1/map", "Per-country status for the map. Query: service, vantage.", "/v1/map?vantage=datacenter"],
    ["GET", "/v1/countries", "All countries with coverage summaries.", null],
    ["GET", "/v1/countries/{code}", "Every service's status in one country, agents online and events.", "/v1/countries/US"],
    ["GET", "/v1/compare", "Matrix of services × countries with series. Query: services, countries, vantage, days.", "/v1/compare?services=wikipedia,github&countries=US&vantage=datacenter&days=1"],
    ["GET", "/v1/history", "Global or filtered history with status-change timeline.", "/v1/history?vantage=datacenter&days=1"],
  ]],
  ["Open data, alerts & transparency", [
    ["GET", "/v1/stats", "Headline counts computed from the database.", "/v1/stats"],
    ["GET", "/v1/export", "Aggregated export. Query: format (json|csv), service, country, vantage, days, granularity (hour|day).", null],
    ["GET", "/v1/alerts", "Significant status changes. Query: service, country, vantage, limit.", "/v1/alerts?limit=3"],
    ["GET", "/v1/alerts/rss", "RSS 2.0 feed of status changes.", null],
    ["GET", "/v1/coverage", "Pseudonymous agent coverage.", "/v1/coverage"],
    ["GET", "/v1/methodology", "Live thresholds and validator list.", "/v1/methodology"],
    ["GET", "/v1/data-quality", "Accepted and rejected submissions by reason.", "/v1/data-quality?days=7"],
    ["GET", "/v1/health", "Liveness, version and reference agent state.", "/v1/health"],
  ]],
  ["Agent API (Bearer agent key)", [
    ["GET", "/v1/agent/tasks", "Approved targets and schedule for the authenticated agent.", null],
    ["POST", "/v1/agent/measurements", "Submit up to 50 measurements. Each is validated independently.", null],
  ]],
];

const Endpoint = ({ method, path, text, example }) => {
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const slug = path.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "");
  const run = async () => {
    setBusy(true);
    try {
      const { data } = await api.get(example);
      setResult(JSON.stringify(data, null, 2).slice(0, 5000));
    } catch (e) {
      setResult(`Error: ${formatApiError(e)}`);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="border-b py-4 last:border-0" data-testid={`endpoint-${slug}`}>
      <div className="flex flex-wrap items-center gap-3">
        <span className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold ${method === "GET" ? "bg-sky-500/15 text-sky-600 dark:text-sky-300" : "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300"}`}>{method}</span>
        <code className="font-mono text-sm">/api{path}</code>
        {example && <Button size="sm" variant="ghost" onClick={run} disabled={busy} data-testid={`endpoint-try-${slug}`}><Play /> Try it</Button>}
      </div>
      <p className="mt-1.5 text-sm text-muted-foreground">{text}</p>
      {result && <pre data-testid={`endpoint-result-${slug}`} className="mt-3 max-h-72 overflow-auto rounded-lg border bg-muted/50 p-3 font-mono text-[11px] leading-5">{result}</pre>}
    </div>
  );
};

const SUBMIT_EXAMPLE = `curl -X POST ${SERVER_URL}/api/v1/agent/measurements \\
  -H "Authorization: Bearer $WEBBORDERS_AGENT_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"agent_version": "0.1.0", "measurements": [{
        "client_measurement_id": "<uuid4>", "service_slug": "wikipedia", "target_id": "portal",
        "started_at": "<ISO-8601 with offset>",
        "dns":  {"ok": true, "duration_ms": 12.1, "addresses": ["<ip>"]},
        "tcp":  {"ok": true, "duration_ms": 20.4, "address": "<ip>", "port": 443},
        "tls":  {"ok": true, "duration_ms": 31.0, "version": "TLSv1.3"},
        "http": {"ok": true, "duration_ms": 45.2, "status_code": 200, "marker_found": true},
        "total_ms": 110.2 }]}'`;

export default function ApiDocs() {
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Public REST API"
        title="API documentation"
        description="All read endpoints are public, unauthenticated and rate limited per network. Responses are JSON. Base URL shown below."
        actions={<>
          <Button asChild variant="outline" size="sm" data-testid="api-openapi-link"><a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">Interactive OpenAPI <ExternalLink /></a></Button>
          <Button asChild variant="outline" size="sm" data-testid="api-openapi-json"><a href={`${API_BASE}/openapi.json`} target="_blank" rel="noreferrer">openapi.json</a></Button>
        </>}
      />
      <div className="mt-6 space-y-6">
        <CodeBlock code={`curl ${API_BASE}/v1/services\ncurl "${API_BASE}/v1/export?format=csv&days=30&vantage=community" -o webborders.csv`} copyTestId="api-quickstart-copy" />
        {GROUPS.map(([title, endpoints]) => (
          <Panel key={title} title={title}>
            {endpoints.map(([method, path, text, example]) => <Endpoint key={path} method={method} path={path} text={text} example={example} />)}
          </Panel>
        ))}
        <Panel title="Submitting measurements" description="What the agent sends. Unknown fields, naive timestamps and inconsistent phases are rejected.">
          <CodeBlock code={SUBMIT_EXAMPLE} copyTestId="api-submit-copy" />
          <p className="mt-3 text-sm text-muted-foreground">The response lists accepted and rejected measurements with reasons such as <code className="font-mono">duplicate</code>, <code className="font-mono">too_frequent</code>, <code className="font-mono">unknown_target</code> or <code className="font-mono">implausible_duration</code>.</p>
        </Panel>
        <Panel title="Webhook signatures">
          <p className="text-sm text-muted-foreground">Each delivery carries <code className="font-mono">X-WebBorders-Timestamp</code> and <code className="font-mono">X-WebBorders-Signature: sha256=HMAC_SHA256(secret, timestamp + "." + raw_body)</code>. Reject deliveries older than five minutes.</p>
        </Panel>
      </div>
    </div>
  );
}

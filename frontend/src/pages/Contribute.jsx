import { useAuth } from "@/context/AuthContext";
import { useState } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Code2, GitPullRequest, Github, Languages, MessageSquare, Radio } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PageHeader, Panel, Loading, ErrorState } from "@/components/common/Page";
import { Notice } from "@/components/common/Notice";
import { CodeBlock } from "@/components/common/CodeBlock";
import { useApi } from "@/hooks/useApi";
import { REPOSITORY_PUBLISHED, REPOSITORY_URL, SERVER_URL, repoLink } from "@/lib/config";

const ALL = "__all__";

export const agentCommands = (key = "<your-agent-key>") => ({
  download: `curl -fsSL -o webborders-agent.zip ${SERVER_URL}/api/v1/downloads/agent.zip\nunzip webborders-agent.zip -d webborders-agent && cd webborders-agent`,
  docker: `docker build -t webborders-agent .\ndocker run -d --name webborders-agent --restart unless-stopped \\\n  -e WEBBORDERS_SERVER=${SERVER_URL} \\\n  -e WEBBORDERS_AGENT_KEY=${key} \\\n  webborders-agent`,
  python: `python3 -m pip install .\nwebborders-agent check --server ${SERVER_URL}   # dry run, submits nothing\nWEBBORDERS_AGENT_KEY=${key} webborders-agent run --server ${SERVER_URL}`,
  windows: `py -m pip install .\n$env:WEBBORDERS_AGENT_KEY="${key}"\nwebborders-agent run --server ${SERVER_URL}`,
});

const ADAPTER_SNIPPET = `# backend/webborders/adapters/services/example_service.py
from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="example-service",
    name="Example Service",
    category="reference",
    kind="website",
    description="One sentence describing the service.",
    homepage="https://www.example-service.org",
    targets=(
        Target(
            id="homepage",
            url="https://www.example-service.org/",
            expected_status=(200,),
            body_marker="Example Service",
        ),
    ),
)`;

const GUIDES = [
  ["contributing", "Contributing guide", "Workflow, coding standards, how reviews work"],
  ["adapters", "Write a service adapter", "Add a new website or API in one file"],
  ["agent", "Monitoring agent", "Install, configure and operate an agent"],
  ["extending", "Extension points", "Checks, validators, exports, widgets, locales"],
  ["architecture", "Architecture", "Components, data model, security model"],
  ["self-hosting", "Self-hosting", "Docker Compose and environment variables"],
  ["methodology", "Methodology", "How measurements become statuses"],
  ["code-of-conduct", "Code of conduct", "How we work together"],
];

const AgentInstall = () => (
  <Tabs defaultValue="docker">
    <TabsList>
      <TabsTrigger value="docker" data-testid="install-tab-docker">Docker</TabsTrigger>
      <TabsTrigger value="python" data-testid="install-tab-python">Python (macOS / Linux)</TabsTrigger>
      <TabsTrigger value="windows" data-testid="install-tab-windows">Windows</TabsTrigger>
    </TabsList>
    {["docker", "python", "windows"].map((k) => (
      <TabsContent key={k} value={k} className="mt-4 space-y-3">
        <CodeBlock code={agentCommands().download} copyTestId={`agent-download-copy-${k}`} />
        <CodeBlock code={agentCommands()[k]} language={k === "windows" ? "powershell" : "bash"} copyTestId={k === "docker" ? "agent-install-command-copy" : `agent-install-copy-${k}`} />
      </TabsContent>
    ))}
  </Tabs>
);

const TaskList = () => {
  const { data, isLoading, error } = useApi("/v1/contributor-tasks");
  const [area, setArea] = useState("");
  const [level, setLevel] = useState("");
  if (isLoading) return <Loading />;
  if (error) return <ErrorState error={error} />;
  const areas = [...new Set(data.tasks.map((t) => t.area))].sort();
  const tasks = data.tasks.filter((t) => (!area || t.area === area) && (!level || t.difficulty === level));
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <Select value={area || ALL} onValueChange={(v) => setArea(v === ALL ? "" : v)}>
          <SelectTrigger className="w-48" data-testid="tasks-area-filter" aria-label="Area"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value={ALL}>All areas</SelectItem>{areas.map((a) => <SelectItem key={a} value={a}>{a}</SelectItem>)}</SelectContent>
        </Select>
        <Select value={level || ALL} onValueChange={(v) => setLevel(v === ALL ? "" : v)}>
          <SelectTrigger className="w-44" data-testid="tasks-difficulty-filter" aria-label="Difficulty"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value={ALL}>All levels</SelectItem>{["beginner", "intermediate", "advanced"].map((l) => <SelectItem key={l} value={l}>{l}</SelectItem>)}</SelectContent>
        </Select>
        <span className="self-center text-xs text-muted-foreground" data-testid="tasks-count">{tasks.length} of {data.tasks.length} proposed tasks</span>
      </div>
      <ul className="grid gap-3 md:grid-cols-2">
        {tasks.map((t) => (
          <li key={t.id} data-testid={`task-${t.id}`} className="wb-panel p-5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs text-muted-foreground">{t.id}</span>
              <Badge variant="outline">{t.area}</Badge>
              <Badge variant="secondary">{t.difficulty}</Badge>
            </div>
            <h3 className="mt-2 text-sm font-semibold">{t.title}</h3>
            <p className="mt-1 text-sm text-muted-foreground">{t.summary}</p>
            <details className="mt-3 text-sm">
              <summary className="cursor-pointer text-primary" data-testid={`task-${t.id}-criteria`}>Acceptance criteria</summary>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-muted-foreground">{t.acceptance_criteria.map((c) => <li key={c}>{c}</li>)}</ul>
              {t.files?.length > 0 && <p className="mt-2 font-mono text-[11px] text-muted-foreground">Start in: {t.files.join(", ")}</p>}
            </details>
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">These are proposals, not assigned work. Open an issue to claim one before starting so effort is not duplicated.</p>
    </div>
  );
};

const RepoLinks = () => REPOSITORY_PUBLISHED ? (
  <div className="flex flex-wrap gap-2">
    <Button asChild variant="outline" data-testid="contribute-github-repo"><a href={repoLink()} target="_blank" rel="noreferrer"><Github /> Repository</a></Button>
    <Button asChild variant="outline" data-testid="contribute-github-issues"><a href={repoLink("/issues")} target="_blank" rel="noreferrer"><GitPullRequest /> Issues</a></Button>
    <Button asChild variant="outline" data-testid="contribute-github-discussions"><a href={repoLink("/discussions")} target="_blank" rel="noreferrer"><MessageSquare /> Discussions</a></Button>
    <Button asChild variant="outline" data-testid="contribute-good-first-issues"><a href={repoLink("/issues?q=is%3Aopen+label%3A%22good+first+issue%22")} target="_blank" rel="noreferrer">Good first issues</a></Button>
  </div>
) : (
  <Notice tone="warn" title="The public repository is not published yet" testId="contribute-repo-pending">
    This deployment has not been linked to a public Git repository{REPOSITORY_URL ? ` (configured placeholder: ${REPOSITORY_URL})` : ""}. Set
    <code className="mx-1 rounded bg-muted px-1 font-mono text-xs">REACT_APP_REPOSITORY_URL</code> once it is published. All guides below are served directly by this instance.
  </Notice>
);

export default function Contribute() {
  const { user } = useAuth();
  return (
    <div className="wb-container">
      <PageHeader
        eyebrow="Contribute"
        title="Help map how the internet really behaves"
        description="WebBorders is built so that small contributions matter: one agent adds a vantage point, one file adds a service, one pull request improves the methodology."
        actions={user !== null && <Button asChild data-testid={user ? "contribute-my-agents" : "contribute-create-account"}><Link to={user ? "/account" : "/register"}>{user ? "Open My agents" : "Create a contributor account"}</Link></Button>}
      />
      <section aria-labelledby="github-contributions" className="mt-6">
        <h2 id="github-contributions" className="mb-2 text-xl font-semibold">Contribute on GitHub</h2>
        <p className="mb-4 max-w-3xl text-sm text-muted-foreground">Choose a good first issue and comment to claim it. Follow the contribution guide, then open a pull request linking the issue and explain how you checked your change.</p>
        <RepoLinks />
        {REPOSITORY_PUBLISHED && <a className="wb-link mt-3 inline-block text-sm" href={repoLink("/blob/main/CONTRIBUTING.md")}>Read the contribution guide</a>}
      </section>
      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        {[[Radio, "Run an agent", "Add real coverage from your network in about five minutes.", "#agent"],
          [Code2, "Add a service", "Write a short adapter file describing a public endpoint.", "#adapter"],
          [Languages, "Improve the project", "Translations, docs, tests, visualisations and methodology.", "#tasks"]].map(([Icon, title, text, href]) => (
          <a key={title} href={href} className="wb-panel p-6 transition-colors hover:border-primary/50" data-testid={`contribute-track-${href.slice(1)}`}>
            <Icon className="h-5 w-5 text-primary" aria-hidden="true" />
            <h2 className="mt-3 text-base font-semibold">{title}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{text}</p>
          </a>
        ))}
      </div>

      <section id="agent" className="mt-14 scroll-mt-24">
        <Panel title="Run a monitoring agent" description="Requires Python 3.9+ or Docker. No other dependencies.">
          <ol className="mb-6 grid gap-4 text-sm md:grid-cols-3">
            <li><span className="font-mono text-primary">1.</span> {user === false ? <><Link to="/register" className="wb-link">Create an account</Link> and open</> : "Open"} <Link to="/account" className="wb-link">My agents</Link>.</li>
            <li><span className="font-mono text-primary">2.</span> Create an agent key. Declare your country and network type honestly; the key is shown once.</li>
            <li><span className="font-mono text-primary">3.</span> Download the agent and start it with your key using one of the options below.</li>
          </ol>
          <AgentInstall />
          <ul className="mt-6 grid gap-2 text-sm text-muted-foreground md:grid-cols-2">
            <li>• Measures only approved public HTTPS endpoints, every 15 minutes, a few KB each.</li>
            <li>• Refuses private, loopback and link-local addresses and never follows unsafe redirects.</li>
            <li>• Your IP address is never stored; agents are shown only as pseudonymous ids.</li>
            <li>• Revoke the key at any time from your account; the agent stops immediately.</li>
          </ul>
        </Panel>
      </section>

      <section id="adapter" className="mt-10 scroll-mt-24">
        <Panel title="Add a service adapter" description="One Python file, validated automatically by the test suite">
          <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
            <CodeBlock code={ADAPTER_SNIPPET} language="python" copyTestId="adapter-snippet-copy" />
            <div className="space-y-3 text-sm text-muted-foreground">
              <p>Copy an existing adapter, change the fields, then run <code className="rounded bg-muted px-1 font-mono text-xs">pytest backend/tests/test_adapters.py</code>.</p>
              <p>Targets must be public HTTPS endpoints that are cheap to fetch (robots.txt, status or health endpoints, small pages). The operator of the service should not notice WebBorders traffic.</p>
              <p>Pick a <em>body marker</em>: a short string the genuine response always contains, so block pages and captive portals are recognised as unexpected content.</p>
              <Link to="/docs/adapters" className="wb-link inline-flex items-center gap-1" data-testid="contribute-adapter-guide"><BookOpen className="h-4 w-4" /> Full adapter guide</Link>
            </div>
          </div>
        </Panel>
      </section>

      <section id="tasks" className="mt-10 scroll-mt-24">
        <Panel title="Proposed contributor tasks" description="Scoped tasks with acceptance criteria, ready to pick up"><TaskList /></Panel>
      </section>

      <section className="mt-10">
        <Panel title="Guides">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {GUIDES.map(([name, title, text]) => (
              <Link key={name} to={`/docs/${name}`} data-testid={`guide-${name}`} className="rounded-lg border p-4 transition-colors hover:border-primary/50 hover:bg-accent/40">
                <p className="text-sm font-semibold">{title}</p>
                <p className="mt-1 text-xs text-muted-foreground">{text}</p>
              </Link>
            ))}
          </div>
        </Panel>
      </section>
    </div>
  );
}

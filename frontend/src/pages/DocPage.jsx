import { Link, NavLink, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Loading, ErrorState } from "@/components/common/Page";
import { useApi } from "@/hooks/useApi";
import { cn } from "@/lib/utils";

const DOC_PATHS = {
  "README.md": "readme", "CONTRIBUTING.md": "contributing", "ARCHITECTURE.md": "architecture", "SECURITY.md": "security",
  "ROADMAP.md": "roadmap", "CODE_OF_CONDUCT.md": "code-of-conduct", "LICENSE": "license",
  "ADAPTERS.md": "adapters", "AGENT.md": "agent", "API.md": "api", "METHODOLOGY.md": "methodology",
  "SELF_HOSTING.md": "self-hosting", "EXTENDING.md": "extending", "CONTRIBUTOR_TASKS.md": "contributor-tasks",
};

const MarkdownLink = ({ href = "", children }) => {
  const file = href.split("/").pop().split("#")[0];
  if (DOC_PATHS[file]) return <Link to={`/docs/${DOC_PATHS[file]}`}>{children}</Link>;
  if (href.startsWith("http")) return <a href={href} target="_blank" rel="noreferrer">{children}</a>;
  return <a href={href}>{children}</a>;
};

export default function DocPage() {
  const { name } = useParams();
  const { data: list } = useApi("/v1/docs");
  const { data, isLoading, error } = useApi(`/v1/docs/${name}`);
  return (
    <div className="wb-container grid gap-10 py-10 lg:grid-cols-[220px_1fr]">
      <nav aria-label="Documentation" className="lg:sticky lg:top-24 lg:self-start">
        <p className="wb-eyebrow mb-3">Documentation</p>
        <ul className="flex flex-wrap gap-1 lg:flex-col">
          {(list?.items || []).map((d) => (
            <li key={d.name}>
              <NavLink to={`/docs/${d.name}`} data-testid={`doc-nav-${d.name}`} className={({ isActive }) => cn("block rounded-md px-2.5 py-1.5 text-sm", isActive ? "bg-accent text-foreground" : "text-muted-foreground hover:text-foreground")}>{d.title}</NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <article data-testid="doc-content" className="prose-wb min-w-0 max-w-3xl">
        {isLoading ? <Loading /> : error ? <ErrorState error={error} /> : name === "license" ? (
          <pre className="whitespace-pre-wrap font-mono text-xs">{data.content}</pre>
        ) : (
          <>
            <p className="wb-eyebrow">{data.path}</p>
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: MarkdownLink }}>{data.content}</ReactMarkdown>
          </>
        )}
      </article>
    </div>
  );
}

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

export const CopyButton = ({ value, testId, label = "Copy", className }) => {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      toast.success("Copied to clipboard");
      setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error("Copy failed. Select the text and copy it manually.");
    }
  };
  return (
    <button
      type="button"
      data-testid={testId}
      onClick={copy}
      aria-label={label}
      className={cn("inline-flex h-7 items-center gap-1 rounded-md border bg-background/70 px-2 text-[11px] font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground", className)}
    >
      {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? "Copied" : label}
    </button>
  );
};

export const CodeBlock = ({ code, language = "bash", testId, copyTestId, className }) => (
  <div data-testid={testId} className={cn("group relative w-full min-w-0 max-w-full overflow-hidden rounded-lg border bg-muted/50", className)}>
    <div className="flex min-w-0 flex-wrap items-center justify-between gap-2 border-b px-3 py-1.5">
      <span className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">{language}</span>
      <CopyButton value={code} testId={copyTestId} />
    </div>
    <pre tabIndex={0} className={cn("w-full min-w-0 max-w-full overflow-x-auto p-4 font-mono text-xs leading-6 text-foreground", language === "secret" ? "whitespace-pre-wrap break-all" : "whitespace-pre")}><code>{code}</code></pre>
  </div>
);

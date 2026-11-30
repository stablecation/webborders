import { AlertTriangle, Inbox, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatApiError } from "@/lib/api";

export const PageHeader = ({ eyebrow, title, description, actions, testId = "page-header" }) => (
  <header data-testid={testId} className="flex flex-col gap-6 border-b pb-8 pt-10 md:flex-row md:items-end md:justify-between">
    <div className="max-w-3xl animate-fade-up">
      {eyebrow && <p className="wb-eyebrow mb-3">{eyebrow}</p>}
      <h1 className="text-3xl font-bold sm:text-4xl lg:text-[2.75rem] lg:leading-[1.1]">{title}</h1>
      {description && <p className="mt-4 text-sm leading-relaxed text-muted-foreground sm:text-base">{description}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </header>
);

export const Panel = ({ title, description, actions, children, className, testId }) => (
  <section data-testid={testId} className={cn("wb-panel", className)}>
    {(title || actions) && (
      <div className="flex flex-wrap items-start justify-between gap-3 border-b px-5 py-4">
        <div>
          {title && <h2 className="text-base font-semibold">{title}</h2>}
          {description && <p className="mt-1 text-xs text-muted-foreground">{description}</p>}
        </div>
        {actions}
      </div>
    )}
    <div className="p-5">{children}</div>
  </section>
);

export const StatCard = ({ label, value, hint, icon: Icon, testId }) => (
  <div data-testid={testId} className="wb-panel flex flex-col gap-3 p-5">
    <div className="flex items-center justify-between">
      <span className="wb-eyebrow">{label}</span>
      {Icon && <Icon className="h-4 w-4 text-muted-foreground" aria-hidden="true" />}
    </div>
    <span className="wb-metric text-foreground">{value}</span>
    {hint && <span className="text-xs text-muted-foreground">{hint}</span>}
  </div>
);

export const Loading = ({ label = "Loading live data…", className }) => (
  <div data-testid="loading-state" className={cn("flex items-center gap-2 py-10 text-sm text-muted-foreground", className)}>
    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {label}
  </div>
);

export const ErrorState = ({ error, className }) => (
  <div data-testid="error-state" role="alert" className={cn("flex items-start gap-2 rounded-lg border border-rose-500/30 bg-rose-500/5 p-4 text-sm text-rose-700 dark:text-rose-300", className)}>
    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
    <span>{formatApiError(error)}</span>
  </div>
);

export const EmptyState = ({ title, description, action, className, testId = "empty-state" }) => (
  <div data-testid={testId} className={cn("flex flex-col items-start gap-3 rounded-lg border border-dashed p-6", className)}>
    <Inbox className="h-5 w-5 text-muted-foreground" aria-hidden="true" />
    <div>
      <p className="text-sm font-medium">{title}</p>
      {description && <p className="mt-1 max-w-xl text-sm text-muted-foreground">{description}</p>}
    </div>
    {action}
  </div>
);

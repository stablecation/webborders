import { Info, Server } from "lucide-react";
import { cn } from "@/lib/utils";

export const Notice = ({ icon: Icon = Info, title, children, tone = "info", className, testId }) => (
  <div
    data-testid={testId}
    role="note"
    className={cn(
      "flex items-start gap-3 rounded-lg border p-4 text-sm",
      tone === "info" && "border-sky-500/30 bg-sky-500/5",
      tone === "warn" && "border-amber-500/30 bg-amber-500/5",
      className,
    )}
  >
    <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", tone === "warn" ? "text-amber-500" : "text-sky-500")} aria-hidden="true" />
    <div className="space-y-1">
      {title && <p className="font-medium text-foreground">{title}</p>}
      <div className="text-muted-foreground">{children}</div>
    </div>
  </div>
);

export const DatacenterNotice = ({ className, testId = "datacenter-notice" }) => (
  <Notice icon={Server} title="Datacenter measurements are not countrywide availability" className={className} testId={testId}>
    Datacenter reference agents run on cloud networks. They show whether a service is reachable from a server in that
    country, which can differ from what people on residential or mobile networks experience. They are always shown separately.
  </Notice>
);

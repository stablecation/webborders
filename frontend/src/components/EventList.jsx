import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { StatusBadge } from "@/components/common/StatusBadge";
import { VantageBadge } from "@/components/common/VantageBadge";
import { EmptyState } from "@/components/common/Page";
import { formatDateTime } from "@/lib/status";

export const EventList = ({ items = [], compact = false, testId = "event-list" }) => {
  if (!items.length) {
    return (
      <EmptyState
        testId={`${testId}-empty`}
        title="No significant availability changes recorded"
        description="An alert is recorded only when a service's status for a country and vantage type changes between available, partial and unreachable."
      />
    );
  }
  return (
    <ol data-testid={testId} className="relative space-y-4 border-l pl-5">
      {items.map((e) => (
        <li key={e.event_id} data-testid={`event-${e.event_id}`} className="relative">
          <span className="absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-background bg-primary" aria-hidden="true" />
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <Link to={`/services/${e.service_slug}`} className="font-semibold hover:underline">{e.service_name}</Link>
            <span className="text-muted-foreground">in</span>
            <Link to={`/countries/${e.country}`} className="hover:underline">{e.country_name}</Link>
            <VantageBadge vantage={e.vantage} />
          </div>
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            <StatusBadge status={e.from_status} vantage={e.vantage} confidence={e.confidence} />
            <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" aria-hidden="true" />
            <StatusBadge status={e.to_status} vantage={e.vantage} confidence={e.confidence} />
            <span className="text-xs text-muted-foreground">{formatDateTime(e.observed_at)}</span>
          </div>
          {!compact && (
            <>
              <p className="mt-2 text-sm text-muted-foreground">{e.observation}</p>
              <p className="mt-1 text-xs italic text-muted-foreground">{e.disclaimer}</p>
            </>
          )}
        </li>
      ))}
    </ol>
  );
};

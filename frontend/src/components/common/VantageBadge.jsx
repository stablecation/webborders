import { Server, Users } from "lucide-react";
import { cn } from "@/lib/utils";
import { useT } from "@/i18n";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

const STYLES = {
  community: "bg-violet-500/10 text-violet-700 dark:text-violet-300 border-violet-500/30",
  datacenter: "bg-sky-500/10 text-sky-700 dark:text-sky-300 border-sky-500/30",
};

export const VantageBadge = ({ vantage, className, testId }) => {
  const t = useT();
  const Icon = vantage === "datacenter" ? Server : Users;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span data-testid={testId} className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-medium", STYLES[vantage], className)}>
          <Icon className="h-3 w-3" aria-hidden="true" />
          {t(`vantage.${vantage}`)}
        </span>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">{t(`vantage.${vantage}_hint`)}</TooltipContent>
    </Tooltip>
  );
};

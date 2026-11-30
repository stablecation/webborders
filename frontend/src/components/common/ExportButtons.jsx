import { FileJson, FileSpreadsheet } from "lucide-react";
import { Button } from "@/components/ui/button";
import { API_BASE } from "@/lib/config";

export function exportUrl(format, params = {}) {
  const query = new URLSearchParams({ format, ...Object.fromEntries(Object.entries(params).filter(([, v]) => v)) });
  return `${API_BASE}/v1/export?${query.toString()}`;
}

export const ExportButtons = ({ params, testPrefix = "export" }) => (
  <div className="flex items-center gap-2">
    <Button asChild variant="outline" size="sm" data-testid={`${testPrefix}-json-button`}>
      <a href={exportUrl("json", params)} download>
        <FileJson /> JSON
      </a>
    </Button>
    <Button asChild variant="outline" size="sm" data-testid={`${testPrefix}-csv-button`}>
      <a href={exportUrl("csv", params)} download>
        <FileSpreadsheet /> CSV
      </a>
    </Button>
  </div>
);

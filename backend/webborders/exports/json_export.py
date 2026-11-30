import json

from webborders.exports.base import COLUMNS, ExportFormat


class JSONExport(ExportFormat):
    name = "json"
    media_type = "application/json"
    extension = "json"
    description = "Aggregated rows plus provenance metadata (methodology version, licence, filters)."

    def render(self, rows: list[dict], meta: dict) -> str:
        return json.dumps({"meta": meta, "columns": list(COLUMNS), "rows": rows}, indent=2, ensure_ascii=False)

COLUMNS = (
    "period_start", "granularity", "service_slug", "country", "country_name", "vantage", "status",
    "confidence", "samples", "ok", "partial", "failed", "ok_ratio", "median_total_ms", "agents",
)


class ExportFormat:
    name = "base"
    media_type = "application/octet-stream"
    extension = "bin"
    description = ""

    def render(self, rows: list[dict], meta: dict) -> str:
        raise NotImplementedError

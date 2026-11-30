import csv
import io

from webborders.exports.base import COLUMNS, ExportFormat


class CSVExport(ExportFormat):
    name = "csv"
    media_type = "text/csv; charset=utf-8"
    extension = "csv"
    description = "One row per period, service, country and vantage. Metadata is available in the JSON export."

    def render(self, rows: list[dict], meta: dict) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in COLUMNS})
        return buffer.getvalue()

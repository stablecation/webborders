"""Export format registry. Add a format by subclassing ExportFormat and registering it in EXPORT_FORMATS."""
from webborders.exports.base import ExportFormat
from webborders.exports.csv_export import CSVExport
from webborders.exports.json_export import JSONExport

EXPORT_FORMATS: dict[str, ExportFormat] = {fmt.name: fmt for fmt in (JSONExport(), CSVExport())}

__all__ = ["EXPORT_FORMATS", "ExportFormat"]

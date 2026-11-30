from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from webborders import METHODOLOGY_VERSION, aggregation
from webborders.config import settings
from webborders.exports import EXPORT_FORMATS
from webborders.routers.services import adapter_or_404, country_or_400
from webborders.timeutil import iso, utcnow

router = APIRouter(prefix="/api/v1", tags=["exports"])


@router.get("/export/formats")
async def export_formats():
    return {"items": [{"name": f.name, "media_type": f.media_type, "extension": f.extension, "description": f.description} for f in EXPORT_FORMATS.values()]}


@router.get("/export")
async def export(
    format: str = Query("json", max_length=16),
    service: Optional[str] = Query(None, max_length=64),
    country: Optional[str] = Query(None, max_length=2),
    vantage: Optional[Literal["community", "datacenter"]] = None,
    days: int = Query(30, ge=1, le=90),
    granularity: Literal["hour", "day"] = "day",
):
    exporter = EXPORT_FORMATS.get(format)
    if exporter is None:
        raise HTTPException(status_code=400, detail=f"Unknown format. Available: {', '.join(EXPORT_FORMATS)}")
    if service:
        adapter_or_404(service)
    if granularity == "hour" and days > 7:
        raise HTTPException(status_code=400, detail="Hourly exports are limited to 7 days")
    code = country_or_400(country)
    rows = await aggregation.export_rows(service, code, vantage, days, granularity)
    meta = {
        "source": "WebBorders",
        "generated_at": iso(utcnow()),
        "methodology_version": METHODOLOGY_VERSION,
        "license": settings.data_license,
        "filters": {"service": service, "country": code, "vantage": vantage, "days": days, "granularity": granularity},
        "notes": [
            "Aggregated data only. No volunteer identities, IP addresses or per-agent records are included.",
            "Rows with vantage=datacenter come from cloud/datacenter networks and do not represent countrywide availability.",
            "Status values describe observed behaviour, not its cause.",
        ],
        "demo_data": False,
    }
    filename = f"webborders-{service or 'all'}-{code or 'all'}-{days}d.{exporter.extension}"
    return Response(
        content=exporter.render(rows, meta),
        media_type=exporter.media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

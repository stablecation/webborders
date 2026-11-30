from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="openstreetmap-api",
    name="OpenStreetMap API",
    category="maps",
    kind="api",
    description="Public editing API of OpenStreetMap, the community-built map of the world.",
    homepage="https://www.openstreetmap.org",
    targets=(
        Target(
            id="api-versions",
            url="https://api.openstreetmap.org/api/versions",
            description="Supported API versions document (XML, under 1 KB)",
            expected_status=(200,),
            body_marker="<version>",
            max_body_bytes=16_384,
        ),
    ),
    tags=("maps", "api", "open-data"),
)

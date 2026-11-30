from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="cloudflare",
    name="Cloudflare",
    category="infrastructure",
    kind="infrastructure",
    description="CDN and network provider in front of a large share of the web, measured via its trace endpoint.",
    homepage="https://www.cloudflare.com",
    targets=(
        Target(
            id="cdn-trace",
            url="https://www.cloudflare.com/cdn-cgi/trace",
            description="Plain-text edge trace endpoint (agents never store its contents)",
            expected_status=(200,),
            body_marker="colo=",
            max_body_bytes=4_096,
        ),
    ),
    tags=("cdn", "edge", "infrastructure"),
)

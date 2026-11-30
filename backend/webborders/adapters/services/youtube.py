from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="youtube",
    name="YouTube",
    category="video",
    kind="website",
    description="Video sharing platform, measured through its small public robots.txt file.",
    homepage="https://www.youtube.com",
    targets=(
        Target(
            id="robots",
            url="https://www.youtube.com/robots.txt",
            description="Public robots.txt (a few hundred bytes)",
            expected_status=(200,),
            body_marker="User-agent",
            max_body_bytes=16_384,
        ),
    ),
    tags=("video", "streaming"),
    notes="Measures reachability of the web front end only; video delivery uses separate CDN hosts.",
)

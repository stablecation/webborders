from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="internet-archive",
    name="Internet Archive",
    category="reference",
    kind="website",
    description="Non-profit digital library that runs the Wayback Machine.",
    homepage="https://archive.org",
    targets=(
        Target(
            id="homepage",
            url="https://archive.org/",
            description="Public homepage",
            expected_status=(200,),
            body_marker="Internet Archive",
        ),
    ),
    tags=("archive", "library", "wayback-machine"),
)

from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="github",
    name="GitHub",
    category="developer",
    kind="website",
    description="Code hosting and collaboration platform used by most open-source projects.",
    homepage="https://github.com",
    targets=(
        Target(
            id="homepage",
            url="https://github.com/",
            description="Public homepage (first 256 KB inspected)",
            expected_status=(200,),
            body_marker="GitHub",
        ),
    ),
    tags=("git", "open-source", "code"),
)

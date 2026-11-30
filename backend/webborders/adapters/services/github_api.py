from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="github-api",
    name="GitHub REST API",
    category="developer",
    kind="api",
    description="Public REST API root of GitHub, used by CI systems, package managers and developer tools.",
    homepage="https://docs.github.com/rest",
    targets=(
        Target(
            id="api-root",
            url="https://api.github.com/",
            description="Unauthenticated API root document (JSON)",
            expected_status=(200,),
            body_marker="current_user_url",
            max_body_bytes=65_536,
        ),
    ),
    tags=("api", "json", "developer-tools"),
)

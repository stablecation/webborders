from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="duckduckgo",
    name="DuckDuckGo",
    category="search",
    kind="website",
    description="Privacy-focused web search engine.",
    homepage="https://duckduckgo.com",
    targets=(
        Target(
            id="homepage",
            url="https://duckduckgo.com/",
            description="Public homepage",
            expected_status=(200,),
            body_marker="DuckDuckGo",
        ),
    ),
    tags=("search", "privacy"),
)

from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="google-search",
    name="Google Search",
    category="search",
    kind="website",
    description="Google's web search front end, measured through its lightweight connectivity-check endpoint.",
    homepage="https://www.google.com",
    targets=(
        Target(
            id="generate-204",
            url="https://www.google.com/generate_204",
            description="Connectivity-check endpoint that returns an empty 204 response",
            expected_status=(204,),
            max_body_bytes=4_096,
        ),
    ),
    tags=("search", "connectivity-check"),
)

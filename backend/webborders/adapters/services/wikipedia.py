from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="wikipedia",
    name="Wikipedia",
    category="reference",
    kind="website",
    description="Free, multilingual online encyclopedia operated by the Wikimedia Foundation.",
    homepage="https://www.wikipedia.org",
    targets=(
        Target(
            id="portal",
            url="https://www.wikipedia.org/",
            description="Multilingual portal page",
            expected_status=(200,),
            body_marker="Wikipedia",
        ),
    ),
    tags=("encyclopedia", "wikimedia", "knowledge"),
)

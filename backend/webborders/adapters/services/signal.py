from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="signal",
    name="Signal",
    category="messaging",
    kind="website",
    description="Website of the Signal private messenger, operated by the non-profit Signal Foundation.",
    homepage="https://signal.org",
    targets=(
        Target(
            id="homepage",
            url="https://signal.org/",
            description="Public homepage",
            expected_status=(200,),
            body_marker="Signal",
        ),
    ),
    tags=("messaging", "privacy"),
    notes="Measures the public website only, not the messaging service endpoints used by the apps.",
)

from webborders.adapters.base import ServiceAdapter, Target
from webborders.adapters.registry import load_adapters


def test_registry_loads_at_least_ten_valid_adapters():
    adapters = load_adapters()
    assert len(adapters) >= 10
    for slug, adapter in adapters.items():
        assert adapter.errors() == [], slug
        assert adapter.source_file.endswith(".py")


def test_every_target_is_public_https():
    for adapter in load_adapters().values():
        for target in adapter.targets:
            assert target.url.startswith("https://")
            assert target.method in ("GET", "HEAD")


def _adapter(**overrides):
    base = dict(slug="example-service", name="Example", category="reference", description="An example service for tests.",
                homepage="https://www.example.org", targets=(Target(id="home", url="https://www.example.org/"),))
    base.update(overrides)
    return ServiceAdapter(**base)


def test_validation_catches_unsafe_or_malformed_definitions():
    assert _adapter().errors() == []
    assert any("https" in e for e in _adapter(targets=(Target(id="home", url="http://www.example.org/"),)).errors())
    assert any("IP literal" in e for e in _adapter(targets=(Target(id="home", url="https://10.0.0.1/"),)).errors())
    assert any("public domain" in e for e in _adapter(targets=(Target(id="home", url="https://router.local/"),)).errors())
    assert any("port" in e for e in _adapter(targets=(Target(id="home", url="https://www.example.org:8080/"),)).errors())
    assert any("method" in e for e in _adapter(targets=(Target(id="home", url="https://www.example.org/", method="POST"),)).errors())
    assert any("slug" in e for e in _adapter(slug="Bad Slug").errors())
    assert any("category" in e for e in _adapter(category="nope").errors())
    duplicate = (Target(id="a", url="https://www.example.org/"), Target(id="a", url="https://www.example.org/x"))
    assert any("unique" in e for e in _adapter(targets=duplicate).errors())

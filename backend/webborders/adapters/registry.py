import importlib
import pkgutil
from typing import Optional

from webborders.adapters import services as services_pkg
from webborders.adapters.base import ServiceAdapter
from webborders.database import get_db
from webborders.timeutil import utcnow

_ADAPTERS: Optional[dict[str, ServiceAdapter]] = None


class AdapterError(Exception):
    pass


def load_adapters() -> dict[str, ServiceAdapter]:
    """Discover every module in adapters/services that exposes ADAPTER, and validate it."""
    adapters: dict[str, ServiceAdapter] = {}
    errors: list[str] = []
    for module_info in sorted(pkgutil.iter_modules(services_pkg.__path__), key=lambda m: m.name):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{services_pkg.__name__}.{module_info.name}")
        adapter = getattr(module, "ADAPTER", None)
        if not isinstance(adapter, ServiceAdapter):
            errors.append(f"{module_info.name}.py: missing ADAPTER = ServiceAdapter(...)")
            continue
        object.__setattr__(adapter, "source_file", f"backend/webborders/adapters/services/{module_info.name}.py")
        errors += adapter.errors()
        if adapter.slug in adapters:
            errors.append(f"{adapter.slug}: duplicate slug")
        adapters[adapter.slug] = adapter
    if errors:
        raise AdapterError("Invalid service adapters:\n" + "\n".join(errors))
    return adapters


def get_adapters() -> dict[str, ServiceAdapter]:
    global _ADAPTERS
    if _ADAPTERS is None:
        _ADAPTERS = load_adapters()
    return _ADAPTERS


async def sync_services() -> None:
    db = get_db()
    adapters = get_adapters()
    now = utcnow()
    for adapter in adapters.values():
        data = adapter.to_dict()
        await db.services.update_one(
            {"slug": adapter.slug},
            {"$set": {**data, "retired": False, "updated_at": now}, "$setOnInsert": {"active": True, "created_at": now}},
            upsert=True,
        )
    await db.services.update_many({"slug": {"$nin": list(adapters)}}, {"$set": {"retired": True, "active": False}})


async def active_slugs() -> set[str]:
    docs = await get_db().services.find({"active": True, "retired": False}, {"slug": 1}).to_list(1000)
    return {d["slug"] for d in docs if d["slug"] in get_adapters()}


async def service_states() -> dict[str, bool]:
    docs = await get_db().services.find({}, {"slug": 1, "active": 1}).to_list(1000)
    return {d["slug"]: bool(d.get("active")) for d in docs}


def targets_payload(slugs: set[str]) -> list[dict]:
    tasks = []
    for slug, adapter in get_adapters().items():
        if slug in slugs:
            tasks += [t.to_task(slug) for t in adapter.targets]
    return tasks

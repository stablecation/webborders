# Extension points

WebBorders is designed so that common additions touch one file and one registration line.

## Service adapters

One file in `backend/webborders/adapters/services/`. Discovered automatically. See [ADAPTERS.md](ADAPTERS.md).

## Measurement validators

`backend/webborders/validation.py`:

```python
class NoEmptyBodies(Validator):
    name = "no_empty_bodies"
    description = "A successful GET must return at least one byte."

    def check(self, m, ctx):
        if m.http and m.http.ok and m.http.body_bytes == 0:
            return "empty_body"
        return None

VALIDATORS.append(NoEmptyBodies())
```

Validators run in order; the first returned reason rejects the measurement. Their names and descriptions are published on the Methodology page automatically. Add a test in `backend/tests/test_validation.py`.

## Export formats

`backend/webborders/exports/`: subclass `ExportFormat`, set `name`, `media_type`, `extension` and `description`, implement `render(rows, meta)`, and add the instance to `EXPORT_FORMATS` in `exports/__init__.py`. The `/api/v1/export?format=<name>` endpoint and the Export buttons pick it up.

## Agent checks

`agent/webborders_agent/checks/` holds one module per stage. A new stage must keep the agent standard-library only, respect the safety module, and be added to the server's `MeasurementIn` model and `PhaseConsistency` validator in the same pull request.

## Dashboard widgets

`frontend/src/visualizations/`: create a component in `widgets/`, then add an entry to `registry.js`:

```js
{ id: "my-widget", title: "My widget", span: "lg:col-span-6", Component: MyWidget }
```

Widgets receive no props and fetch their own data through `useApi`.

## Translations

Copy `frontend/src/i18n/locales/en.json` to `<code>.json`, translate the values, and register it in `frontend/src/i18n/index.js`:

```js
export const LOCALES = { en: { label: "English", messages: en }, es: { label: "Español", messages: es } };
```

A unit test ensures every locale defines all English keys.

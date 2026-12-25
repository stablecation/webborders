# Contributing to NetLens

Thank you for helping make internet availability visible. This guide covers how to set up the project, what we expect from changes, and how reviews work. By participating you agree to the [code of conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

1. **Run an agent.** Create an account on an instance, create an agent key and run the agent on a network you are allowed to use. See [docs/AGENT.md](docs/AGENT.md).
2. **Add a service adapter.** One Python file describing a public endpoint. See [docs/ADAPTERS.md](docs/ADAPTERS.md).
3. **Pick a proposed task.** [docs/CONTRIBUTOR_TASKS.md](docs/CONTRIBUTOR_TASKS.md) lists scoped work with acceptance criteria. Comment on (or open) an issue to claim one before you start.
4. **Improve documentation and translations.** Locale files live in `frontend/src/i18n/locales/`.
5. **Review methodology.** Challenge thresholds and wording in [docs/METHODOLOGY.md](docs/METHODOLOGY.md) by opening a discussion.

## Development setup

Follow "Local development" in the [README](README.md). In short: MongoDB 7, Python 3.11+ for the backend, Python 3.9+ for the agent, Node 20+ with **yarn** for the frontend.

```bash
cd backend && pip install -r requirements.dev.txt && pytest
cd agent && pip install -e .[test] && pytest
cd frontend && yarn install && CI=true yarn test --watchAll=false
```

Backend tests create a uniquely named throwaway database (`webborders_pytest_<random>`) on the MongoDB at `MONGO_URL` and drop only that database afterwards. Never point tests at a production server.

## Mobile navigation checklist

Check [`MobileMenu`](frontend/src/components/layout/Navbar.jsx) and its [`Sheet`](frontend/src/components/ui/sheet.jsx) in a signed-out browser at 390 × 844 CSS pixels. Start on `/` with English selected.

- [ ] Tap **Open menu** (`nav-mobile-menu`). A panel titled **NetLens** opens from the right over a dimmed page.
- [ ] Tap **Services** (`mobile-nav-services`). The panel closes, the URL changes to `/services` and the Services link is marked as current when you reopen the menu.
- [ ] Tap **Close** (×). Reopen and tap the dimmed area outside the panel. Both actions dismiss the menu and leave you on `/services`.
- [ ] Tab to **Open menu** and press Enter. Focus moves inside the panel. Use Tab and Shift+Tab to cycle through the links and **Close**. Focus stays in the panel.
- [ ] Press Escape. The panel closes without changing the route and focus returns to **Open menu**. Press Enter to reopen it, Tab to **Dashboard** and press Enter. The panel closes and the URL changes to `/dashboard`.

## Ground rules for changes

- **Never fabricate data.** No placeholder statistics, sample agents or simulated measurements in code, fixtures shipped to users, or screenshots. Empty states must say *insufficient data*.
- **Observations, not explanations.** User-facing text must not attribute a failure to censorship, a government or an ISP. Describe what was measured.
- **Datacenter results stay separate.** Anything that aggregates results must keep the `community` and `datacenter` vantages apart.
- **Safety first for the agent.** The agent only measures reviewed targets, uses GET/HEAD, follows no redirects outside the allow-list, refuses private addresses and runs at most every 5 minutes. Changes that loosen these limits need a security review.
- **Privacy.** Do not store or log volunteer IP addresses. Use `security.request_ip_hash` for anything that needs a per-client key.
- **No paid or proprietary dependencies** for core functionality. The agent must remain standard-library only.
- **Tests.** New behaviour needs tests. Bug fixes need a regression test.

## Code style

- Python: PEP 8, max line length 160, checked with `flake8` (`backend/.flake8`). Type hints on public functions.
- JavaScript: functional React components, Tailwind utility classes, components from `src/components/ui`. Every interactive element gets a unique, kebab-case `data-testid`.
- Keep functions small and comments short. Prefer clear names over comments.

## Pull requests

1. Fork, create a branch (`adapter/mastodon-social`, `fix/history-bucket`, ...).
2. Make focused commits with descriptive messages.
3. Run the test suites listed above.
4. Open a pull request using the template. Link the issue it resolves.
5. A maintainer reviews within a reasonable time. Adapter PRs are checked against the adapter guidelines, including the target's terms of service.

Maintainers squash-merge. By submitting a contribution you agree that it is licensed under the Apache License 2.0.

## Reporting bugs and proposing features

Use the issue templates. For security problems, **do not open a public issue**; follow [SECURITY.md](SECURITY.md).

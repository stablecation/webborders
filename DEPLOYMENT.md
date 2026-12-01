# Deploying WebBorders

Three supported ways to run a public instance:

| Option | Use it when |
| --- | --- |
| [Render + MongoDB Atlas](#render--mongodb-atlas) | You want managed hosting from this repository |
| [Docker Compose](docs/SELF_HOSTING.md) | You run your own server |
| [GitHub Pages](#github-pages) | Not supported for the full app; read why and what to use instead |

In every option the browser must reach the pages and the API on **one origin**. Sessions use `HttpOnly`, `SameSite=Lax` cookies, which browsers do not send on cross-site API calls.

## Render + MongoDB Atlas

The repository's `render.yaml` now defines **one free Docker web service**, not a paid private service. The root `Dockerfile` builds React and serves the frontend from FastAPI. Both use the same browser origin (including cookies and API links), and MongoDB Atlas stores persistent data. The original Docker Compose architecture is unchanged.

This is suitable for a free-tier pilot, not guaranteed continuous monitoring. See [Render free-tier limits](https://render.com/docs/free).

### 1. Create the database (MongoDB Atlas)

1. Create a project and a Free (M0) cluster at <https://cloud.mongodb.com>.
2. **Database Access → Add New Database User**: use a unique generated password and the `readWrite` role on database `webborders`. Avoid a database-wide admin role.
3. **Connect → Drivers**: copy the connection string. It looks like
   `mongodb+srv://USER:PASSWORD@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority`.
   URL-encode special characters in the password. Never commit this string or share it in screenshots.
4. Once the Render service is created, open its **Connect → Outbound** panel and add the listed outbound IP ranges to Atlas under **Network Access**. See [Render's outbound IP documentation](https://render.com/docs/outbound-ip-addresses). Do not allow every address. You may need to redeploy after Atlas updates its access list.

The backend creates its collections and indexes automatically; no database import is needed.

### 2. Deploy one free service (Render)

1. Render dashboard → **New → Blueprint** → connect `stablecation/webborders` → branch `main` → configuration path `render.yaml`.
2. Check the preview. It should contain exactly **one Web Service**, with compute plan **Free**, and no private service, worker, paid database or disk. Cancel if anything paid is listed. If a payment screen still appears, check account verification and the workspace plan first.
3. Enter the three requested values privately in Render:

   | Variable | Value |
   | --- | --- |
   | `MONGO_URL` | The Atlas connection string from step 1 |
   | `ADMIN_EMAIL` | Email of the instance owner |
   | `ADMIN_PASSWORD` | A unique strong password (seeds the admin only on first startup) |

   Render generates `JWT_SECRET` and `IP_HASH_SECRET` automatically. The Blueprint sets the database name and HTTPS-only cookie flag. The public origin defaults to Render's runtime `RENDER_EXTERNAL_URL`; no frontend URL, CORS setting or external reverse proxy is necessary. The container binds to Render's `PORT` with a default of 10000.
4. Apply/create the Blueprint. Add Render's outbound IP ranges to Atlas as described above. If the initial deploy fails while Atlas is still blocking those connections, trigger a manual deploy after allowlisting them.
5. Wait for a successful deployment, then open the displayed `https://…onrender.com` address.
6. For an existing deployment, apply this Blueprint as a new free service; inspect and remove any unused paid resources separately. Do not assume changing a Blueprint automatically deletes existing resources.
7. Optional custom domain: configure it in Render, set `PUBLIC_BASE_URL` to that exact HTTPS origin and redeploy. The frontend detects its origin at runtime, so it does not need a rebuild for a domain change.

### 3. Verify the deployment

1. Visit `https://<origin>/api/v1/health`; it must return JSON with a status of `ok`. This verifies database connectivity.
2. Sign in with the seeded admin, then navigate to dashboard, map, services and account. Refresh a nested service page: it must still load the app. Verify that a missing `/api/v1/...` endpoint returns 404 JSON rather than the frontend.
3. Open **Admin → Deployment**. Initially `TRUSTED_PROXIES` is unset, so incoming forwarded IP headers are ignored. This is safe against spoofing, but visitors may share rate limits. Inspect the actual connecting address and forwarded-header chain. Set only infrastructure proxy addresses/ranges verified for your deployment and the exact trusted hop count. Keep `--no-proxy-headers` enabled. Verify the forged-header test remains green and the resolved client address is correct. Do not increase the hop count blindly or trust all IPs.
4. `curl -sI https://<origin>/` should show the page Content-Security-Policy, HSTS, X-Content-Type-Options, Referrer-Policy and X-Frame-Options. The API uses its own stricter policy. Check the map/browser console for CSP errors.
5. `https://<origin>/api/v1/alerts/rss` should use the correct public URL for its links.
6. Verify the volunteer agent download and registration flow. Confirm the reference agent reports its measurements as datacenter observations, not representative countrywide availability.
7. If desired, run the repository's existing end-to-end security suite against the instance; see `backend/tests/e2e/test_security_e2e.py`.

### Operating notes

- Render's free web service sleeps after 15 minutes without incoming traffic and can restart; the first request after sleep may be slow. The built-in reference agent pauses when the instance sleeps. Do not claim continuous or worldwide monitoring from this host.
- Free bandwidth, build minutes, compute hours, memory, and Atlas storage are limited. Monitor usage in both dashboards. Do not add payment details just to bypass a limit; consider community self-hosting for continuous operation. Measurements are not automatically pruned by this version.
- Run just one process with the built-in reference agent enabled. The single-service image sets one Uvicorn worker.
- Changing the session-signing secret signs out sessions. Changing the IP-hash secret resets rate-limit identities. Keep both stable and private.
- Back up Atlas using a method supported by your tier, such as periodic exports. Render's own filesystem is ephemeral.
- The uploaded source did not contain a Yarn lockfile. The build uses the existing repository's Yarn resolution strategy. Commit a freshly resolved lockfile after confirming the CI build if you need reproducible dependency installation.
- The single-service build and smoke tests run in GitHub Actions; do not deploy a failed build.

## Docker Compose

See [docs/SELF_HOSTING.md](docs/SELF_HOSTING.md). In short:

```bash
git clone https://github.com/stablecation/webborders.git && cd webborders
cp env.example .env && $EDITOR .env
docker compose up -d --build
```

To use Atlas instead of the bundled MongoDB, set `MONGO_URL` for the backend service in `docker-compose.yml` to the Atlas connection string and remove the `mongo` service.

## GitHub Pages

GitHub Pages can only host static files on `*.github.io` (or a custom domain), while the API would live on another origin. That breaks WebBorders in three ways:

1. Session cookies are `SameSite=Lax`, so sign-in, the account area and moderation stop working. Relaxing this to `SameSite=None` would weaken the CSRF protection and is not offered.
2. The page's Content-Security-Policy allows connections to its own origin and the configured API origin only, and client-side routes such as `/services/wikipedia` return 404 on Pages when opened directly.
3. Rate limiting and proxy trust are designed around one reverse proxy in front of the API.

Use the same-origin setup instead: the single `webborders` web service on Render serves both React and FastAPI directly. Docker Compose also supports same-origin hosting through its bundled nginx. If you want a `github.io` address anyway, publish a small landing page there that links to the instance.

## Publishing checklist for maintainers

Files that must never be committed: `.env`, `backend/.env`, `frontend/.env`, `memory/test_credentials.md` (all ignored by `.gitignore`). `python scripts/check_secrets.py` fails CI if one is tracked. Templates are named `env.example`.

### Cleaning the Git history

Early commits of this repository contain internal development files (`memory/`, `test_reports/`, `test_result.md`, `design_guidelines.json`, `.screenshots/`, screenshots in the root) and one test report that names the owner's email address. No password, key or secret was ever committed. Removing the files from `main` does not remove them from older commits.

History rewriting is destructive, does not guarantee privacy, and is independent of this deployment change. Only do it after making a backup and obtaining maintainer approval. A fresh history is one possible approach:

```bash
git clone https://github.com/stablecation/webborders.git && cd webborders
git checkout --orphan clean
git add -A
git commit -m "WebBorders 0.1.0"
git branch -M clean main
git push --force origin main
```

To keep the individual commits, rewrite them with [git-filter-repo](https://github.com/newren/git-filter-repo) in a **fresh clone**:

```bash
pip install git-filter-repo
git clone https://github.com/stablecation/webborders.git && cd webborders
printf 'OWNER_EMAIL@example.com==>[redacted]\n' > ../replacements.txt   # put the real address on the left
git filter-repo --invert-paths --path memory --path test_reports --path test_result.md \
  --path design_guidelines.json --path .screenshots --path-glob '*.jpeg'
git filter-repo --replace-text ../replacements.txt
git remote add origin https://github.com/stablecation/webborders.git
git push --force origin main
```

Afterwards:

- Old commits stay reachable by hash on GitHub until they are garbage-collected, and in every existing clone or fork. Ask GitHub Support to remove cached views and dangling commits if that matters.
- Delete other branches and tags that still point at the old history.
- A hosted development workspace that still holds the old history cannot push to the rewritten branch. Save from it to a separate branch (for example `workspace`) and bring changes into `main` with a pull request that contains only source files.

## GitHub account sign-in

Register a GitHub OAuth App for your instance. For the hosted site use
`https://webborders.onrender.com` as its homepage and
`https://webborders.onrender.com/api/auth/github/callback` as its callback.
Configure GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in the backend environment
before deploying. Set PUBLIC_BASE_URL to the public origin or use Render's
RENDER_EXTERNAL_URL. Serve the frontend and API on the same origin.

Existing users with an active session can open Account → Settings → Connect GitHub
using the same verified primary email. This preserves their agent keys and role.
For a signed-out legacy user, an operator must verify ownership of both accounts
before binding the numeric GitHub ID (stored as a string in users.github_id)
to the existing record. Pre-link the administrator before rollout.

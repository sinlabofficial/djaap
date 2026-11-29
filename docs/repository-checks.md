# Repository checks and toolchain

| Tool | Version or source |
| --- | --- |
| Python | 3.14 (`.python-version`, `pyproject.toml`, CI, Docker) |
| Django | 6.1.x (`pyproject.toml`, `uv.lock`) |
| Node.js | 22 (`package.json`, CI, Docker) |
| PostgreSQL | 16 in development Compose and smoke tests |
| TailwindCSS | 4.x, locked in `package-lock.json` |

Install locked dependencies with `uv sync --all-extras --locked` and `npm ci`,
or `just install`. Development Compose builds its own Node dependencies; it
never uses host `node_modules`.

| Command | What it checks |
| --- | --- |
| `just verify` | CSS build, Django checks, Ruff, Mypy, migration plan, parity, and backend tests with the 80% coverage gate. |
| `just parity-check` | Tool versions, documented commands, and links in public repository docs. |
| `just release-migration-readiness` | Migration consistency and plan against disposable SQLite. It does not apply migrations. |
| `just runtime-image` then `just release-container-smoke` | Non-root production image, login and static CSS over HTTP, using disposable PostgreSQL and synthetic configuration. |
| `bash docker/app/dev-assets-smoke.sh` | A template edit regenerates the CSS bundle Django serves in Compose. |

Repository checks do not prove external worker liveness, managed database
backup or restore, ingress/TLS behavior, or alert delivery. Those checks need
an actual deployment environment. See the [deployment baseline](deployment-baseline.md)
for release order and operational evidence.

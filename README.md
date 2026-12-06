# HabitFlow

HabitFlow is a full-stack habit tracker built as a collaborative academic project. It helps users build a daily routine by checking off habits, seeing their daily progress, and tracking consecutive completion days.

## What the original project does

- Register, sign in, sign out, and manage account details and passwords.
- Add suggested or custom habits, edit them, and remove them from the dashboard.
- Mark habits complete or undo today's completion; view streaks and a daily progress ring.
- Use private dashboards and profiles backed by user-scoped data. The project also includes a public mission page.

The portfolio preparation keeps the original UI, assets, Git history, and contributors. It updates the dependencies and local setup, moves secrets into environment configuration, corrects API and UI behavior, and adds repeatable tests. It does not claim that these improvements created the original features.

## Application Screenshots

### Dashboard

![HabitFlow dashboard showing three habits, two completed, and a 67% daily progress ring](docs/screenshots/04-dashboard.png)

See today's habits, daily progress, and individual streaks at a glance.

### Homepage

![HabitFlow homepage with links to sign in, create an account, or read the mission](docs/screenshots/01-homepage.png)

Sign in, create an account, or learn more about HabitFlow.

### Habit creation

![Suggested habits and the form for creating a custom habit](docs/screenshots/05-habit-creation.png)

Choose a suggested habit or create your own with a title and an optional description.

### Completion and streaks

![Dashboard showing all three habits complete and a four-day streak for Evening stretch](docs/screenshots/06-completion-and-streaks.png)

Completing Evening stretch updates its streak and brings the day's progress to 100%.

## Architecture

```mermaid
flowchart LR
    Browser["Angular 21: pages and dashboard"] -->|"/api/users/ · JSON"| Proxy["Same-origin proxy"]
    Proxy --> API["Django 5.2 LTS + Django REST Framework"]
    API --> DB[("SQLite")]
```

- [backend/](backend/) contains Django settings, API views, authentication, models, and migrations. The API enforces authentication and habit ownership; the Angular route guard is only a navigation aid.
- [frontend/habit-flow/](frontend/habit-flow/) contains the Angular UI, the development proxy, unit tests, and Playwright tests. In local development, Angular forwards `/api/**` to Django on port 8000 by default.
- The app uses Django REST Framework tokens stored in the browser. A habit's current streak survives through the day after its last completion and resets after a missed day. Day boundaries are in UTC. If a completion request crosses midnight and would change the new day's state, the API returns a conflict instead. Removing a habit hides it via a soft delete; the app does not maintain a daily history log.

## Local setup

Install **Python 3.11** and **Node.js 24 with npm**. Commands start at the repository root. The verification environment used Python 3.11.9 and Node.js 24.13.0.

### 1. Start Django

On Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux (bash/zsh):

```sh
python3.11 -m venv .venv
source .venv/bin/activate
```

With the virtual environment active, run the following in either shell. The setup command creates an ignored local `.env` with a generated secret without printing it. If you already have that file, keep it and configure the variables using [the template](backend/.env.example) as a reference.

```sh
python -m pip install -r backend/requirements.txt
python -c "from pathlib import Path; from secrets import token_urlsafe; template = Path('backend/.env.example').read_text(); Path('backend/.env').open('x', encoding='utf-8').write(template.replace('replace-with-a-generated-key', token_urlsafe(48)))"
python backend/manage.py migrate
python backend/manage.py runserver 127.0.0.1:8000
```

### 2. Start Angular

From the repository root in another terminal:

```sh
cd frontend/habit-flow
npm ci
npm start
```

Open [http://localhost:4200](http://localhost:4200/), create an account, and sign in. To use a different Django address, set `HABITFLOW_API_TARGET` in the Angular process environment before starting it.

## Checks and tests

Backend commands, with the virtual environment active, from the repository root:

```sh
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
python backend/manage.py test users
python -m pip check
```

Django runs the tests against a separate, in-memory SQLite database. Tests cover account registration and login, profile and password changes, habit CRUD, completion and undo, date rollover (including interleaved completion requests), and user isolation.

Frontend commands from [frontend/habit-flow/](frontend/habit-flow/):

```sh
npm test -- --watch=false
npm run build
npm audit
npm audit --omit=dev
```

For browser tests, keep the Python virtual environment active and run these commands from the same frontend directory:

```sh
npx playwright install
npm run test:e2e
```

On Linux, run `npx playwright install --with-deps` instead if system browser libraries are missing. Playwright starts its own Django and Angular instances on ports **8800** and **4420**, and migrates a new temporary database. It does not use or clear the normal local database. The suite covers signup, first-submit login success and failure, route protection, profile updates, and the full habit lifecycle in Chromium, Firefox, and WebKit. Use `npm run test:e2e -- --project=chromium` to run just one browser.

For a backend dependency audit, run `pip-audit -r backend/requirements.txt` from the repository root with [pip-audit](https://pypi.org/project/pip-audit/) installed in a tooling environment.

### Known dependency advisory

As of the December 2026 audit, npm reports one **high-severity** development-only finding for `tar` 7.5.24, reached through Angular CLI's package tooling. The [node-tar advisories](https://github.com/isaacs/node-tar/security/advisories) include filesystem writes outside the intended extraction directory and denial of service from a malicious archive. The library is not part of the deployed Angular bundle or Django API. Patched `tar` 8 releases changed the extraction API; forcing that upgrade broke a normal package extraction in Angular CLI's dependency chain. Until a compatible fix is available, use the checked-in lockfile and a trusted registry, and avoid running CLI installers against untrusted packages or archives. Recheck with `npm audit` when updating Angular CLI.

## Configuration and deployment notes

| Setting | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required. Generate a unique secret per environment. Never reuse the key from the original Git history. |
| `DJANGO_DEBUG` | Off unless explicitly set to `true`. The example enables it for local development only. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames. Set explicitly for public hosting. |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Comma-separated origins for a cross-origin client. Leave empty for the same-origin setup. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins for CSRF-protected endpoints, if needed. |
| `DJANGO_DB_PATH` | Optional SQLite path; defaults to `backend/db.sqlite3`. Use an absolute path outside the checkout for deployed data. |
| `DJANGO_TRUST_PROXY_HTTPS` | Enable only if Django is behind a trusted TLS proxy that strips and sets `X-Forwarded-Proto`. |

For public hosting, serve the built Angular files over HTTPS with SPA route fallback and forward `/api/` to Django with a production WSGI or ASGI server. If enabling Django admin, route `/admin/` and serve the collected assets from `/static/`. Do not run the two development servers publicly.

Run `python backend/manage.py check --deploy` against the deployment settings. The default HSTS policy covers only the current host; it does not opt all subdomains into HTTPS or enroll the domain in browser preload. Decide those settings with the domain owner.

The current authentication design is appropriate for a local portfolio demo, but browser-stored tokens are readable by same-origin scripts and sign-out removes the local token without revoking it at the server. Before a public deployment, review password requirements, login rate limiting, and token expiry, revocation, and storage. Existing data from older versions may contain ambiguous completion dates after historical undo operations; this change does not invent a completion history or rewrite SQLite data.

## Contributors

The original HabitFlow academic project was built by **Eric Garcia**, **Sebastian Artiga**, **Ramon Mata**, **Camila Perez Triana**, and **Israel Valladares**.

Ramon Mata contributed to the academic project as a full-stack developer. Both `ramon3mata` and `Croaton465` are his GitHub accounts. After the academic project, Ramon led the portfolio modernization described above. Original author names and handles remain unchanged in the [commit history](https://github.com/ramon3mata/HabitFlow/commits/main/).

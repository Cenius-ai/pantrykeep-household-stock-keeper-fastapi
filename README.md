# Pantrykeep Household Stock Keeper — production-ready FastAPI monitoring dashboard starter

Want to run your own monitoring dashboard without paying for SaaS? **Pantrykeep Household Stock Keeper** is a free, Apache-2.0-licensed FastAPI project that you can clone and self-host today. Pantrykeep is a server-rendered FastAPI + Jinja2 household stock keeper. Every Pantrykeep Household Stock Keeper feature — every screen, every seed record — is here. [Open Pantrykeep Household Stock Keeper on cenius.ai](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi) to modify it without writing code.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-FastAPI-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![Pantrykeep Household Stock Keeper — monitoring dashboard](.github/media/poster.png)

![Pantrykeep Household Stock Keeper demo — monitoring dashboard built with FastAPI](.github/media/hero_flagship.gif)

📽 **[Watch the walkthrough](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi)** — plays on cenius.ai · [MP4 file](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="Pantrykeep Household Stock Keeper monitoring dashboard screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="Pantrykeep Household Stock Keeper monitoring dashboard screenshot 2"/> <img src=".github/media/shot-3.png" width="32%" alt="Pantrykeep Household Stock Keeper monitoring dashboard screenshot 3"/>

## Architecture

Kick off `./install.sh` to pull packages and seed the database, then the app is up. The FastAPI codebase (72 files) is self-contained — no external services needed to evaluate it. Top-level layout: `pantrykeep/`, `static/`, `templates/`, `tests/`. See [`INSTALL.md`](INSTALL.md) for complete setup instructions.

## Features

- Email/password accounts and session access
- Pantry product inventory CRUD
- Consume and open stock actions
- Generated shopping list from minimum stock
- Recurring household chores
- Dashboard overview
- Seed data and open-source README

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Usage guide

### Overview

This is **Pantrykeep Household Stock Keeper** — an HTTP API + web UI. This document covers the surface area you can use, with copy-pasteable examples for each entry point. For setup, see `INSTALL.md`.

### Quickstart

After completing the install steps in `INSTALL.md`:

```bash
uvicorn app.main:app --reload    # start the server
## in another terminal:
curl http://localhost:8000/
```

### Endpoints

Every endpoint below was extracted from the source by the route scanner (Next.js / FastAPI / Flask / Django / Express).

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### Can I deploy Pantrykeep Household Stock Keeper on my own infrastructure?

It runs entirely on your own machine. Clone, run `./install.sh`, and follow [`INSTALL.md`](INSTALL.md) — the whole stack is in this repo, no external dependencies required.

### Can non-developers customise Pantrykeep Household Stock Keeper?

The easiest route: [visit the project on cenius.ai](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi), tell the platform what to change, and collect the updated build. No source-editing needed.

### How is Pantrykeep Household Stock Keeper built technically?

Powered by FastAPI. This repo is the real thing — full source, seed data, and all — ready to clone and start up. Highlights include consume and open stock actions.

### Can I use Pantrykeep Household Stock Keeper in a commercial project?

Yes. The code is Apache-2.0-licensed — use it, modify it, and ship it commercially. See [LICENSE](LICENSE).

### How do I customise Pantrykeep Household Stock Keeper's branding?

Yes — and the easiest way is [remixing it on cenius.ai](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi): modifications made on the platform come with full rebrand and relicense rights over your derivative.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix Pantrykeep Household Stock Keeper on the marketplace](https://cenius.ai/marketplace/p/pantrykeep-household-stock-keeper?ref=gh&utm_campaign=pantrykeep-household-stock-keeper-fastapi) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)

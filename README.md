<!-- Project README -->

<h1 align="center">Indexed</h1>

<p align="center">
  <strong>Biometric identification platform for government agencies</strong><br>
  Upload images, extract fingerprint &amp; facial features, and search them against a secured database.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.12-blue">
  <img alt="Django" src="https://img.shields.io/badge/django-5.x-092E20">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/postgres-16-336791">
  <img alt="License" src="https://img.shields.io/badge/license-AGPL--3.0-green">
  <img alt="Status" src="https://img.shields.io/badge/status-early%20development-orange">
</p>

---

> ⚠️ **Sensitive system.** Indexed processes biometric data on behalf of government
> agencies. Deploy it only under a lawful basis with appropriate authorization, data-
> protection safeguards, audit logging, and consent/retention controls. See
> [Security & Compliance](#security--compliance).

## Overview

**Indexed** is an open-source platform that lets authorized agencies submit an image,
extract biometric features from it, and answer a single question against a secured
gallery:

> **Does this person already exist in the database?**

It performs two kinds of matching:

- **Fingerprint matching** — extract features (e.g. minutiae) from a fingerprint image
  and search for a match.
- **Facial matching** — extract a facial feature embedding from a photo and search for a
  match.

A request returns **`true`** when a confident match is found above a configurable
threshold, along with the matched record and a similarity score; otherwise **`false`**.

## How it works

```
                 ┌────────────────────────────────────────────────────┐
 Upload image    │                      Indexed (Django)              │
 ─────────────▶  │                                                    │
                 │   ┌──────────────┐      ┌───────────────────────┐  │
                 │   │ Ingest /     │      │ Feature extraction    │  │
                 │   │ validation   │ ───▶ │  • Fingerprint        │  │
                 │   │ (DRF)        │      │  • Facial embedding   │  │
                 │   └──────────────┘      └───────────┬───────────┘  │
                 │                                      │              │
                 │   ┌──────────────┐      ┌───────────▼───────────┐  │
   true / false  │   │ OpenClaw     │      │ Vector + index search │  │
 ◀───────────────│   │ AI agent     │ ◀──▶ │ PostgreSQL + pgvector │  │
   + score       │   │ orchestration│      └───────────────────────┘  │
                 │   └──────────────┘                                 │
                 └────────────────────────────────────────────────────┘
```

### The role of OpenClaw

[OpenClaw](https://openclaw.ai/) is an open-source, locally-running AI agent
(multi-backend: Anthropic Claude, OpenAI, or local models). In Indexed, OpenClaw is the
**AI orchestration / automation layer** — it drives multi-step workflows, triage, and
operator assistance around the pipeline. It does **not** perform biometric matching
itself.

The actual biometric matching is done by **custom feature extraction** plus vector
similarity search in PostgreSQL. This separation keeps the trusted matching path
deterministic and auditable, while the AI agent handles orchestration and tooling.

## Tech stack

| Layer            | Choice                                                       |
| ---------------- | ------------------------------------------------------------ |
| Language         | Python 3.12                                                  |
| Web framework    | Django + Django REST Framework                               |
| Database         | PostgreSQL 16 with [`pgvector`](https://github.com/pgvector/pgvector) for embedding search |
| AI orchestration | [OpenClaw](https://openclaw.ai/)                             |
| Async tasks      | Celery + Redis (extraction & search run off the request path)|
| Storage          | Pluggable object storage for uploaded images                 |

## Features

- 📤 **Image ingestion** with validation, format/quality checks, and virus scanning hooks.
- 🔍 **Fingerprint feature extraction** and matching.
- 🙂 **Facial feature embedding** and matching.
- ⚡ **Fast similarity search** over millions of records via `pgvector` indexes.
- ✅ **Boolean exists-check API** returning `true`/`false` plus the best match and score.
- 🔐 **Secured by default** — authn/authz, encryption, and audit logging on every query.
- 🤖 **AI-assisted workflows** via OpenClaw for triage and operator tooling.

## API (draft)

> The API surface is still being designed — endpoints below are indicative.

### Search for a match

```http
POST /api/v1/search/
Content-Type: multipart/form-data
Authorization: Bearer <token>

modality=fingerprint          # or "face"
image=@/path/to/probe.png
threshold=0.85                # optional, overrides the configured default
```

**Response**

```json
{
  "exists": true,
  "modality": "fingerprint",
  "match": {
    "subject_id": "0f3c…",
    "score": 0.93,
    "threshold": 0.85
  },
  "request_id": "req_01HZ…"
}
```

When no record clears the threshold:

```json
{ "exists": false, "modality": "face", "match": null, "request_id": "req_01HZ…" }
```

## Getting started

### Prerequisites

- Python 3.12
- PostgreSQL 16 with the `pgvector` extension available
- Redis (for Celery)
- [Pipenv](https://pipenv.pypa.io/) (this repo uses a `Pipfile`)

### Setup

```bash
# 1. Clone
git clone https://github.com/<org>/indexed.git
cd indexed

# 2. Install dependencies
pipenv install --dev
pipenv shell

# 3. Configure environment (never commit real secrets)
cp .env.example .env
#   set DATABASE_URL, REDIS_URL, SECRET_KEY, OPENCLAW_*, storage creds, etc.

# 4. Enable pgvector and run migrations
#   (in psql, on the target database)
#   CREATE EXTENSION IF NOT EXISTS vector;
python manage.py migrate

# 5. Create an admin user
python manage.py createsuperuser

# 6. Run
python manage.py runserver
celery -A core worker -l info        # in a second shell
```

## Configuration

All configuration is read from the environment — **no secrets, hosts, or paths are
hardcoded**. Key settings:

| Variable            | Description                                          |
| ------------------- | ---------------------------------------------------- |
| `DATABASE_URL`      | PostgreSQL connection string                         |
| `REDIS_URL`         | Redis connection string for Celery                   |
| `SECRET_KEY`        | Django secret key                                    |
| `MATCH_THRESHOLD`   | Default similarity threshold for a positive match    |
| `OPENCLAW_*`        | OpenClaw agent connection / backend settings         |
| `STORAGE_*`         | Object-storage credentials for uploaded images       |

## Security & Compliance

Because Indexed handles biometric data, security is a first-class requirement, not an
add-on:

- **Lawful basis & authorization** — only operate within an authorized agency mandate.
- **Access control** — authenticated, role-based access on every endpoint; least privilege.
- **Encryption** — TLS in transit; encryption at rest for images, templates, and embeddings.
- **Audit logging** — every search and read is logged with actor, purpose, and timestamp.
- **Data minimization & retention** — store only what's needed; enforce retention/deletion.
- **Template protection** — prefer storing irreversible feature templates over raw images
  where the use case allows.
- **No silent failures** — errors are surfaced and logged, never swallowed.

> Responsible-use notice: this project must not be used for unlawful surveillance or any
> purpose lacking a valid legal basis and the affected individuals' rights.

## Project layout

The apps are **decoupled** — no app imports another app's Python; cross-app links use
string FKs and `AUTH_USER_MODEL` only.

```
base/        Abstract base models + generic managers (leaf; not an installed app)
agencies/    Agency — the tenant
accounts/    Custom User (AUTH_USER_MODEL) bound to an agency
biometrics/  Subject, BiometricSample, FaceTemplate, FingerprintTemplate (pgvector)
search/      SearchQuery, SearchMatch — the exists-check records
apis/        ALL DRF code: serializers, viewsets, routers, urls (the composition root)
core/        settings/{base,development,production,test}, urls, celery
```

Every REST endpoint lives in the `apis` app and is served under `/api/v1/`
(`POST /api/v1/search/`, plus `agencies`, `subjects`, `samples`).

## Project conventions

Contributors should follow the conventions in [`CLAUDE.md`](./CLAUDE.md): class-based
views, mixins, enums (`TextChoices`), full type hints, decoupled apps, and the
Django/DRF practices documented there.

## Contributing

This is an open-source project — issues and pull requests are welcome. Please:

1. Open an issue to discuss substantial changes first.
2. Follow the conventions in `CLAUDE.md`.
3. Include tests and keep the type checker / linter clean.

## License

This project is released as open source. The intended license is **AGPL-3.0** — see the
[`LICENSE`](./LICENSE) file (to be added). Confirm the final license before first release.

## Acknowledgements

- [OpenClaw](https://openclaw.ai/) by Peter Steinberger — the AI agent layer.
- [pgvector](https://github.com/pgvector/pgvector) — vector similarity search in PostgreSQL.

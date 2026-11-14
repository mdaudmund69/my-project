# LegalMentor

A legal-workflow application prototype built with Next.js, TypeScript, FastAPI, and PostgreSQL.

## Overview

LegalMentor explores a unified workspace for legal case management, client records, documents, appointments, and a legal-assistant interface. This public repository contains a frontend demonstration and a separate FastAPI backend scaffold.

## What is included

- Next.js App Router interface for dashboards, cases, clients, documents, calendars, and related workflows.
- Demo authentication and in-memory mock data in the frontend.
- A chat interface with simulated replies.
- FastAPI routes for registration, login, cases, users, and dashboard statistics.
- SQLAlchemy models for users, cases, documents, activities, and appointments.

## Implementation status

The frontend currently uses mock data rather than a complete backend integration. The public source does **not** include a BERT/LangChain/ChromaDB retrieval pipeline, a legal-document corpus, or reproducible retrieval/latency benchmarks. Those capabilities should not be inferred from the chat interface.

## Repository structure

| Path | Purpose |
| --- | --- |
| `app/` | Next.js routes and pages |
| `components/` | UI components |
| `contexts/auth-context.tsx` | Demo authentication state |
| `lib/data-service.ts` | Mock data and service functions |
| `backend/main.py` | FastAPI routes and database models |
| `backend/database/init.sql` | Database initialization SQL |

## Run the frontend

Requires Node.js and npm.

```bash
npm install
npm run dev
```

Open http://localhost:3000. This runs the demonstration UI; it does not establish a production authentication or RAG service.

## Backend development

The backend expects a PostgreSQL connection through `DATABASE_URL`, and creates tables when imported. Review `backend/main.py` before running it against an existing database.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

There is a dependency mismatch to resolve before startup: `main.py` imports `jwt`, but the requirements list `python-jose` rather than PyJWT. After addressing dependencies and configuring a development database, the intended entry point is:

```bash
uvicorn backend.main:app --reload
```

The intended interactive API documentation is http://localhost:8000/docs.

## Known limitations and next steps

- Replace mock frontend services with API integration.
- Replace the development JWT signing key, add token expiration, and enforce authentication and authorization on protected routes.
- Move login credentials out of URL query parameters into a suitable request body/authentication flow.
- Implement and evaluate retrieval independently before making RAG quality or performance claims.
- Add automated API tests and document the supported runtime versions.

This is a development prototype, not a production service or a source of legal advice. Setup instructions are derived from the source and have not been verified by running the complete application.

## Development provenance

The frontend was scaffolded with v0 and uses React, Tailwind CSS, and Radix UI components. The repository previously contained deployment-sync boilerplate; this document describes the checked-in implementation.

# CollabDocs — Real-Time Distributed Collaborative Document Editor

A local-first, real-time collaborative rich-text editor built with **Python (FastAPI)**, **CRDTs (`pycrdt` / Yjs)**, **WebSockets**, **PostgreSQL**, **Redis**, and **Vanilla JS + TipTap**.

## Core Architecture
- **Control Plane (REST):** FastAPI + Async SQLAlchemy 2.0 + PostgreSQL + JWT Auth + RBAC (`owner`, `editor`, `viewer`).
- **Data Plane (Real-Time Sync):** Binary Y-CRDT synchronization over WebSockets (`pycrdt.websocket` <-> browser `Y.Doc`) with append-only update logs and snapshot compaction.
- **Local-First Offline Support:** Browser IndexedDB (`y-indexeddb`) with automatic state-vector resynchronization on reconnect.
- **Horizontal Scaling:** Cross-instance room and awareness synchronization via Redis Pub/Sub.

## Repository Structure
- `backend/` — FastAPI application, CRDT persistence adapters, Alembic migrations, Pytest suite.
- `frontend/` — Vanilla HTML/CSS/JS + Vite + TipTap + Yjs client.
- `docs/` — Architecture decisions, ER diagrams, and wire-protocol specifications.
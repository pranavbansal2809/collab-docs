# System Architecture & Distributed Design Decisions

## Separation of Planes
1. **Control Plane (Strong Consistency):** User accounts, authentication, document metadata, and access control lists live in PostgreSQL with ACID transactions.
2. **Collaboration Plane (Strong Eventual Consistency):** Concurrent rich-text edits are modeled as YATA sequence CRDT operations (`pycrdt` on Python server, `Yjs` in browser). Updates commute, associate, and apply idempotently without distributed locks.

## Persistence Strategy (WAL + Snapshot Compaction)
- Incremental binary CRDT deltas append to `document_updates`.
- Periodic compaction merges deltas into `document_snapshots` using a monotonic `last_update_id` high-water mark so cold rooms hydrate in O(1) snapshot + O(tail) updates.
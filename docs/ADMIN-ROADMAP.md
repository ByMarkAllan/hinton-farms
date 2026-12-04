# Hinton Farms administration roadmap

Status: planned, not authorized for implementation. Reservations deferred. Existing Supabase project only; preserve website URLs and inquiry records.

| ID | Scope | Acceptance |
|---|---|---|
| HF-ADMIN-01 | Supabase authentication | Unauthenticated access denied; secure sessions and sign-out |
| HF-ADMIN-02 | Roles | Server-side authorization and RLS; non-admin denied |
| HF-ADMIN-03 | Inquiry inbox | Search, filter, paginate persisted inquiries |
| HF-ADMIN-04 | Workflow | Status, notes and follow-up history |
| HF-ADMIN-05 | Email history | Delivery events and authorized idempotent retries |
| HF-ADMIN-06 | Analytics | Aggregate first-party metrics without PII |
| HF-ADMIN-07 | Media | Authorized uploads, alt text and asset validation |
| HF-ADMIN-08 | Journal CMS | Draft, preview and explicit publication |
| HF-ADMIN-09 | Content | Versioned edits with preview and rollback |
| HF-ADMIN-10 | SEO | Metadata, canonical and sitemap validation |
| HF-ADMIN-11 | Newsletter | Explicit consent and unsubscribe |
| HF-ADMIN-12 | Partners | Private records and approved public listings |
| HF-ADMIN-13 | Events | Draft and published events, no reservations |
| HF-ADMIN-14 | Grant impact | Aggregate education, community and partnership outcomes |
| HF-ADMIN-15 | Audit/export | Authorized exports, redaction and audit history |

Sequence: 01–05 security and inbox; 06–10 publishing; 11–15 engagement and reporting. Audit requirements apply throughout. Separate acceptance and production approval gates.

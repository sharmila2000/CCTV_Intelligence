# CCTV Intelligence – Sprint Plan and User Stories

Companion document: [project-analysis.md](./project-analysis.md) (feasibility,
architecture, improvements).

## Conventions

- **Sprint length:** 2 weeks. **14 sprints (S0–S13) ≈ 28 weeks.**
- **Team assumption:** ML/Edge (ML), Backend (BE), Android (AND),
  Full-stack/DevOps (OPS), QA/PM (QA). Velocity ≈ 40–50 points/sprint.
- **Story points:** Fibonacci (1, 2, 3, 5, 8, 13).
- **Priority:** P0 = MVP must-have, P1 = production must-have, P2 = nice-to-have.
- **Product scope:** we do **not** install a CCTV system. We add an AI
  assistant (Raspberry Pi "AI box" + cloud + Android app) to the shop's
  **existing** CCTV (DVR/NVR/IP cameras via RTSP/ONVIF, read-only).
- **Personas:**
  - *Owner* – owner of a single shop and the **only app user**. Receives
    alerts, watches live view, uses the chatbot, enrolls employees.
  - *Installer* – our technician who connects the AI box to the shop's
    existing DVR/NVR and configures cameras/zones (uses an internal setup
    tool, not the owner app).
  - *Employee* – shop staff member who consents to face enrollment (does not
    use the app).
  - *Platform Admin* – our internal operations team.

### Definition of Done (all stories)

Code reviewed; unit/integration tests pass in CI; no secrets in code;
documentation updated; feature flag or config where applicable; accuracy
stories also pass their gate on the labelled evaluation set.

## Epics

| ID | Epic | Sprints |
|---|---|---|
| E1 | Edge platform & hardware (Pi 5 + Hailo) | S0–S2, S12 |
| E2 | Vision pipeline – detection, tracking, counting, visits | S1–S2 |
| E3 | Employee identification & attendance | S4 |
| E4 | Zone analytics – waiting, restricted, unattended | S5–S6 |
| E5 | Cloud backend, multi-tenancy & event ingestion | S3, S9 |
| E6 | Live video streaming | S8 |
| E7 | Android application | S7–S8, S10 |
| E8 | Alerts & notifications | S6–S7 |
| E9 | Analytics chatbot (agent + RAG) | S10–S11 |
| E10 | Security, privacy & compliance | S3, S11–S12 |
| E11 | DevOps, monitoring & OTA | S0, S12 |
| E12 | Evaluation, pilot & launch | S0, S12–S13 |

---

## Sprint 0 – Foundations

**Goal:** team, repo, CI and hardware decisions are ready; evaluation data plan exists.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-001 | As a developer, I want a monorepo (`edge/`, `backend/`, `android/`, `infra/`, `docs/`) with Git and branching rules so that the team works consistently. | Existing `person_counting` and `face_recognition_backend` moved under `edge/`; README per module; PR template; `.gitignore` excludes data/models/secrets. | 3 | P0 | OPS |
| US-002 | As a developer, I want CI that runs lint, type-check and tests on every PR so that regressions are caught early. | GitHub Actions for Python (ruff, mypy, pytest) and Android (ktlint, unit tests); badge in README. | 5 | P0 | OPS |
| US-003 | As an ML engineer, I want to benchmark the current pipeline on Pi 5 CPU vs Pi 5 + Hailo-8L/8 so that we choose production hardware with data. | Report: FPS, CPU, RAM, temperature for 1/2/4 cameras at 720p; decision recorded in `docs/adr/`. | 5 | P0 | ML |
| US-004 | As a PM, I want a labelled-footage collection plan (with written permission) for restaurant, paint shop and supermarket so that accuracy can be measured. | Consent template; labelling guide (entries, exits, visits, wait, staff, intrusions); ≥ 3 sites shortlisted. | 3 | P0 | QA |
| US-005 | As an Installer, I want a pre-installation checklist for the shop's existing CCTV (DVR brand/model, RTSP/ONVIF support, camera views from snapshots) so that I know which features each camera can support before installing the AI box. | Checklist covers RTSP/sub-stream availability, door visibility, camera height/angle, lighting, network; output = per-camera feature-support table shown to the owner. | 2 | P1 | QA |
| US-006 | As a developer, I want Architecture Decision Records for model licences (YOLOX Apache-2.0 vs Ultralytics AGPL), LLM provider and streaming approach. | Three ADRs merged. | 2 | P0 | ML |

## Sprint 1 – Edge inference on Raspberry Pi

**Goal:** the existing detection/tracking/ReID pipeline runs in real time on Pi 5 + Hailo with RTSP cameras.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-010 | As an Installer, I want the edge software installed as a systemd service on Pi OS 64-bit so that it starts automatically after power loss. | One-line installer; service auto-restarts; logs in journald; survives reboot test ×10. | 5 | P0 | OPS |
| US-011 | As an ML engineer, I want the person detector compiled to Hailo HEF with an ONNX fallback so that detection runs ≥ 15 FPS per camera for 2 cameras. | Same detection mAP (±2 %) as ONNX on eval clips; benchmark recorded. | 8 | P0 | ML |
| US-012 | As an Installer, I want to connect the AI box to the shop's existing DVR/NVR channels (RTSP sub-stream URL, camera_id, purpose: door/billing/inside/restricted) using a read-only DVR user so that one Pi serves several existing cameras without changing the CCTV setup. | YAML config; credentials from secret file/env with 0600 perms; ONVIF discovery where supported; per-camera worker process; one camera failing does not stop others; DVR recording unaffected. | 5 | P0 | ML |
| US-013 | As an ML engineer, I want hardware-accelerated RTSP decoding with automatic reconnect so that streams survive DVR glitches. | Reconnect with back-off; `camera_offline` event after 30 s without frames. | 5 | P0 | ML |
| US-014 | As a developer, I want the pipeline refactored into modules (ingest, detect, track, reid, rules, sink) with interfaces so that features can be added independently. | Existing tests pass; new module tests; no behaviour change on recorded clip. | 8 | P0 | ML |
| US-015 | As a QA, I want a replay harness that runs the pipeline on recorded videos and outputs metrics so that accuracy is tested offline. | CLI `evaluate --clip --labels`; outputs count error, IDF1, dwell MAE; used in CI nightly. | 8 | P0 | QA |

## Sprint 2 – Production counting, visits and event outbox

**Goal:** features 1–3 (counting, entry/exit, time in shop) meet accuracy gates and emit durable events.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-020 | As an Owner, I want accurate entry and exit counts per hour so that I know my real footfall. | Count error ≤ 5 %/hour on eval set; groups of 2–3 counted separately in ≥ 90 % of cases. | 8 | P0 | ML |
| US-021 | As an Owner, I want each customer visit's total time in shop so that I understand dwell behaviour. | Visit = entry→exit via ReID; dwell MAE ≤ 15 %; unresolved visits closed at store closing with `status=unresolved`. | 8 | P0 | ML |
| US-022 | As an Owner, I want live occupancy ("people inside now") so that I can manage crowding. | Occupancy = entries − exits, never negative, reset/reconciled at opening time and by periodic in-view count. | 3 | P0 | ML |
| US-023 | As an Owner, I want re-entries of the same person within a configurable window counted so that footfall isn't inflated. | `reentry_count` on visit; unique-visitor estimate per day labelled "estimated". | 5 | P1 | ML |
| US-024 | As a developer, I want a versioned event schema (JSON Schema) for entry, exit, visit_closed, zone, alert and health events so that edge and cloud agree. | Schema in repo; validated on edge before publish and in backend on ingest; includes `model_version`, `confidence`. | 3 | P0 | BE |
| US-025 | As an Owner, I want no data lost when internet is down so that reports stay complete. | SQLite outbox with idempotent event IDs; 72 h buffer; replay in order after reconnect; tested by cutting network for 2 h. | 5 | P0 | ML |
| US-026 | As an Owner, I want one best-quality thumbnail per visit so that I can verify events. | Highest-quality crop chosen; customer faces blurred by default; stored locally until uploaded; JPEG ≤ 50 KB. | 5 | P1 | ML |
| US-027 | As an Owner with two or more cameras viewing my shop from different angles, I want each person counted only once so that footfall is not doubled. | Only cameras tagged `door` create entries/exits/visits; other cameras only enrich existing visits; double-count rate ≤ 2 % on a two-camera eval clip. | 5 | P0 | ML |

## Sprint 3 – Cloud backend core, multi-tenancy and device provisioning

**Goal:** events flow securely from the AI box to the cloud, with each shop's data isolated.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-030 | As a Platform Admin, I want shops, AI boxes, cameras and owner accounts modelled in PostgreSQL so that many independent shop owners use one platform safely. | Alembic migrations; exactly one owner account per shop; every query scoped to the owner's shop; tests prove no cross-shop access. | 8 | P0 | BE |
| US-031 | As an Owner, I want to sign up / log in with phone OTP so that only I can access my shop's data. | JWT access + refresh tokens; OTP rate-limited; password-less. | 5 | P0 | BE |
| US-032 | As an Owner, I want to move my account to a new phone and sign out lost phones so that my shop stays secure. | One active owner account per shop; device sessions list with remote sign-out; new-device login requires OTP; audit log entry. | 3 | P0 | BE |
| US-033 | As an Installer, I want to provision a new Pi by scanning a QR code so that the device is securely bound to a store. | One-time pairing token; device gets mTLS client certificate; revocable from admin. | 8 | P0 | BE |
| US-034 | As a developer, I want an ingestion service (MQTT or HTTPS batch) that validates and stores events in TimescaleDB so that analytics are queryable. | Idempotent on event_id; ≥ 500 events/s on test env; dead-letter queue for invalid events. | 8 | P0 | BE |
| US-035 | As a Platform Admin, I want thumbnails uploaded to S3-compatible storage with lifecycle retention so that images don't accumulate. | Presigned upload; default 14-day retention configurable per store; encrypted at rest. | 3 | P1 | BE |
| US-036 | As a Platform Admin, I want device heartbeats (CPU, temp, FPS per camera, disk, version) so that I can see fleet health. | Heartbeat every 60 s; device marked offline after 3 missed; stored for 30 days. | 3 | P0 | BE |

## Sprint 4 – Employee identification and attendance

**Goal:** distinguish employees from customers; record employee entry/exit time (feature 6).

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-040 | As an Employee, I want to give or refuse explicit consent before face enrollment so that my biometric data is used only with permission. | Consent screen + stored timestamp/version; refusal falls back to uniform-only; withdrawal deletes template within 24 h. | 3 | P0 | BE |
| US-041 | As an Owner, I want to enroll employees (name, role, 5–10 guided photos) from the app so that the system recognises staff. | Quality checks (blur, pose, size); templates encrypted; raw photos not retained by default; sync to store's edge device. | 8 | P0 | AND/BE |
| US-042 | As an ML engineer, I want a per-store uniform classifier trained from onboarding crops so that staff are identified without faces. | Onboarding mode collects labelled crops; classifier accuracy ≥ 92 % on held-out clip; model deployed to edge. | 8 | P0 | ML |
| US-043 | As an ML engineer, I want role fusion (face + uniform + staff-zone behaviour) with confidence so that each track has `role` ∈ {employee, customer, unknown}. | Role accuracy ≥ 92 %; low confidence stays `unknown`; role propagates via ReID. | 8 | P0 | ML |
| US-044 | As an Owner, I want each employee's first-in and last-out time per day so that I track attendance and punctuality. | Attendance table per day; late-arrival flag vs configured shift; editable correction with audit log. | 5 | P0 | BE |
| US-045 | As an Owner, I want employees excluded from customer footfall so that customer counts are correct. | Customer counts exclude `employee`; `unknown` shown separately. | 3 | P0 | ML |

## Sprint 5 – Zones, waiting duration and restricted areas

**Goal:** features 4 (waiting) and 7 (restricted area).

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-050 | As an Installer, I want a web zone editor on a camera snapshot (door line, queue, service, restricted, staff-only, privacy mask) so that each shop is configured visually. | Draw/edit polygons & lines; versioned config pushed to edge; preview overlay. | 8 | P0 | OPS |
| US-051 | As an Installer, I want 4-point floor calibration (homography) per camera so that distances are in metres. | Calibration UI; reprojection error shown; used by proximity rules. | 5 | P1 | ML |
| US-052 | As an Owner, I want each customer's waiting duration in queue/waiting zones until service starts so that I can reduce waiting. | Wait start = enter waiting zone; end = staff within radius / move to service zone / exit; MAE ≤ 60 s or 20 %. | 8 | P0 | ML |
| US-053 | As an Owner, I want to configure business-specific wait definitions (restaurant: seated-to-served; paint shop: counter; supermarket: billing queue) so that metrics match my business. | Templates per business type; editable thresholds. | 5 | P1 | BE |
| US-054 | As an Owner, I want an alert when a customer or unauthorised person enters a restricted area (stock room, cash counter, kitchen) so that I prevent theft or safety issues. | Intrusion after ≥ 1 s inside zone; role & schedule rules; snapshot attached; precision/recall ≥ 95 %. | 8 | P0 | ML |
| US-055 | As an Owner, I want privacy-mask zones (e.g. washroom doors, neighbouring street) so that those areas are never analysed or streamed. | Masked pixels blacked out before inference, snapshots and live view. | 3 | P1 | ML |
| US-056 | As an Owner, I want people standing in an area seen by two cameras merged into one person so that waiting, unattended and restricted-area results are not duplicated. | Overlap areas marked in setup tool with one counting-authority camera; detections within ~1 m on the shared floor map at the same time are merged; fallback to second camera when first is blocked. | 5 | P1 | ML |

## Sprint 6 – Unattended customers and alert rules engine

**Goal:** feature 5 (unattended time) and a configurable alert engine.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-060 | As an Owner, I want each customer's unattended time (no staff within configured radius or in same zone) so that I improve service. | `unattended_s` per visit; `first_attended_at`, `attended_by`; event-level precision ≥ 80 % on eval set. | 13 | P0 | ML |
| US-061 | As an Owner, I want alert rules (waiting > X min, unattended > X min, occupancy > N, queue length > N, after-hours presence) so that I act in time. | Rules CRUD API; per-store thresholds; evaluated within 5 s of trigger event. | 8 | P0 | BE |
| US-062 | As an Owner, I want alert de-duplication, cool-down and quiet hours so that I'm not spammed. | Same rule+person not re-alerted within cool-down; quiet hours respected except critical. | 5 | P0 | BE |
| US-063 | As an Owner, I want camera offline / tamper (covered, moved, blurred) alerts so that monitoring is never silently broken. | Tamper detection via frame-similarity & sharpness vs reference; alert within 2 min. | 5 | P1 | ML |
| US-064 | As a QA, I want regression tests for all rules with synthetic event streams so that rule changes are safe. | ≥ 30 test scenarios; CI green. | 3 | P0 | QA |

## Sprint 7 – Android app v1: login, dashboard, notifications

**Goal:** the shop owner receives notifications and sees today's numbers.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-070 | As an Owner, I want to log in with OTP and land directly on my shop so that the app is simple. | Kotlin + Compose, MVVM, Hilt; secure token storage (EncryptedSharedPreferences/Keystore); biometric app lock optional; no store selection needed. | 5 | P0 | AND |
| US-071 | As an Owner, I want a home dashboard (customers today, inside now, avg wait, avg dwell, staff present, open alerts) so that I understand the shop at a glance. | Auto-refresh ≤ 30 s; skeleton loaders; offline shows last cached data with timestamp. | 8 | P0 | AND |
| US-072 | As an Owner, I want push notifications with snapshot and deep link so that I can react immediately. | FCM; notification channels (critical / operational / reports); tap opens alert detail. | 5 | P0 | AND/BE |
| US-073 | As an Owner, I want an alerts inbox to view, acknowledge and resolve alerts so that I keep track of what I have handled. | Filters by type/date; ack/resolve recorded with time. | 5 | P0 | AND |
| US-074 | As an Owner, I want to manage alert settings from the app so that I tune what I receive. | UI for rules from US-061; changes reflected within 1 min on edge/cloud. | 5 | P1 | AND |
| US-075 | As an Owner, I want a "My cameras" screen showing each existing CCTV camera, its purpose and AI status (online/offline/features supported) so that I know the AI assistant is working. | Status updates within 2 min; shows which features each camera supports. | 3 | P1 | AND |

## Sprint 8 – Live feed

**Goal:** low-latency, secure live view in the app.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-080 | As an Installer, I want MediaMTX on the Pi to re-publish the existing cameras' streams so that live view doesn't add load to the shop's DVR/NVR. | Sub-stream re-published; on-demand only; CPU impact measured; DVR sees only one connection per camera (from the AI box). | 5 | P0 | OPS |
| US-081 | As an Owner, I want to watch live camera feeds from anywhere without port-forwarding so that setup is simple and safe. | Outbound tunnel/relay + TURN; WebRTC latency ≤ 1 s typical; HLS fallback; time-limited signed stream tokens. | 13 | P0 | OPS/BE |
| US-082 | As an Owner, I want a camera grid and full-screen player with live counts overlay so that I see activity and numbers together. | Grid of 1/4 cameras; tap to full screen; overlay shows occupancy; start time ≤ 3 s p95 on 4G. | 8 | P0 | AND |
| US-083 | As an Owner, I want optional AI boxes (role colour, wait timer) on live view so that I spot waiting customers. | Metadata channel at ~5 Hz rendered on phone; toggle on/off. | 5 | P2 | AND/ML |
| US-084 | As an Owner, I want every live-view session logged so that access is auditable. | Audit log: user, camera, start/end time. | 2 | P1 | BE |
| US-085 | As an Owner, I want a bandwidth-saver mode so that mobile data usage is controlled. | Low/High quality toggle; auto stop after 5 min idle. | 3 | P1 | AND |

## Sprint 9 – Analytics aggregation and reports

**Goal:** reliable, fast business metrics – the foundation of the chatbot.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-090 | As a developer, I want hourly and daily aggregates (entries, unique visitors est., avg/median dwell, wait, unattended, max occupancy, staff hours, alerts) so that queries are fast. | TimescaleDB continuous aggregates; store timezone respected; late events recompute affected buckets. | 8 | P0 | BE |
| US-091 | As an Owner, I want peak-hour and day-of-week analysis so that I schedule staff better. | API + chart: footfall heat-grid (day × hour); top 3 peak hours. | 5 | P0 | BE/AND |
| US-092 | As an Owner, I want trend comparisons (today vs yesterday, this week vs last week) so that I see growth. | % change with arrows; handles missing data. | 5 | P0 | AND |
| US-093 | As an Owner, I want a daily closing summary push and weekly PDF/email report so that I get insights without opening the app. | Sent at store close + 30 min; weekly on Monday 9 am. | 5 | P1 | BE |
| US-094 | As an Owner, I want a floor heatmap (coloured map of where customers spend the most time) so that I optimise shelf/table layout. | Uses homography; per-day/week image over camera snapshot; privacy-safe (totals only, no individuals). | 5 | P2 | ML |
| US-095 | As an Owner, I want to upload/connect POS bill counts so that I see conversion rate (bills ÷ footfall). | CSV upload + API webhook; conversion shown per hour/day. | 5 | P2 | BE |

## Sprint 10 – Chatbot v1: analytics agent with tool calling

**Goal:** accurate answers to numeric business questions.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-100 | As a developer, I want whitelisted, shop-scoped analytics tools (`get_footfall`, `get_peak_hours`, `get_wait_stats`, `get_dwell_stats`, `get_staff_attendance`, `get_alerts`, `get_restricted_events`, `compare_periods`) so that the LLM never writes raw SQL. | Typed schemas; store_id injected from auth (not LLM); unit tests per tool. | 8 | P0 | BE |
| US-101 | As an Owner, I want to ask "How many customers came yesterday?" and get the exact number with the date range used so that I trust the answer. | Agent resolves relative dates in store timezone; answer cites period & source metric; numbers equal dashboard values. | 8 | P0 | BE |
| US-102 | As an Owner, I want a chat screen in the app with suggested questions, streaming responses and simple charts so that it's easy to use. | Streaming (SSE); suggestion chips; inline bar chart for time-series answers; chat history per user. | 8 | P0 | AND |
| US-103 | As a QA, I want a golden set of ≥ 150 questions with expected answers so that chatbot accuracy is measured on every change. | Numeric correctness ≥ 98 %; evaluation in CI; failures block release. | 5 | P0 | QA |
| US-104 | As an Owner, I want to ask in English, Tamil or Hindi so that I can use my preferred language. | Language detected and answered in same language; golden subset per language. | 3 | P1 | BE |
| US-105 | As a Platform Admin, I want LLM cost/latency limits per shop so that usage stays profitable. | Rate limits, token budget per plan, p95 latency ≤ 6 s. | 3 | P1 | BE |

## Sprint 11 – Chatbot v2: summaries RAG, evidence, guardrails; privacy features

**Goal:** narrative business summaries and safe evidence retrieval.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-110 | As an Owner, I want "Summarise yesterday's business" to return a concise narrative (footfall, peaks, waits, staff, incidents, comparison) so that I get insights quickly. | Nightly LLM-generated daily summary from aggregates; stored + embedded (pgvector); answers combine retrieval + live tools. | 8 | P0 | BE |
| US-111 | As an Owner, I want to ask "Who entered the stock room after 3 pm?" and see event list with thumbnails so that I can verify incidents. | Tool returns events + short-lived signed thumbnail URLs; owner-only access; images never sent to LLM. | 5 | P1 | BE/AND |
| US-112 | As a Platform Admin, I want guardrails (off-topic refusal, prompt-injection defence, no PII/biometrics disclosure, no cross-store data) so that the chatbot is safe. | Red-team test set ≥ 50 prompts passes; system prompt + tool-level authorization. | 5 | P0 | BE |
| US-113 | As an Owner, I want insight suggestions ("Saturday 6–8 pm waits are 2× average – add one staff") so that the chatbot is proactive. | Rule-based + LLM explanation; shown in daily summary. | 5 | P2 | BE |
| US-114 | As an Owner, I want configurable data retention (events, thumbnails, chat history) so that I comply with privacy law. | Per-store settings; scheduled purge job; purge verified by test. | 5 | P0 | BE |
| US-115 | As a data principal (employee), I want my data exported or deleted on request so that my rights are respected. | Admin workflow for access/erasure; completion logged. | 3 | P1 | BE |

## Sprint 12 – Hardening: security, OTA, monitoring, accuracy validation

**Goal:** production readiness.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-120 | As a Platform Admin, I want signed over-the-air updates for edge software and models with staged rollout and rollback so that fleets update safely. | Signature verified; canary 10 % → 100 %; auto-rollback on failed health check. | 8 | P0 | OPS |
| US-121 | As a Platform Admin, I want monitoring dashboards and alerting (Prometheus/Grafana/Loki/Sentry) for backend and devices so that issues are found before customers report them. | SLO dashboards; on-call alerts for ingestion lag, device offline %, API errors. | 5 | P0 | OPS |
| US-122 | As a Security lead, I want a security review (OWASP ASVS/MASVS, dependency scan, pen test, disk encryption on Pi) so that the product is safe to sell. | No open high/critical findings; SBOM generated. | 8 | P0 | OPS |
| US-123 | As a QA, I want a full accuracy validation report per business type against §8 gates so that we know the product meets claims. | Report in `docs/`; any failing gate has mitigation or scope note. | 8 | P0 | QA/ML |
| US-124 | As a Platform Admin, I want load tests (1,000 stores simulated) so that the backend scales. | Ingestion and API p95 within SLO; autoscaling verified. | 5 | P1 | OPS |
| US-125 | As a Platform Admin, I want backups and disaster recovery for PostgreSQL and object storage so that data isn't lost. | Daily backups, PITR; restore drill documented (RPO ≤ 15 min, RTO ≤ 4 h). | 3 | P0 | OPS |

## Sprint 13 – Pilot and launch

**Goal:** real shops use the product; launch-ready.

| ID | User story | Acceptance criteria | Pts | Pri | Owner |
|---|---|---|---|---|---|
| US-130 | As an Installer, I want an installation runbook and AI box kit (Pi, Hailo, case, power, SSD, network cable, AI-analytics notice sticker) so that a shop's existing CCTV is AI-enabled within 1 hour without changing the CCTV system. | Runbook tested by someone outside the dev team; DVR recording verified unaffected after install. | 3 | P0 | OPS |
| US-131 | As a PM, I want a 2-week pilot in 3 shops (restaurant, paint shop, supermarket) with feedback collection so that we validate real value. | Daily metrics review; ≥ 20 feedback items triaged; NPS survey. | 8 | P0 | QA |
| US-132 | As an Owner, I want in-app onboarding and help (what metrics mean, how accurate they are) so that I understand the numbers. | Onboarding tour; help articles also indexed for chatbot RAG. | 3 | P1 | AND |
| US-133 | As a PM, I want the Android app published on Play Store (internal → closed → production track) so that customers can install it. | Privacy policy, data-safety form, app signing, crash-free ≥ 99.5 %. | 5 | P0 | AND |
| US-134 | As a Platform Admin, I want subscription plans and billing so that the product generates revenue. | Monthly plan per shop; payment gateway (e.g. Razorpay); feature gating. | 8 | P1 | BE |
| US-135 | As a team, we want to fix pilot findings and freeze v1.0 so that launch is stable. | All P0 bugs closed; release notes; v1.0 tagged. | 8 | P0 | All |

---

## Backlog (post-v1)

| ID | Story | Pri |
|---|---|---|
| US-200 | Multi-camera ReID across door, aisle and billing cameras with topology/travel-time constraints. | P1 |
| US-201 | Group/party detection (restaurant covers, table turnover time). | P1 |
| US-202 | Compatibility list and adapters for more DVR/NVR brands (ONVIF auto-discovery, Hikvision/Dahua/CP Plus specifics). | P1 |
| US-203 | WhatsApp bot channel for daily summary and chatbot. | P2 |
| US-204 | Shelf/zone engagement analytics and product-interaction detection. | P2 |
| US-205 | Anomaly detection on footfall and after-hours activity. | P2 |
| US-206 | Forecasting footfall and recommended staff roster. | P2 |
| US-207 | iOS app. | P2 |

## Release milestones

| Milestone | After sprint | Contents |
|---|---|---|
| Alpha (internal) | S3 | Pi counting + visits → cloud events |
| Beta 1 | S8 | Employees, zones, alerts, Android dashboard + live view |
| Beta 2 | S11 | Reports + chatbot |
| v1.0 GA | S13 | Hardened, piloted, Play Store release |

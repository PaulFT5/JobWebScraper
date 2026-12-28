# Backend Implementation — JobWebScraper

Living, **dated** description of the backend for the project paper.

**How dates work in this document**
- Every component, technology and design decision has a **Since** date. Superseded ones keep their row with an **Until** date and a pointer to what replaced them. Nothing is deleted, so the evolution can be reconstructed for any date.
- Each section shows **Last changed**. When a section's content is replaced, the old text moves to *§10 Superseded versions*, under the date it stopped being valid.
- Every change is recorded in *§9 Change log* (newest at the bottom) with its date, what changed, what it replaced and why.
- Dates marked † come from the file's first git commit. That is the earliest *verifiable* date: the code may be older, and files moved during the 2026-09-30 reorganisation show the move date. "uncommitted" means the code existed only in the working tree on that date.

---

## 1. Purpose and scope
*Last changed: 2026-10-29 (thesis context, timeline)*

The system collects job advertisements from **bestjobs.eu** (Romania) and enriches each ad with a list of **hard skills** extracted by a Large Language Model. It exposes the data through a REST API consumed by a SvelteKit web client. The planned end goal is matching job requirements against skills extracted from a user's CV.

**Thesis context (since 2026-10-29).** The project is the author's bachelor thesis in Computer Science. The learning focus is the backend matching work: ESCO grounding, embeddings, similarity and set-matching metrics. Routing and web plumbing are low priority. A job-market analyzer is planned as a bonus once the minimal app works.

**Timeline (set 2026-10-29, revise as needed):**
| Milestone | Target | Content |
|---|---|---|
| Minimal slice | ~2026-11-12 | Exact + fuzzy grounding, Chamfer, end-to-end flow (CV upload → click job → score + missing skills); embeddings as stretch (`MATCHING_ROADMAP.md` → *Minimal slice*) |
| Engine mostly done | March 2027 | Cache DB, embeddings, graph + subsumption, seniority, all four metrics, eval set, full report |
| Bonus | after March *(until 2026-10-30)* | Job-market analyzer |
| Analyzer page | after the minimal slice, November 2026 *(since 2026-10-30)* | Extraction / Matching / Jobs views; design in `MATCHING_ROADMAP.md` → *Analyzer page* |
| Writing | from early, intensive after March | Based on this document |

## 2. Technology stack
*Last changed: 2026-12-28 (T6, T10, T11b, T12 status synced with the code) · before: 2026-11-16 (T11b/T12 notes: grounding moves to GitHub Actions) · before: 2026-10-29 (T2 kept, T10/T12 in progress, T11 replaced by T11b)*

| ID | Layer | Technology | Since | Until | Status | Rationale / notes |
|---|---|---|---|---|---|---|
| T1 | Language | Python 3.11 (CI) | 2026-09-06† | — | current | Version pinned in both workflows |
| T2 | Web API | FastAPI + Uvicorn, Pydantic schemas | 2026-10-22 (uncommitted) | — | current — ~~expected to change week of 2026-10-26~~ → **kept 2026-10-29** for the minimal slice; reconsidered after March 2027, if at all | Initial choice; it already works and routing is low priority for the thesis |
| T3 | Storage | SQLite single file `data/jobs/JobsDatabase.sqlite` | ≤2026-09-06† | — | current | Zero-ops; versioned in git so the CI runs can persist it |
| T4 | Scraping | `requests` + BeautifulSoup, bestjobs JSON proxy API | ≤2026-07-14† | — | current | JSON API for listings, HTML for detail pages |
| T5 | LLM | Groq API, model `openai/gpt-oss-120b` | ≤2026-03-19† | — | current | Model in use at time of writing; earlier model history not tracked |
| T6 | CV parsing | pdfplumber | 2026-03-19† | — | current (prototype) → used by the API since 2026-11-23 (`parse_cv_pdf`) | |
| T7 | Scheduling | GitHub Actions cron | 2026-09-06† | — | current | Free, no server needed |
| T8 | Notifications | SMTP (Gmail) summary e-mails | 2026-09-06† | — | current | |
| T9 | Frontend | SvelteKit + TypeScript | 2026-10-22 (uncommitted) | — | current | Out of this document's scope |
| T10 | Skill taxonomy | ESCO ~~v1.2.x~~ **v1.2.1** (confirmed 2026-10-26), English labels only | 2026-10-22 (decided) | — | planned → in progress 2026-10-26 (loader, index, exact lookup) → in use 2026-11-23 (saved job groundings; the concept hierarchy is not used yet, `esco/graph.py` is empty) | Standard EU taxonomy with aliases and a concept hierarchy; Romanian left out to limit complexity |
| T11 | Embeddings | Local English sentence-transformers model (all-MiniLM-L6-v2 or bge-small-en-v1.5), CPU torch | 2026-10-22 (decided) | 2026-10-26 → T11b | superseded | Free, reproducible, no API key; CPU-only to keep CI installs small |
| T11b | Embeddings | sentence-transformers 6.2.0 + `BAAI/bge-small-en-v1.5` (revision `5c38ec7c…`), CPU torch 2.14.1, from `requirements-matching.txt` | 2026-10-26 (decided; row added 2026-10-29) | — | planned (stretch goal of the minimal slice) → in use 2026-12-27 (grounding step C and cosine cells) | Better short-text similarity than MiniLM at the same 384 dims; installed locally / on the app server only, never in GitHub Actions (grounding happens on click). *(2026-11-16)* Job grounding moves to GitHub Actions (§5.4, G4), exact + fuzzy only; whether embeddings also run there (CPU torch + cached model) or locally is open (§8) *(2026-12-27)* `extract.yml` installs `requirements-matching.txt` and caches the model and the ESCO vectors between runs; prepared on `BE-matching`, not run yet |
| T12 | Fuzzy matching | rapidfuzz 3.14.6 | 2026-10-22 (decided) | — | planned → in progress 2026-10-28 (`backend/matching/grounding.py`) → done 2026-10-29 (`fuzzy_match`, see §9) | Typo/variant matching against ESCO labels. *(2026-11-16, planned)* Also installed alone in `extract.yml` for the job-grounding batch (G4) *(2026-12-27: installed there through `requirements-matching.txt`)* |
| T13 | Assignment | scipy (Hungarian, rectangular) | 2026-10-22 (decided) | — | planned | 1-to-1 skill matching metric |

## 3. Architecture overview
*Last changed: 2026-12-28 (matching engine, services and repositories synced with the code) · before: 2026-10-29 (matching engine partially implemented)*

| Component | Location | Role | Since |
|---|---|---|---|
| Routers | `backend/api/routers/` | HTTP endpoints, query-parameter parsing | 2026-10-22 (uncommitted) |
| Schemas | `backend/api/schemas/` | Pydantic response models | 2026-10-22 (uncommitted) |
| Services | `backend/services/` | Business logic: filters, LLM calls, skill extraction, notifications, matching ~~(WIP, empty)~~ *(since 2026-11-23: `matcher_service`, `skill_grounding_service`; shared LLM reply validation in `llm_output_validator` since 2026-11-11)* | 2026-03-19† (llm), 2026-09-06† (extraction, notifier), 2026-10-22 (filters) |
| Repositories | `backend/database/repositories/` | SQL access split by concern: `jobCardsRepository` (read side, API) and `jobExtractionRepository` (write side, scraper/extraction); *since 2026-11-23* `jobGroundingRepository` (reads and writes the saved job groundings) | split on 2026-10-22 (uncommitted); previously a single `job_repositories.py` |
| Connection | `backend/database/connection.py` | Opens the SQLite DB | 2026-09-30† |
| Scraper | `backend/scraper/bestjobs/` | `runner` orchestrates, `scraper` fetches/parses; `config.json` holds URLs, limits, delays and the filter catalogue | 2026-07-14† (runner), moved 2026-09-30† |
| Utils | `backend/utils/` | URL generation (cartesian product of filters), HTTP helper, data-folder setup | 2026-10-01† (URL generation split out) |
| Matching engine (planned → partially implemented 2026-10-26) | `backend/matching/` | Framework-agnostic package: config, normalization, `esco/` (loader, index, graph), grounding, embeddings, similarity, `metrics/`, report, engine; plus `skill_grounding_service`, `matcher_service` and `skillGroundingRepository` (see §5.4). *(2026-10-29)* Implemented: `config.py` + `config.json`, `normalization.py`, `esco/loader.py`, `esco/index.py` (exact lookup), `match_result_object.py`; in progress: `grounding.py` (fuzzy). Grounding sits at package level since 2026-10-29 (until then planned as `esco/grounding.py`). *(2026-12-28)* Implemented: `config.py`, `normalization.py`, `esco/loader.py`, `esco/index.py`, `grounding.py` (exact → fuzzy → embedding), `embeddings.py`, `cv_grounding.py`, `similarity.py` (same skill, or cosine above the noise threshold), `metrics/chamfer.py`, `report.py` (minimal). The orchestration is in `services/matcher_service.py`; there is no `engine.py`, and the repository is named `jobGroundingRepository`. Not implemented: `esco/graph.py` (empty file), subsumption boost, seniority in the score, the other three metrics, overrides and the acronym list | 2026-10-22 (decided) |

Two independent batch pipelines write the DB; the API only reads it.

## 4. Data model
*Last changed: 2026-12-28 (fingerprint value, snapshot) · before: 2026-11-23 (grounding columns added) · before: 2026-11-16*

A single table, `Jobs`, with primary key `(source, slug)`.

| Column | Meaning | Since |
|---|---|---|
| source | origin site (`bestjobs`) | initial |
| slug | ad identifier on the source site | initial |
| title, company_name | ad metadata | initial |
| salary, est_salary | advertised / estimated salary | initial |
| work_type, worktype_name | bestjobs employment-type ID and display name | initial |
| domain, domain_name | bestjobs domain ID and display name | initial |
| city | city filter used when scraped | initial |
| description | plain-text description built from the detail page (`<p>` and `<li>` items) | initial |
| experience_level | parsed from the detail page | initial |
| required_skills | JSON array; `NULL` = not processed; `["__EXTRACTION_FAILED__"]` = permanent failure | ≤2026-09-06 |
| available | 1 if present in the latest scrape | initial |
| scraped_date | ISO date of first discovery | 2026-10-01† |
| logo | unused | initial |
| grounded_skills | *(planned since 2026-11-16, G3)* JSON list parallel to `required_skills`, one entry per skill: simplified key, status (match / ambiguous / not found), ESCO concept or candidates, method, score; `NULL` = not grounded yet. Written by the grounding batch in `extract.yml`. *(2026-11-23)* Column added (TEXT, by hand in the DB; existing code names its columns, so it is unaffected) | planned 2026-11-16 → added 2026-11-23 |
| grounding_fingerprint | *(planned since 2026-11-16, G3)* hash of the `grounding` config group + ESCO version (later the model revision) used for `grounded_skills`; a mismatch with the current config = stale row, regrounded by the next batch. *(Since 2026-11-23)* Format `<prefix>-<hash>`, e.g. `EF0-ec052223`: prefix = one letter per enabled method (E exact, F fuzzy, M embedding; `0` = off) from `grounding.methods`; hash (8 hex, SHA-256) of ESCO version, `fuzzy_threshold`, `gap_acceptance_min`, `fuzzy_min_length`, plus `embedding_floor`, model name and revision only when embeddings are on. Built by `make_grounding_fingerprint()` in `matching/config.py`, exposed as `get_config()["grounding_fingerprint"]`. Column added 2026-11-23 | planned 2026-11-16 → added 2026-11-23 → 2026-12-27: embeddings switched on, current value `EFM-a3f60883`; the saved rows still carry `EF0-ec052223` until the next batch run |

"initial" = present before change tracking started (2026-10-22).

**Snapshots** (append one row per measurement; don't overwrite):

| Date | Rows | Available | Avg description length |
|---|---|---|---|
| 2026-10-22 | 5,496 | 3,561 | ≈ 3.1k chars |
| 2026-10-22 (after cleanup) | 5,203 | 3,332 | — |
| 2026-11-16 | 6,627 (file 24 MB) | — (2,149 available with extracted skills) | — |
| 2026-12-27 (`master`) | 8,907 (file 45.6 MB) | 4,208 (2,055 with extracted skills, all grounded with `EF0-ec052223`; 2,008 waiting for extraction) | ≈ 3.4k chars |

## 5. Pipelines

### 5.1 Weekly scrape (`scrape.yml`, Mondays 03:00 UTC)
*Last changed: 2026-12-28 (10 cities, backfill limit 50) · before: 2026-12-26 (description selector, backfill, pauses, concurrency; recorded 2026-12-28) · before: 2026-10-22 (availability logic, A2) · workflow since 2026-09-06†*

1. Build every combination of city × domain × work type from `config.json` (since 2026-12-28 on `master`: 10 × 9 × 3 = 270 listing URLs; before: 3 × 9 × 3 = 81).
2. For each listing URL, call the bestjobs JSON API (limit 200, since 2026-09-25†). A failed request or an unusable response (not JSON, no `items` list) is counted as a failed listing and skipped; malformed items are skipped individually. Otherwise unseen slugs are inserted (committed per listing) and all returned slugs are added to an in-memory set of jobs seen in this run.
3. For each **new** slug, fetch the detail HTML page, parse the experience level and description, and store them. Wait 1 s between requests.
4. After the loop, if no listing failed: reset availability, mark the seen set available, and commit **once**. If any listing failed, availability is left unchanged. A crash rolls back only uncommitted work, so availability is never left half-updated.
5. E-mail a summary: new jobs, pages fetched/failed, descriptions missing, listings failed, whether availability was updated, duration.
6. The workflow commits the updated SQLite file to the repository.

*(Since 2026-12-26, on `master`, not merged into `BE-matching` yet)* Changes to the steps above:
- **Description:** found with the selector `.job-description` instead of the exact class string, which no longer matched the site. Text inside an element is joined with spaces, so words no longer stick together.
- **Pause:** the 1 s wait now comes before every detail page, so it also applies after a failed request.
- **Backfill, after step 4:** the detail pages of available jobs without a description are fetched again (up to 50 per run since 2026-12-28, 3,000 on 2026-12-26 for the one-time catch-up; newest first). It also runs when a listing failed. Its numbers are printed in the log, not included in the e-mail.
- **Concurrency:** `scrape.yml` and `extract.yml` share the group `jobs-database`, so they no longer run at the same time and compete for the database file.

Design choice: the scrape is incremental. Detail pages are fetched only for new slugs, and availability is recomputed every run, so expired ads are hidden rather than deleted. Since 2026-10-22, availability is recomputed atomically at the end of a complete run instead of being reset at the start (see §10).

### 5.2 Daily skill extraction (`extract.yml`, 04:00 UTC)
*Last changed: 2026-12-27 (embedding packages and cache in the grounding step), 2026-12-26 (only available jobs); recorded 2026-12-28 · before: 2026-10-22 (failure handling, A4) · workflow since 2026-09-06†*

1. Select up to 90 jobs that have a description and no `required_skills`. *(Since 2026-12-26, on `master`, not merged into `BE-matching` yet: only jobs that are still available.)*
2. For each, send a recruiter-style prompt plus the description to the LLM, expecting `{"required_skills": [...]}` (hard skills only, no soft skills or spoken languages).
3. Validate the JSON shape:
   - malformed JSON, wrong shape or any other error → failure sentinel, committed immediately (not retried)
   - rate limit → stop the run (remaining rows are picked next day)
4. Pause 20 s between calls to respect the provider rate limits.
5. E-mail a summary that includes the global coverage percentage.
6. *(Planned since 2026-11-16, G4)* Grounding step after the extraction: install `rapidfuzz` only, run the grounding batch (rows with skills whose `grounded_skills` is NULL or has a stale fingerprint; exact + fuzzy via `ground()`); the existing commit step commits the DB with both columns. First run est. 3–5 min, then est. seconds per day. Open: step in this workflow or a separate workflow triggered after it.
   - *(2026-11-23)* Implemented as a step in this workflow; the first run grounded 4,899 rows. A failed grounding never blocks committing the extracted skills.
   - *(Since 2026-12-27, on `BE-matching`, not run yet)* The step installs `requirements-matching.txt` (CPU torch) instead of `rapidfuzz` alone, and keeps `data/models` and `data/cache` between runs with `actions/cache`. The first run also encodes all ESCO keys (about 10 min on the author's PC) and regrounds every job, because the fingerprint changed.

Design choice: a per-run cap and fixed throttling keep the job inside free-tier limits, spreading progress over several days. Since 2026-10-22, failed extractions are dropped instead of retried: failures are rare and retries consumed the daily budget.

### 5.3 CV parsing (`backend/cv_parser/parser.py`)
*Last changed: 2026-11-26 (tiers), 2026-11-23 (upload path), 2026-11-11 (prompt, validation); recorded 2026-12-28 · file since 2026-03-19† · earlier version in §10*

1. The API passes the uploaded PDF as bytes to `parse_cv_pdf()`. pdfplumber reads it in memory; pages without text are skipped, and a PDF with no text at all (scanned image) is rejected with a clear error. No files are written, so the CV stays in the session.
2. The text goes to the LLM (T5) with a fixed prompt: hard skills only, in English, one skill per item, each in exactly one tier based on professional experience: entry 0–2 y, mid 2–5 y, senior 5+ y, or `unknown` when there is no context.
3. `services/llm_output_validator.py` checks the reply: code fences removed, tier names mapped to the config's names, duplicates dropped, and a skill found in several tiers kept only in the highest one. Every tier key is always present.
4. An empty or invalid JSON reply is retried once (in `matcher_service`).

Languages are parsed but not used in the score. The older `parse_cv()`, which reads the fixed file `data/cv/raw/Test.pdf` and writes its output to `data/cv/`, is still in the file for local tests; the API does not use it. Open points: `docs/ASSIST_LOG.md` → *2026-10-22 CV parser: needed changes*.

### 5.4 Matching engine (in progress since 2026-10-26)
*Last changed: 2026-12-28 (build status, embeddings and cosine cells synced with the code) · before: 2026-11-16 (pre-grounded jobs G1–G7, goal line, item 2 storage, item 6, measurements) · before: 2026-10-29 (goal line, minimal slice, Chamfer first, in-memory cache first) · design decided 2026-10-22*

Goal *(since 2026-11-16, G1)*: score a CV against **every available job with extracted skills** right after upload (score on every job card) and explain the score of a clicked job. *(Old goals in §10: one clicked job 2026-10-26 until 2026-11-16; every job until 2026-10-26.)*

**Pre-grounded jobs (since 2026-11-16).** Decided by the user after a read-only performance study (G1–G7, full table in `docs/MATCHING_ROADMAP.md` → *Pre-grounded jobs*): job skills are grounded ahead of time by a batch in `extract.yml` (exact + fuzzy, `rapidfuzz` only) and stored in two new `Jobs` columns (`grounded_skills`, `grounding_fingerprint`, §4); at upload only the CV's skills are grounded (keys already grounded for a job reuse that result) and the CV is compared with every job; SQLite is kept (G6); the matcher takes a grounded CV object independent of its source, so user accounts can be added later in a separate git-ignored store (G7). Build order (G5): (1) saved exact + fuzzy grounding for all jobs → (2) matching engine on the saved data, CV side included (parser takes the uploaded file, returns the dict, writes no CV files) → (3) embeddings + reground every job (the fingerprint change makes all rows stale).

**Performance measurements (2026-11-16, user's PC, DB opened read-only).** 2,149 available jobs with skills → 19,878 skills → 9,219 distinct keys. ESCO index build 2.0 s (99,873 keys). Exact lookup of all keys 0.14 s; exact + fuzzy (`ground()`) cold **156 s ≈ 17 ms per key** (fuzzy scans ~100k keys), warm in-memory cache 0.2 s. Result: 612 exact, 161 fuzzy, 14 ambiguous, 8,446 unresolved (8.4% grounded). bge-small on CPU: model load 12 s, ~1.7 ms per string (est. ~170 s once for all ESCO keys), one short query ~15 ms; cosine of 9k × 100k vectors 2.6 s. Bulk read of all jobs' skills + JSON decode 0.25 s; simulated Chamfer over all jobs 2.5 ms (equality cells) / 25 ms (cosine cells). Consequence: with pre-grounded jobs an upload costs ~1 s of backend work plus the Groq parse (est. 2–5 s, not measured), instead of ~156 s (~3 min with embeddings) on the first upload after each restart when jobs are grounded on the fly.

**Build status (2026-10-29):** config, normalization, ESCO loader and exact lookup done; fuzzy in progress; the rest planned. Full checklist and the step-by-step data walkthrough (*How it fits together*): `docs/MATCHING_ROADMAP.md`.

**Build status (2026-12-28).** Working end to end: a PDF upload returns a score for every available grounded job, and one job's detail on click.
- **Grounding:** exact → fuzzy → embedding (floor 0.90) → unresolved. Embeddings are switched on in `config.json` since 2026-12-27, but the saved job groundings are still exact + fuzzy; the next batch run regrounds them.
- **Matrix cell:** 1.0 for the same ESCO concept or the same simplified name; otherwise the cosine of the two names, or 0 below the noise threshold of 0.70 (`similarity.noise_threshold`).
- **Vectors:** job skill vectors are cached in `data/cache/` and only new skills are encoded; CV vectors stay in the session and are never saved.
- **Metric:** directed Chamfer (mean of the best value per requirement × 100).
- **Differences from the design below:** (a) a name that belongs to several ESCO concepts stays *ambiguous*; the planned embedding search among its candidates is not implemented, so it is compared by name and cosine. (b) Every CV skill goes through `ground()`; the saved job results are not looked up first. (c) Job requirements are not deduplicated. (d) `grounding.methods` switches only the embedding step: exact and fuzzy always run, although removing them changes the fingerprint.
- **Not implemented:** acronym list, overrides, compound splitting, subsumption boost, seniority in the score, Tversky, Soft Cosine, Hungarian, the full report.

**Minimal slice (since 2026-10-29).** The engine is first built as a thin end-to-end slice (target ~2026-11-12): exact + fuzzy grounding → matrix (same concept or same string = 1.0, else 0; cosine once embeddings exist) → directed Chamfer → minimal report → FastAPI endpoints → UI. Then it is deepened in the planned order. *(Since 2026-10-30)* For the analyzer page the grounding cache also stores the time of each skill's first lookup (`duration_ms`) and whether it came from a job or a CV (`source`). Two changes to that order: **Chamfer is implemented first** (until 2026-10-29: Tversky first, hardest first), because it is the simplest, the UI default, and its per-requirement output is the report; the **grounding cache starts as an in-memory dict** and becomes `grounding.sqlite` in November (until 2026-10-29: cache DB before embeddings), to keep the slice small. Nothing is dropped. *(2026-11-16, G5: the slice continues as the three steps of *Pre-grounded jobs* above; `grounding.sqlite` is replaced by the `Jobs` columns.)*

**Data facts behind the design (2026-10-22):** 12,799 distinct job-skill strings (9,864 seen once, 1,091 case-only duplicates); 255 contain a slash, mostly single concepts (CI/CD, SAP S/4HANA, TCP/IP); ≥280 Romanian skills; 39% of matchable jobs have no experience level (NULL or "Fără").

1. **Preprocessing.** Clean, casefold, small curated acronym list. Compounds ("/", "&", "and") are split only if the whole string fails grounding and every part grounds confidently; never around digits. The CV parser returns a validated structure with tiers entry/mid/senior/unknown *(since 2026-11-26; entry/junior/mid/senior/unknown 2026-10-26 until 2026-11-26)*; a skill in several tiers keeps the highest. *(Since 2026-10-26)* Tier names come from `cv_tier_map` in the matching config; the parser maps the LLM's variants (`entry_level`, `mid_level`, `middle`, …; *since 2026-11-26* also `junior` → `mid`) to them through an alias table, and anything unrecognized becomes unknown. Job requirements are deduplicated after grounding.
2. **ESCO grounding (English only)** *(since 2026-10-26)*. Small exact-match acronym list (acronym → ESCO preferred label, for frequent acronyms the later steps miss or get wrong) → exact match on preferred/alt/hidden labels *(index keys since 2026-10-27: every label is simplified — hyphens → spaces, trailing qualifier removed, normalized again — and stored only in that form; every job/CV skill goes through the same simplification before lookup. Index ambiguity rule since 2026-10-27: when a key points to several concepts, candidates are deduplicated by concept and ranked preferred > alt > hidden; the best rank wins, a tie stays ambiguous and goes to the embedding step, which since 2026-10-27 compares it only against those candidates and needs the 0.80 floor plus a clear gap to the runner-up)* → fuzzy (rapidfuzz) → embedding with a fixed 0.80 floor *(0.90 since 2026-12-27)* → otherwise *unresolved* (raw string and embedding kept). The LLM parent-link step D is postponed and may not be implemented. Abstraction tier is derived in memory from skill type, hierarchy depth and reuse level, never written to source data. *(Since 2026-11-16, G2–G4)* Job skills are grounded ahead of time by a batch in `extract.yml` and stored per job in `Jobs.grounded_skills` with a `grounding_fingerprint` (§4); only new rows or rows with a stale fingerprint are regrounded. CV skills are grounded at upload: keys already grounded for a job reuse that result (key → result dict from the bulk read), the rest go through `ground()`; CV results are not stored. The batch's output doubles as the paper statistics. *(2026-10-26 until 2026-11-16: on-click grounding with a separate `grounding.sqlite` cache — text in §10.)*
3. **Similarity matrix (CV skills × job requirements).** Same URI → 1.0; both unresolved with equal normalized strings → 1.0; otherwise cosine similarity. Then: directional ESCO subsumption boost (specific CV skill covering a broad requirement is strong, the reverse is weak) → cap 1.0 → noise threshold (≈0.35; *0.70 since 2026-12-27*) → relative seniority multiplier → cap 1.0. Pre-seniority scores are kept for gap analysis.
4. **Relative seniority** *(since 2026-11-26; 2026-10-26 version in §10)*. CV tiers use the bestjobs year ranges (user, 2026-11-26: Entry 0–2 y, Middle 2–5 y, Senior 5+ y), counted from professional work only: CV entry 0–2 y → 0, mid 2–5 y → 2, senior 5+ y → 3. Job level Fără/Entry→0 (both start at 0 years, so anyone qualifies), Middle→2, Senior/Executive→3; NULL (no level) → no discount. Tier 1 is unused; the numbers are kept so the multipliers are unchanged. Candidate tier ≥ job → 1.00, one below → 0.85, two → 0.65, three → 0.45; unknown CV tier → no (or a mild, configurable) discount. Executive has no CV tier on purpose: the tiers measure years with a skill, Executive is a leadership role a skill list can't show, and it is rare (59 jobs with skills, 2026-10-22). Not applied in scoring yet (roadmap step 9).
5. **Metrics,** implemented one at a time, each checked on a hand-labelled set of ≈20 CV–job pairs. *(Since 2026-10-29)* Order: directed Chamfer (job → CV, default for the UI) → continuous Tversky → Soft Cosine → Hungarian. *(Until 2026-10-29: hardest first — Tversky → Soft Cosine → Hungarian → Chamfer.)*
6. **Result** *(since 2026-11-16, G1)*. At upload: score 0–100% for every available job with extracted skills (one bulk read of `Jobs.grounded_skills`, then the per-pair engine in a loop), shown on each job card; ranking by score possible. On click: per requirement the best CV skill, score, ESCO URI and seniority applied; gaps split into *missing* and *under-qualified*; extra CV skills listed. The parsed CV lives only in the user's session (whether that session cache is in memory or on disk is open, §8); languages are parsed but not scored; the job list shows only available jobs with extracted skills. *(2026-10-26 until 2026-11-16: computed only for one clicked job, no ranking — text in §10.)*

**Operational decisions:** ESCO CSVs committed in `data/esco/` (portal download is not scriptable); vectors are a local, git-ignored cache rebuilt when missing (tens of MB would bloat history given daily DB commits); matching dependencies in a separate requirements file with CPU-only torch, installed locally / on the app server only — no matching work in GitHub Actions *(2026-10-26 until 2026-11-16; since 2026-11-16 the job-grounding batch runs in `extract.yml` with `rapidfuzz` only, torch still not installed there, G4; since 2026-12-27 torch is installed there too, see §5.2)*. API integration waits for the T2 decision. *(2026-10-29: T2 kept — integration starts in the minimal slice.)*

## 6. REST API
*Last changed: 2026-11-23 (match endpoints; recorded 2026-12-28) · before: 2026-10-22 · implemented with T2 (FastAPI)*

| Endpoint | Description | Since |
|---|---|---|
| `GET /api/filters` | Filter catalogue from `config.json`: cities, work types `{id,name}`, domains `{id,name}` | 2026-10-22 (uncommitted) |
| `GET /api/jobs?domains=&work_types=&cities=` | Available jobs with successfully extracted skills, optionally filtered. Parameters are repeatable: values within a group are OR-ed, groups are AND-ed. | 2026-10-22 (uncommitted) |
| `POST /api/match` | Body = the raw PDF (≤ 10 MB). Parses and grounds the CV, keeps it in memory under a random session ID (at most 50 sessions, oldest dropped; lost on restart), and returns `{session_id, skills, scores}` with a score for every available grounded job. Errors: 400 not a PDF, 413 too large, 422 no text or unreadable LLM reply, 429 LLM rate limit. | 2026-11-23 |
| `GET /api/match/{session_id}/{source}/{slug}` | Detail for one job: score, best CV skill and value per requirement, missing requirements. 404 for an unknown session or job. | 2026-11-23 |

At startup the API loads the ESCO index and, since 2026-12-27, also the embedding model, the ESCO vectors and the job skill vectors, so the first upload is not slow.

*Known deviation (2026-12-28):* the code intends a 502 for an unreadable LLM reply, but that error is a subtype of `ValueError`, which is caught first, so the client gets 422.

CORS allows the Vite dev server (`localhost:5173`). Query parameters are bound to SQL with placeholders; values are never interpolated into the SQL string.

## 7. Operational aspects
*Last changed: 2026-12-28 (first start on a new machine) · before: 2026-10-29 (setting up a new machine)*

- Everything is scheduled on GitHub Actions (since 2026-09-06†). The database file is versioned in git, so each run produces a commit.
- Secrets (Groq key, SMTP credentials) come from environment variables / GitHub secrets, and from `.env` locally.
- Local development: `dev.py` (2026-10-22, uncommitted) starts backend and frontend together and tears down both process trees on exit.
- Testing (since 2026-10-22): plain-Python test scripts in `tests/`, grouped by area: scraper runner, DB schema/performance/integrity, and extraction/API. They run against a copy of the database or small fixture databases in a temp folder, with HTTP, LLM, SMTP and sleep mocked, so the real data and external services are never touched. A check passes when the code behaves as intended, so open issues show up as failures.

### Setting up a new machine (since 2026-10-29)
Written after moving from the PC to a laptop.
1. **Python + venv.** Install Python, then create the venv in the project root with `py -m venv .venv`. It must be called `.venv`: the Claude Code edit guard (`.claude/settings.json`) and the test commands run `.venv\Scripts\python.exe`, and without it every Claude edit is blocked. The laptop uses Python 3.14, while GitHub Actions uses 3.11 (T1); version differences are the first suspect if local and CI behaviour differ.
2. **Install, in this order:** `.venv\Scripts\pip install -r requirements.txt`, then `.venv\Scripts\pip install -r requirements-matching.txt` (CPU torch, large download). In a bash shell (e.g. Claude Code's `!` prefix) use forward slashes: `.venv/Scripts/pip …`. Check: `.venv\Scripts\python.exe -c "import torch, sentence_transformers, fastapi"` prints nothing.
3. **Embedding model.** pip installs libraries only, never model weights. The model (`BAAI/bge-small-en-v1.5`, ~130 MB) is downloaded from Hugging Face the first time code loads it. It lands in `data/models/` **only if** `embeddings.py` passes `model_folder` from the config as the cache folder (and the pinned `revision`); otherwise it goes to `~/.cache/huggingface/hub` outside the project. Alternatives: pre-download with `hf download` (from `huggingface_hub`, already installed) or copy `data/models/` from the other machine.
4. **What git does not carry.** `data/models/` and `data/cache/` are git-ignored, so a new machine starts with no model and an empty grounding cache; the cache rebuilds as jobs are clicked. *(Since 2026-11-16, G3: job groundings live in `JobsDatabase.sqlite` and arrive with `git pull`; only the model and vectors are per machine.)* *(Since 2026-12-27)* The first API start on a new machine downloads the model and encodes all 99,873 ESCO keys (about 10 min on the PC) before it answers any request; later starts load the saved vectors. Copying `data/cache/` (~170 MB) from the other machine avoids the encoding. `.env` (Groq key, SMTP) must also be copied by hand.

## 8. Known limitations / open issues
*Last changed: 2026-12-28 (statuses synced with the code, two new rows) · before: 2026-11-16 (pre-grounded jobs: open questions, SQLite, accounts) · before: 2026-11-11*

| Date found | Summary | Details | Resolved on |
|---|---|---|---|
| 2026-10-22 | Backend quality review: missing index on `slug`, non-transactional availability reset, sequential scraping despite `async`, fixed 20 s LLM throttle, unpaginated `/api/jobs` (~1 MB), duplicated config loading, "Management" domain-ID mismatch, oversized `requirements.txt` | `docs/ASSIST_LOG.md` → *2026-10-22 Backend quality review* | — |
| 2026-10-22 | CV parser not usable for real uploads | `docs/ASSIST_LOG.md` → *2026-10-22 CV parser: needed changes* → 2026-11-23: uploads work through `parse_cv_pdf` (§5.3); smaller points stay open in ASSIST_LOG | 2026-11-23 |
| 2026-10-29 | Model and cache folders are relative paths | `model_folder` (`data/models`) and `cache_folder` (`data/cache`) in `backend/matching/config.json` resolve against the working directory. Started from the repo root (`python dev.py`) they are correct; started from elsewhere (e.g. uvicorn from `backend/`) a second model copy is downloaded into the wrong folder. The ESCO folder is already resolved from the project root in `config.py`; the same could apply here. Open: user decision. → 2026-12-26: both resolved from the project root in `config.py` | 2026-12-26 |
| 2026-10-30 | No extraction timing or date in `Jobs` | Planned for the analyzer (AN2): `extracted_at`, `extraction_ms`, optional `tokens`, set by the skill-extraction service together with the skills or the failure marker. Extends ASSIST_LOG T8. Past rows cannot be backfilled; record the start date. Open: user implementation. | — |
| 2026-10-30 | Extraction has no "must-have vs nice-to-have" flag | The analyzer's requirement view needs the LLM to return, per skill, whether the posting requires it or only prefers it. Changing the prompt and output format means re-extracting every job (90/day ≈ 6–7 weeks). Planned for after March 2027; the view is a labelled mock until then. → 2026-10-30: view removed from the UI (user); limitation unchanged. | — |
| 2026-10-30 | Coverage endpoint missing; extracted ads undated | The analyzer's coverage card needs `GET /api/analyzer/coverage` (spec in MATCHING_ROADMAP → Analyzer page). Separately, no extracted ad has a `scraped_date` (extraction works through older, undated ads first), so period filters and trend views stay empty until dated ads are extracted (~1,850 waiting at 90/day). Related: ASSIST_LOG B12 (prioritise available jobs), T7, T8. Open: user implementation / decision on extraction order. | — |
| 2026-10-30 | An ad listed in several cities is counted under one city | `Jobs` has primary key `(source, slug)`, so an ad that appears in several city listings is stored once, with the city of the listing where it was first found. Per-city counts (analyzer) are therefore "city of first discovery", not "all cities the ad is offered in". Known limitation, no change planned. | — |
| 2026-11-11 | Extracted skills partly in Romanian; skill granularity uneven | Check of all 4,144 extracted rows: format consistent (all valid JSON lists of strings, no blanks or duplicates), but the prompt had no output-language rule, so Romanian ads gave Romanian skills (≥222 rows), which English-only ESCO cannot ground; 80 rows have multi-skill items in brackets with commas, 130 have items > 50 characters; 216 rows are `[]` (53 with an empty or very short description). Decided 2026-11-11: English-only extraction output (see §9). Open: prompt change (user implementation); whether already-extracted Romanian rows are re-extracted (user decision). → 2026-11-11: prompt v2 applied; old rows fixed in place instead of re-extracted (see §9). Remaining: 2 rows with case duplicates, a few French skills and Romanian skills without diacritics in pre-v2 rows; non-breaking hyphens (U+2011) in 70+ skills, which NFKC does not turn into '-' → fixed 2026-11-11 in the normalizer (see §9). | partly 2026-11-11 |
| 2026-11-16 | Pre-grounded jobs: open design questions | (1) Session CV cache in memory (fits the session-only rule) or on disk (would reverse it). (2) Grounding as a step in `extract.yml` or a separate workflow after it. (3) Scores for all jobs in the upload response or a separate request. (4) Matrix rule for ambiguous skills before step C (CV concept among the candidates, or compare keys). (5) Embeddings in Actions (CPU torch ~200 MB + cached model) or locally into the same column. (6) With cosine cells, the job key vectors (~14 MB) are not committed and must be rebuilt locally. (7) Analyzer grounding timings (AN2 `duration_ms`, `source`, planned for `SkillGrounding`) need a new home. Open: user decisions. → 2026-11-23: (2) decided: a step in `extract.yml` (one DB commit per day, no second writer; reground without Groq = local run or the fingerprint on the next daily run). → 2026-12-28, what the code does now: (1) in memory; (3) in the upload response; (4) ambiguous skills compare by name, plus cosine since 2026-12-27; (5) in Actions, prepared 2026-12-27 but not run yet; (6) saved in `data/cache/`, only new skills encoded. (1) and (3) still need the user's confirmation; (7) open | partly |
| 2026-11-16 | Pre-saving makes matching fast, not accurate | 8.4% of distinct job keys ground with exact + fuzzy; most scores come from equal-key matches until step C. Every threshold / ESCO change regrounds all rows (one batch run, est. 3–5 min). → 2026-12-27: step C implemented; its effect on the saved data comes with the next batch run (§11) | — |
| 2026-11-16 | Storage limits (G6, G7) | SQLite kept (24 MB, 6,627 jobs); reconsider with several writers, a deployment, or a DB file too large for git (each daily commit stores a new copy; git pack 7.6 MB after 52 DB commits on 2026-11-16). Future user accounts go to a separate git-ignored store, never to the committed `JobsDatabase.sqlite`. | — |
| 2026-10-29 | `requirements.txt`: uvicorn missing, fastapi unpinned | Already tracked as ASSIST_LOG B11; a clean install cannot start the API (`dev.py` runs uvicorn). | — |
| 2026-12-28 | Embeddings are on in the config, but not in the saved job data | Every grounded job still has `EF0-ec052223` (exact + fuzzy), on `BE-matching` and on `master`. CV skills are already grounded with embeddings, so until the batch runs a CV skill may have a concept while the same kind of job skill has none; such pairs count only through equal names or cosine. The 35.0% match share in §11 is therefore a simulation. Needs: merge, then one extraction workflow run. | — |
| 2026-12-28 | `BE-matching` lacks the pipeline fixes of 2026-12-26 | The scraper fix, backfill, extraction filter and workflow concurrency are only on `master`, together with the newer database (8,907 rows against 7,309). A trial merge had no conflicts. | — |

## 9. Change log
Newest at the bottom. *Replaces* names what stopped being valid; the old description is kept in §10.

| Date | Area | Change | Replaces | Reason |
|---|---|---|---|---|
| 2026-03-19† | LLM / CV | `llm_service` and the CV parser prototype added | — | Project start (earliest tracked files) |
| 2026-07-14† | Scraper | Runner added | — | |
| 2026-09-06† | Ops | GitHub Actions weekly scrape + daily skill extraction, e-mail notifier | Manual runs | Automation |
| 2026-09-25† | Scraper | Listing URL limit set to 200 | Previous limit | |
| 2026-09-30† | Structure | Directory reorganisation; connection and response error handling | Flat layout | Maintainability |
| 2026-10-01† | Scraper / Data | URL generation split into its own module, config cached, `scraped_date` column added | | Avoid re-reading config; track discovery date |
| 2026-10-22 | API | FastAPI app with `/api/filters` and `/api/jobs` (T2) | — | Serve data to the SvelteKit frontend |
| 2026-10-22 | Repositories | `job_repositories.py` split into read (`jobCardsRepository`) and write (`jobExtractionRepository`) modules | Single repository module | Separate API reads from pipeline writes |
| 2026-10-22 | Docs | Dated documentation started | — | Track implementation changes for the paper |
| 2026-10-22 | Scraper config | "Management" domain ID corrected from 13 to 19 (ASSIST_LOG A1) | Management = 13, which bestjobs uses for education/training | Wrong category was being scraped under the Management label. 293 legacy rows keep `domain='13'`. |
| 2026-10-22 | Data | Deleted the 293 legacy rows with domain 13 (education jobs mislabelled as Management, see A1) | Rows labelled Management with domain 13 | Out of scope after the config fix; option 2 chosen over re-labelling (ASSIST_LOG 2026-10-22). The 78 extractions on those rows were discarded. |
| 2026-10-22 | Scraper | Availability recomputed once at the end of a complete run (single commit, skipped if any listing failed); listing request failures distinguished from empty listings; only new slugs detail-fetched; e-mail reports failed listings and availability update (ASSIST_LOG A2) | Upfront committed reset + per-listing mark-available (§10) | A crash or a failed listing used to hide live jobs for a week |
| 2026-10-22 | Skill extraction | Coverage percentage guarded against zero eligible jobs (ASSIST_LOG A3) | Unguarded division | A run with no eligible jobs crashed before sending the e-mail |
| 2026-10-22 | Skill extraction | Every non-rate-limit failure (wrong shape, malformed JSON, other errors) gets the single failure sentinel and is committed; separate other-error marker removed (ASSIST_LOG A4) | Wrong shape / other errors left NULL and retried (§10) | Endless retries spent the daily budget; failures are rare enough to drop |
| 2026-10-22 | Scraper | Listing parsing made fault-tolerant: a non-JSON body, a missing or non-list `items`, or non-dict JSON makes the listing count as failed; a malformed item is skipped (ASSIST_LOG A7) | Unguarded parsing | A single bad response or item aborted the whole weekly run |
| 2026-10-22 | Testing | `tests/` folder with mocked, DB-copy-based tests for the runner, DB layer and extraction/API | Ad-hoc manual checks | Repeatable verification of fixes and measurement of proposed changes |
| 2026-10-22 | Matching (design) | Matching-engine architecture and roadmap decided (§5.4, T10–T13): English-only ESCO grounding, offline job-skill grounding, local embedding model, relative seniority, metrics Tversky → Soft Cosine → Hungarian → Chamfer | Empty `matcher_service` placeholder | Start of the CV ↔ job matching work |
| 2026-10-23 | Matching / Data | ESCO CSVs renamed: `skill_Pillars.csv` (ESCO `broaderRelationsSkillPillar_en`), `skill_Hierarchy.csv` (ESCO `skillsHierarchy_en`); `skills_en.csv` kept. ESCO loader reads the three files through one shared CSV reader, cached once per process | Original ESCO file names | User's naming choice; a new ESCO download must be renamed the same way |
| 2026-10-26 | Matching (design) | Canonical CV tier names entry / junior / mid / senior (+ unknown) in `cv_tier_map`; parser output normalized to them via aliases | Config used entry_level / mid_level (as in the prompt), parser output unvalidated | Real parser output uses the short names; names must be enforced in one place, not trusted from the LLM |
| 2026-10-26 | Matching (design) | Job level "Fără" (no experience required) mapped to Entry (0) | "Fără" grouped with NULL as no level | "Fără" is a real requirement level, not missing data; scores unchanged since no candidate is below 0 |
| 2026-10-26 | Matching (design) | Embedding model `BAAI/bge-small-en-v1.5`, pinned to revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`; stored in git-ignored `data/models/`; installed with CPU-only torch from a separate matching requirements file | Undecided between all-MiniLM-L6-v2 and bge-small-en-v1.5 | Better short-text similarity at the same 384 dimensions; small enough for CPU in GitHub Actions |
| 2026-10-26 | Matching | First engine modules implemented: `config.py` (loads `config.json` once, strips metadata notes, validates esco/seniority groups, resolves the ESCO folder from the project root, short SHA-256 fingerprint, read-only result); ESCO loader takes its folder from the config (optional override for tests), keeps reuse level, description and modified date, splits alt and hidden labels, keeps the newest row for the 21 concepts listed twice; normalizer applies NFKC first, replaces inner bullets (•, ·), unifies apostrophes, collapses spaces, strips punctuation and bullets (incl. `*`, `-`) only at the ends, drops trailing dots but keeps a leading one (.NET), then casefolds; `requirements-matching.txt` separate from `requirements.txt` | Empty `config.py`; loader with hardcoded path | Build steps 1 and 3 of the matching roadmap |
| 2026-10-26 | Matching (design) | Grounding limited to steps A–C; LLM parent link (step D) postponed; embedding floor fixed at 0.80; exact-match acronym list before step A | Steps A–D with a tunable ≈0.80 floor | User decision to keep grounding local and simple. A test of bare acronyms showed step C misses or mismatches some (SEO, ERP, VPN), and a lower floor accepts nonsense (XML → PHP at 0.74); a short list fixes the frequent cases deterministically |
| 2026-10-26 | Matching (design) | On-click flow: one CV vs one clicked job (no ranking); job skills grounded on first click, CV skills at upload; grounding cache in separate git-ignored `data/cache/grounding.sqlite`; CV session-only; languages not scored; job list limited to jobs with extracted skills; no grounding or torch in `extract.yml` | Offline grounding after daily extraction, `SkillGrounding` in `JobsDatabase.sqlite`, CV ranked against all jobs | Matches the intended UX; keeps GitHub Actions light; avoids binary merge conflicts with the daily DB commits; CV is personal data |
| 2026-10-27 | Matching (design) | Exact-index ambiguity rule: dedupe by concept, rank preferred > alt > hidden > derived variant, best rank wins, ties ambiguous → step C | "Preferred label may win" (undecided) | Preferred labels name a concept's main meaning; hidden labels are mostly misspellings; variants produced by our own processing must never beat an original ESCO label |
| 2026-10-27 | Matching (design) | Ambiguous exact matches: embedding step restricted to the label-matched candidates, floor 0.80 + minimum top-two gap, own grounding method | Undecided (candidates vs full search) | Keeps the result consistent with the exact match and avoids drifting to an unrelated concept; few comparisons; without context the gap rule prevents coin-toss picks |
| 2026-10-27 | Matching | ESCO exact index (build step 4, partial): every preferred/alt/hidden label normalized and inserted with its kind; per key only the best-ranked kind is kept with the set of concepts having it (one concept → match, several → ambiguous candidates); built once per process | Empty index module | Single-pass implementation of the ambiguity rule; derived variants and lookup still to do |
| 2026-10-27 | Matching (design + code) | Index keys simplified (Way 2): hyphens → spaces, trailing qualifier removed, re-normalized; only the simplified key is stored; the lookup applies the same simplification to inputs | Original key kept + lower-ranked "derived" variants (§10) | Simpler and symmetric (inputs with hyphens/qualifiers also match); data check: 0 qualifier collisions, 1 hyphen collision (pay-per-click) that becomes ambiguous and goes to step C |
| 2026-10-27 | Matching | Exact lookup (step A) in the index module: empty input → not found; input simplified like the index keys; result is a shared result object with status match / ambiguous (sorted candidates) / not found, plus label kind and simplified key; falls back to the cached index when no table is passed (tests can pass their own) | — | Build step 4, exact part; fuzzy (step B) still to do |
| 2026-10-28 | Matching | Fuzzy step B started in `backend/matching/grounding.py` (rapidfuzz `process.extract` over index keys ≥ min length); `grounding` group added to `config.json` (fuzzy threshold 90, gap 5, min length 4, embedding floor 0.80) | — | Build step 4, fuzzy part (in progress; recorded 2026-10-29) |
| 2026-10-29 | Matching | Fuzzy step B done: `fuzzy_match` in `backend/matching/grounding.py`. Input simplified like the index keys; inputs shorter than 4 characters skipped; rapidfuzz `fuzz.ratio` over index keys ≥ 4 characters (key list cached), up to 5 candidates ≥ 85; accepted only if best ≥ 90, the numbers in input and key are equal, and the best leads the first candidate of a **different concept** by ≥ 5 points; returns a `MatchResult` (match with concept / ambiguous with sorted candidates / not found) with label kind, score and method "fuzzy" | — | Build step 4, fuzzy part. Digit rule measured on 14,632 distinct job skills: 529 contain digits, 9 reach a fuzzy hit ≥ 90, 5 of those with different numbers (2 wrong matches blocked: 2D → 3D modeling, Java 21 → java 2; 3 acceptable ones also rejected: Google Analytics 4 ×2, 2D technical drawing). Strict rule kept; a looser "key numbers ⊆ input numbers" rule would get all 5 right |
| 2026-10-29 | Project | Thesis context and timeline recorded (§1): minimal slice by ~2026-11-12, engine mostly done March 2027, analyzer as bonus | — | User's bachelor thesis milestones |
| 2026-10-29 | Matching (design) | Grounding module at package level (`backend/matching/grounding.py`), one pipeline for job and CV skills; `esco/` limited to the ESCO data layer | `esco/grounding.py` | Grounding also uses embeddings, cache, overrides and acronyms, not only ESCO |
| 2026-10-29 | Matching (design) | Minimal slice first (exact + fuzzy → matrix → Chamfer → minimal report → endpoints → UI; embeddings stretch); Chamfer implemented first; grounding cache starts in memory | Strict build order; Tversky first; cache DB before embeddings | 2-week milestone; Chamfer is simplest and its output is the report; fewer moving parts. Nothing dropped |
| 2026-10-29 | API (T2) | FastAPI kept for the slice; reconsidered after March, if at all | "Expected to change week of 2026-10-26" | Works already; routing is low priority for the learning goal |
| 2026-10-29 | Docs | Stack table synced (ESCO 1.2.1, T11 → T11b, rapidfuzz in progress); architecture lists implemented modules; §5.4 goal fixed; *Setting up a new machine* added (§7); relative model path and B11 listed in §8 | Outdated rows/lines (§10) | Docs had drifted from the code and from the 2026-10-26 decisions |
| 2026-10-30 | Analyzer (design) | Analyzer page designed: after the minimal slice; Extraction / Matching / Jobs sections; timings for grounding per skill (`duration_ms`, `source` in the grounding cache), LLM extraction per job (new `Jobs` columns, planned) and CV parsing per upload (session only); skill rankings by ESCO concept; CV data session-only | Analyzer as a bonus after March, undesigned | User's design; the extraction and matching views double as evaluation figures for the thesis |
| 2026-10-30 | Analyzer (design) | Jobs-tab relevancy views decided: rank change as a two-point slope (first 2 vs last 2 dated weeks), specificity (share × concentration in one domain), skill bundles (co-occurrence), category treemap (groups still open), must-have vs nice-to-have (needs a requirement flag from extraction, after March) | Weekly bump chart; "distinctive" and "often asked together" lists | Raw frequency overrates generic skills (office, budgets); these views show specialisation, bundles and requirement strength, and are candidate thesis figures |
| 2026-10-30 | Analyzer (design) | Jobs tab redesigned one view at a time. View 1 "Most required skills": horizontal bars, top 10, % of postings with extracted skills (label also gives job count), counted by ESCO concept once per job, non-ESCO skills included and marked, filters domain / experience level / city / period; no table. Data path: filter `Jobs` → ground each job's skills via the cache → set per job → count ÷ filtered postings | Column chart with a table toggle, share over all analyzed postings | Tables were hard to read; % stays comparable across domains of different size, weeks of different scrape volume, and listings capped at 200 ads; excluding non-extracted ads keeps shares from shrinking while extraction catches up |
| 2026-10-30 | Analyzer (design) | Analyzer split into verified counts (from `/api/jobs`: experience level, ads per domain/city, skills per job) and grayed previews. New planned endpoint `GET /api/analyzer/coverage` (extraction-state counts, queued per domain, lists of empty / failed / empty-description ads); spec in MATCHING_ROADMAP → Analyzer page. Data findings: none of the 1,757 extracted ads has a `scraped_date` yet (time views impossible until dated ads are extracted); Management has 0 extracted ads (269 queued, scraped after the domain-ID fix); 690 available ads have no description, 22 more were processed with an empty one (T7) | Mock-only analyzer | Only trustworthy numbers are shown as real; the endpoint is the user's backend work |
| 2026-11-11 | Skill extraction (design) | Extraction output English-only: the prompt will require English skills for every ad, translating generic skills and keeping product, standard and certification names as written; no Romanian ESCO labels, CV support English-only | No output-language rule (skills followed the ad's language) | ESCO grounding uses English labels only (T10); Romanian skills could not be grounded. Prompt change pending (user); rows extracted before the change stay mixed until a re-extraction decision → prompt changed 2026-11-11 (see next row) |
| 2026-11-11 | Skill extraction / CV | Prompt v2 in both pipelines: English-only output, one skill per item (split grouped skills, keep single names like CI/CD), no duties or degrees. CV prompt rewritten as a constant with the job hard-skill definition and an exact shape: tiers `entry`/`junior`/`mid`/`senior`/`unknown` + `languages`. New shared validator `backend/services/llm_output_validator.py` (strip code fences, parse, require an object, keep non-empty stripped unique strings; job: `required_skills` list; CV: tiers from `cv_tier_map` + `unknown`, aliases, highest tier wins). Malformed JSON / wrong shape still → failure sentinel. Changed by Claude via shell under a one-time user approval (rule 1 exception) | Inline key/list check (job), raw unparsed reply saved as text (CV), undated CV skills defaulted to Entry | Same shape everywhere; English for English-only ESCO; grouped items could not be grounded. Fixes ASSIST_LOG T4, CV4, CV5 (CV6 partly). Rows extracted before 2026-11-11 use prompt v1 |
| 2026-11-11 | Data | 401 extracted rows fixed in place to match prompt v2 (user approved, review delegated to Claude): 863 distinct affected skill strings (679 Romanian, 184 long or grouped) mapped by hand: 756 translated or split, 47 dropped (degrees, memberships, vague items), 60 kept; lists re-cleaned with the shared validator; 7 rows became `[]` (only degrees/memberships). Detection: Romanian diacritics or common Romanian words, or comma / > 50 characters. Backup taken before the write | Re-extraction of the affected rows (≈ 4–5 days of quota) | Avoids the extraction delay; the mapping is a one-off manual step, so these rows are "v1 + manual fix", not v2 output |
| 2026-11-11 | Matching | Normalizer: after NFKC, Unicode hyphens and dashes (U+2010–U+2015, U+2212) are mapped to '-'; the qualifier remover now normalizes **before** turning hyphens into spaces. Changed by Claude via shell at the user's request | NFKC only (U+2011 became U+2010, not '-'); hyphen split ran on the raw string | About 70 job skills used non-breaking hyphens (e.g. "Root‑cause analysis") and missed exact matches; now identical to the ASCII spelling. `tests/test_index.py` result unchanged (21 FAILs are stale fuzzy tests that still look in `esco/index.py`) |
| 2026-11-16 | Matching (design) | Pre-grounded jobs (G1–G7): CV scored against every available job at upload, score on every card, detail on click; job skills grounded ahead of time by a batch in `extract.yml` (`rapidfuzz` only) into new `Jobs` columns `grounded_skills` (JSON parallel to `required_skills`) + `grounding_fingerprint`; only CV skills grounded at upload, reusing job results; order: saved exact + fuzzy → engine incl. CV side → embeddings + reground; SQLite kept; matcher takes a source-independent grounded CV. Performance study recorded in §5.4 | On-click flow (one clicked job, no ranking), `grounding.sqlite` cache, in-memory cache for the slice (P3), no grounding in GitHub Actions (§10) | Measured: grounding all job keys costs ~156 s cold (~17 ms per key, fuzzy), scoring all jobs only ms; pre-grounding moves that cost into the workflow, so an upload needs ~1 s of backend work plus the parse. A `Jobs` column follows the `required_skills` pattern, is shared by both machines through git, and needs no joins |
| 2026-11-23 | Matching (step 1) | `Jobs.grounded_skills` and `grounding_fingerprint` added (TEXT). Grounding fingerprint defined: readable method prefix + hash of the grounding-relevant settings only (not the whole config, so seniority or folder changes do not reground); new `grounding.methods` list in `config.json` (`["exact", "fuzzy"]`), validated; `grounding` group added to the required keys. First value: `EF0-ec052223`. Repository `jobGroundingRepository.py`: rows to ground (skills present, not `[]` / failure marker, not grounded or stale fingerprint; 4,899 rows on 2026-11-23, no limit). The old whole-config fingerprint is kept, unused. | Planned "hash of the `grounding` group + ESCO version" (2026-11-16) | Readable prefix (user idea); scoped hash avoids needless regrounds |
| 2026-11-23 | Matching (step 1) | Grounding batch `services/skill_grounding_service.py` (written by Claude via shell at the user's request): selects rows to ground, `ground()` per skill, saves `asdict` results as JSON, commits every 100 rows, skips rows with invalid JSON, closes the connection in `finally`, prints stats per status and method. Test on a DB copy (2026-11-23): 4,899 rows, 47,554 skills in 343 s; match 8,675 (exact 7,993, fuzzy 777) = 18.2%, ambiguous 95 = 0.2%, not found 38,784 = 81.6%; second run grounds 0 rows; every match carries `simplified_key`. `extract.yml`: after extraction, installs `rapidfuzz==3.14.6` and runs the batch with `continue-on-error` (a grounding failure never blocks committing the extractions). | — | Step 1 of the pre-grounded jobs plan; §8 open question (2) |
| 2026-11-23 | Matching (step 1) | First grounding run in GitHub Actions (`extract.yml`, commit `10471e3`): 4,899 rows grounded, all with fingerprint `EF0-ec052223`; 47,554 skills, same shares as the DB-copy run (18.2% match, 0.2% ambiguous, 81.6% not found). Step 1 of the pre-grounded jobs plan done. | — | Baseline for the step 3 (embeddings) comparison |
| 2026-11-23 | Matching (step 2) | Comparison core written by Claude via shell at the user's request: `matching/cv_grounding.py` (parser dict → skill names, tiers, grounded entries via `ground()`), `matching/similarity.py` (cell: same concept, else same `simplified_key` = 1.0, else 0; matrix rows = job requirements, columns = CV skills), `matching/metrics/chamfer.py` (directed job → CV, mean of row maxima × 100, `None` for a job without requirements), `matching/report.py` (score, best CV skill per requirement, missing). Ambiguous skills compare by key only (§8 open question (4), slice rule). Test: real CV (44 skills, 9 grounded) vs a real job: 4 of 6 requirements = 66.7; all 2,242 available jobs scored in 0.26 s. | — | Slice week 2 items: matrix, Chamfer, minimal report |
| 2026-11-23 | Matching / API (step 2) | Written by Claude via shell at the user's request ("Claude writes BE + FE"). `cv_parser/parser.py`: new `parse_cv_pdf(bytes)` (pdfplumber on `io.BytesIO`, no files written; empty text → `ValueError`); the old path-based `parse_cv()` is unchanged. `jobGroundingRepository.get_grounded_available_jobs()`: one bulk read of available grounded jobs. `services/matcher_service.py`: `match_cv(bytes)` parses (one retry on an empty or invalid LLM reply), grounds the CV, keeps it **in memory** under a random session id (max 50 sessions, oldest dropped), scores every available grounded job; `match_detail()` returns one job's report. `api/routers/matchRoute.py`: `POST /api/match` (raw PDF body, ≤ 10 MB, must start with `%PDF`; 400 / 413 / 422 / 429 / 502 on errors) → `{session_id, skills, scores}`; `GET /api/match/{session_id}/{source}/{slug}` → report or 404. `api/main.py`: ESCO index built at startup (lifespan). No new dependency (raw body instead of multipart). Test with `Test.pdf`: 200 in 5.1 s, 45 skills, 2,242 jobs scored (every card), detail 200, unknown session 404. Choices made in the implementation, to be confirmed by the user: §8 open questions (1) session CV **in memory** and (3) **all scores in the upload response**. | — | Slice: endpoints + matcher service |
| 2026-11-26 | Matching / CV parser (seniority) | CV tier `junior` (2–3 y) merged into `mid`, now 2–5 y. CV tiers entry 0–2 y / mid 2–5 y / senior 5+ y follow the bestjobs ranges; `cv_tier_map` = entry 0, mid 2, senior 3 (1 unused, multipliers unchanged); `job_level_map` unchanged; Executive stays = Senior. Changed by Claude at the user's request (edit guard turned off by the user): CV prompt tiers + JSON shape, validator alias `junior` → `mid`, config map + notes. No re-extraction or regrounding needed: job levels come from the scraper, and the grounding fingerprint (`EF0-ec052223`) doesn't include seniority | CV tiers entry 0–2 / junior 2–3 / mid 3–5 / senior 5+ (2026-10-26) | A 2–3-year skill (junior, tier 1) lay inside bestjobs Middle (2–5 y, tier 2) but would have scored 0.85 there. Entry → 1 was considered and rejected: CV entry (0–2 y) equals bestjobs Entry, so it would have been wrongly discounted |
| 2026-12-26 | Scraper | Description selector `.job-description`, text joined with spaces, backfill of missing descriptions for available jobs after each run (on `master`, not merged into `BE-matching` yet; recorded 2026-12-28) | Exact class string, no retry of missing descriptions | The old selector no longer matched and new jobs had no description (§11.7) |
| 2026-12-26 | Pipelines | Extraction picks only available jobs; both workflows share one concurrency group; the 1 s pause comes before every detail page (on `master`, not merged into `BE-matching` yet; recorded 2026-12-28) | Expired ads used the daily budget; the workflows could overlap; no pause after a failed page | ASSIST_LOG B12, D1 |
| 2026-12-27 | Matching | Embedding step (step C) implemented by the user: `matching/embeddings.py` (bge-small loaded lazily from `data/models/`; vectors of the 99,873 ESCO keys built once, ~10 min, and cached in `data/cache/` with the ESCO version and model revision in the file name; rebuilt when the keys change) and `embedding_match` in `grounding.py` (closest ESCO key by cosine, floor, equal numbers, `match` or `ambiguous`, score 0–100). Order: exact → fuzzy → embedding → unresolved; switched off in `config.json`, so the fingerprint is still `EF0-ec052223`. Model and cache folders resolved from the project root. Embedding floor 0.90. Measured on the available jobs (17,337 skills, scrape of 2026-12-26): at 0.80 many wrong matches (docker → *dock operations* 0.898, word → *identify new words* 0.808); at 0.90 the match share would rise from 18.8% (exact + fuzzy) to 35.0%. Known remaining error at 0.90: "microsoft office" → *use spreadsheets software* (0.932, 222 occurrences), to be fixed by an override | Floor 0.80 (2026-10-26); folders relative to the working directory (§8, 2026-10-29) | Bge-small gives high similarity even to unrelated terms, so 0.80 accepted too many wrong concepts |
| 2026-12-27 | Docs / Evaluation | New §11 *Parameters and their measured effect*: grounding methods, fuzzy threshold and gap, minimum length, number rule, embedding floor and noise threshold, with the output for several values of each | — | Material for the evaluation chapter of the thesis |
| 2026-12-27 | Matching | Cosine cells: pairs that are not the same skill get their cosine, or 0 below the new `similarity.noise_threshold` = 0.70 (validated in `config.py`). Job skill vectors cached in `data/cache/`, CV vectors in the session only. The API loads model and vectors at startup. New `tests/test_similarity.py` (16 checks, all passed 2026-12-28). Recorded 2026-12-28 | Cells of 1.0 or 0 only; planned threshold 0.35 | Differently worded skills now count; 0.35 filtered almost nothing (§11.6). To be confirmed on the evaluation set |
| 2026-12-27 | Matching / Ops | Embedding grounding switched on (`grounding.methods` + `embedding`; fingerprint `EFM-a3f60883`); `extract.yml` installs `requirements-matching.txt` and caches the model and vectors. Not run yet. Recorded 2026-12-28 | Exact + fuzzy (`EF0-ec052223`), `rapidfuzz` only in Actions | Step 3 of the pre-grounded jobs plan |
| 2026-12-28 | Docs | Tracking docs compared with the code and updated: §2–§8, §11, roadmap, plan and ASSIST_LOG statuses; §5.3 rewritten (old text in §10) | — | Parts of the docs had fallen behind the code since 2026-11-23 |
| 2026-12-28 | Scraper | Cities extended to the 10 largest in Romania: București, Cluj-Napoca, Iași, Constanța, Timișoara, Brașov, Craiova, Galați, Oradea, Ploiești (270 listing URLs). Weekly backfill limit 50. Commit `15459ad` on `master`, made by Claude via shell at the user's request; not merged into `BE-matching` yet, first run pending | 3 cities (Timișoara, Brașov, București; 81 URLs); backfill limit 3,000 | Wider market coverage; the large backfill was only needed once |

## 10. Superseded versions
Old descriptions of sections or components, kept verbatim under the date they stopped being valid.

### §5.3 CV parsing — valid until 2026-11-11 (prompt, output) / 2026-11-23 (upload path) (moved here 2026-12-28)
Extracts text from a fixed PDF (`data/cv/raw/Test.pdf`) with pdfplumber and saves the raw text. It then sends the text to the LLM to obtain hard skills categorised by experience level (entry_level 0-2y, junior 2-3y, mid_level 3-5y, senior 5+y) and languages, and stores the reply as a text file. Planned rework: see `docs/ASSIST_LOG.md` → *2026-10-22 CV parser: needed changes*.

### §5.4 Matching engine, item 4 (Relative seniority) — valid 2026-10-26 until 2026-11-26 (moved here 2026-11-26)
> 4. **Relative seniority** *(since 2026-10-26)*. Job level Fără/Entry→0, Middle→2, Senior/Executive→3; NULL (no level) → no discount. Candidate tier ≥ job → 1.00, one below → 0.85, two → 0.65, three → 0.45; unknown CV tier → no (or a mild, configurable) discount.

### §5.4 Matching engine, goal line, item 2 (last sentences), item 6 — valid 2026-10-26 until 2026-11-16 (moved here 2026-11-16)
> Goal *(since 2026-10-26)*: score a CV against one clicked job (available, with extracted skills) and explain the score.

> *(Since 2026-10-26)* Job skills are grounded on click: the first time a job is opened, its not-yet-seen skills are grounded and stored; CV skills are grounded at upload. Results live in a `SkillGrounding` table in a separate git-ignored SQLite file `data/cache/grounding.sqlite` (raw skill, normalized form, ESCO URI, method, score, ESCO version, model revision, config fingerprint, date) — a rebuildable cache shared across sessions, kept out of `JobsDatabase.sqlite` so app writes never conflict with the daily workflow commits. A local batch script grounds all job skills for the paper statistics.

> 6. **Result** *(since 2026-10-26)*. Computed when the user clicks one job: score 0–100% for that CV–job pair; per requirement the best CV skill, score, ESCO URI and seniority applied; gaps split into *missing* and *under-qualified*; extra CV skills listed. No ranking across jobs. The parsed CV lives only in the user's session; languages are parsed but not scored; the job list shows only available jobs with extracted skills.

Reason for the change: the user wants every job card to show its score right after the CV upload. The 2026-11-16 measurements showed that grounding all job keys costs ~156 s cold while scoring all jobs costs milliseconds, so job grounding moved into the daily workflow and is stored in `Jobs`.

### §5.4 Matching engine, header and goal line — valid until 2026-10-26 (moved here 2026-10-29)
> ### 5.4 Matching engine (planned, not implemented)
> Goal: score a CV against every available job with extracted skills and explain the score.

Reason for the change: the on-click flow (one CV vs one clicked job) was confirmed on 2026-10-26, but this line was not updated until 2026-10-29; implementation started 2026-10-26.

### §5.4 Matching engine, item 5 (metric order) — valid until 2026-10-29
> 5. **Metrics,** implemented one at a time, hardest first, each checked on a hand-labelled set of ≈20 CV–job pairs: continuous Tversky → Soft Cosine → Hungarian → directed Chamfer (job → CV, default for the UI).

Reason for the change: minimal slice by ~2026-11-12 needs one working metric; Chamfer is the simplest and its output is the report.

### §5.4 Matching engine, item 2 (index ambiguity rule) — valid 2026-10-27 until 2026-10-27
> *(index ambiguity rule since 2026-10-27: when a normalized label points to several concepts, candidates are deduplicated by concept and ranked preferred > alt > hidden > derived variant; the best rank wins, a tie stays ambiguous and goes to the embedding step, …)* Derived variants (hyphen-as-space, trailing qualifier stripped) were planned as extra index entries next to the original key, ranked below every real ESCO label.

### §5.4 Matching engine, item 2 (last sentence), item 6 and operational decisions (torch) — valid until 2026-10-26
- Item 2: Job skills are grounded offline in a batch after the daily extraction and stored in a new `SkillGrounding` table (raw skill, normalized form, ESCO URI, method, score, ESCO version, date); CV skills are grounded at request time.
- 6. **Result.** Score 0–100%; per requirement the best CV skill, score, ESCO URI and seniority applied; gaps split into *missing* and *under-qualified*; extra CV skills listed; jobs ranked for one CV.
- Operational decisions: matching dependencies in a separate requirements file with CPU-only torch installed only in `extract.yml`.
Reason for the change: the app flow was confirmed as one CV vs one clicked job; grounding moved from the daily workflow to on-click with a separate cache file.

### §5.4 Matching engine, item 2 (first sentence) — valid until 2026-10-26
2. **ESCO grounding (English only).** Exact match on preferred/alt/hidden labels → fuzzy (rapidfuzz) → embedding with a confidence floor → otherwise *unresolved* (raw string and embedding kept).
Reason for the change: step D postponed; acronym list added and floor fixed at 0.80 after the acronym embedding test.

### §5.4 Matching engine, item 1 (CV tiers sentence) — valid until 2026-10-26
The CV parser returns a validated structure with tiers entry/junior/mid/senior/unknown; a skill in several tiers keeps the highest.
Reason for the change: the tier names the LLM returned (entry / mid) differed from the prompt and the config (entry_level / mid_level), and nothing validated them.

### §5.4 Matching engine, item 4 — valid until 2026-10-26
4. **Relative seniority.** Job level Entry→0, Middle→2, Senior/Executive→3; no level → no discount. Candidate tier ≥ job → 1.00, one below → 0.85, two → 0.65, three → 0.45; unknown CV tier → no (or a mild, configurable) discount.
Reason for the change: "Fără" (no experience required) was grouped with missing levels although it is a real level.

### §5.1 Weekly scrape — valid until 2026-10-22
1. Build every combination of city × domain × work type from `config.json` (3 × 9 × 3 = 81 listing URLs).
2. Mark all jobs unavailable.
3. For each listing URL, call the bestjobs JSON API (limit 200, since 2026-09-25†), insert unseen slugs and mark all returned slugs available.
4. For each **new** slug, fetch the detail HTML page, parse the experience level and description, and store them. Wait 1 s between requests.
5. E-mail a summary: new jobs, pages fetched/failed, descriptions missing, duration.
6. The workflow commits the updated SQLite file to the repository.
Problem that led to the change: the reset was committed before scraping, so a crash or a failed listing left jobs hidden until the next weekly run (ASSIST_LOG A2).

### §5.2 Daily skill extraction, step 3 — valid until 2026-10-22
3. Validate the JSON shape:
   - malformed JSON → failure sentinel (not retried)
   - wrong shape / other errors → left `NULL` (retried next run)
   - rate limit → stop the run
Problem that led to the change: rows with a wrong-shape reply were retried every day forever, spending the 90-call budget (ASSIST_LOG A4).

## 11. Parameters and their measured effect
*Since: 2026-12-27 · for the evaluation chapter of the thesis · last changed: 2026-12-28 (current values)*

Which settings control the matching, what each value did to the output, and why the current value was chosen. One parameter is changed at a time; all others keep their current value.

### 11.1 How the numbers were obtained
- **Data:** database after the scrape of 2026-12-26: 1,975 available jobs with grounded skills, 17,337 skill occurrences. ESCO 1.2.1 (99,873 keys), model bge-small-en-v1.5 at the pinned revision.
- **Match share** = skill occurrences linked to exactly one ESCO concept ÷ all occurrences. It measures **coverage, not correctness**: a loose setting raises it by accepting wrong matches.
- **Correctness** is judged from examples only. There is no hand-labelled set yet, so no precision figures are given.
- **Score tests (11.6)** use 40 *synthetic* CVs: the pooled skills of 4 random jobs from one domain (5 per domain, about 32 skills each); the 4 source jobs are left out. They are not real CVs.
- Embeddings and cosine cells were **simulated**: on this date the embedding step is switched off in `config.json`, and cosine cells are not implemented. *(Later on 2026-12-27 both were implemented and switched on, with floor 0.90 and noise threshold 0.70. The numbers below were not measured again: they are still the simulated ones, and the saved job groundings are still exact + fuzzy.)*
- The measurement scripts were temporary and are not in the repository. They must be rebuilt (e.g. under `tests/`) if the thesis needs a repeatable experiment.

### 11.2 Overview
| Parameter | Current value | Earlier value | Effect of changing it |
|---|---|---|---|
| `grounding.methods` | exact, fuzzy, embedding (since 2026-12-27) | exact, fuzzy (2026-11-23 until 2026-12-27) | Adding embeddings: match share 18.8% → 35.0% |
| `fuzzy_threshold` | 90 | — | 85 gives +3.6 points but many wrong matches; 95 loses right ones |
| `gap_acceptance_min` | 5 | — | Small: 19.1% at 0, 18.3% at 10 |
| `fuzzy_min_length` | 4 | — | None between 2 and 5 on this data |
| Equal-numbers rule | on | — | Fuzzy: blocks 7 occurrences; embedding at 0.90: blocks 10 |
| `embedding_floor` | 0.90 (since 2026-12-27) | 0.80 (since 2026-10-26) | Largest effect: 72.4% at 0.80, 35.0% at 0.90 |
| `noise_threshold` (cosine cells) | 0.70 (since 2026-12-27) | 0.35 planned, never used | Largest effect on the score: unrelated jobs get 67% at 0.35 and 9% at 0.80 |

### 11.3 Grounding methods
| Methods | Match share | Added by the last method |
|---|---|---|
| Exact | 17.0% | 2,946 occurrences |
| Exact + fuzzy (in use until 2026-12-27; still in the saved data) | 18.8% | 305 |
| Exact + fuzzy + embedding, floor 0.90 (in the config since 2026-12-27) | 35.0% | 2,817 |

Fuzzy matching adds little, because the LLM already returns well-spelled names; it mainly repairs spelling variants ("cost optimization" → "cost optimisation"). Most missed skills are worded differently from ESCO, which only the embedding step can bridge. The rest have no ESCO concept (e.g. Kubernetes) or their closest concept is below the floor.

*Earlier baseline (2026-11-23, all 4,899 grounded rows, not only available ones):* 18.2% match, 0.2% ambiguous, 81.6% not found.

### 11.4 Fuzzy step
| Threshold | Fuzzy matches | Total match share | What changes compared with 90 |
|---|---|---|---|
| 80 | 1,975 | 28.4% | Wrong: "payroll processing" → *alloy processing*; "html" → *phtml*. Right: "ms office" → *use ms office* |
| 85 | 929 | 22.4% | Wrong: "lean" → *clean*; "ai tools" → *kali tools*; "social media" → *social mediation* |
| **90** | 305 | 18.8% | Chosen |
| 95 | 68 | 17.4% | Loses "databases" → *database*, "coreldraw" → *corel draw* |

At 90 some errors remain: "video production" → *vine production* (90.3), "insurance" → *reinsurance* (90.0).

| Gap to the next concept | Fuzzy matches | Occurrences blocked | Example |
|---|---|---|---|
| 0 | 358 | 0 | Accepts "ai technologies" → *audio technologies* |
| 2 | 341 | 17 | Accepts "site management" → *waste management* |
| **5** | 305 | 60 | Chosen: blocks both |
| 10 | 227 | 138 | Also blocks the wrong "insurance" → *reinsurance*, but loses "it infrastructure" → *ict infrastructure* |

- **Minimum length:** 2, 3, 4 and 5 give identical results. The rule is a safeguard for short names (C, R, Go), not something this data needs.
- **Equal numbers:** without it, 7 more occurrences match; 6 are "google analytics 4" → *google analytics*, which is acceptable, and 1 is "2d technical drawing". Its value is preventing errors such as ISO 9001 ↔ ISO 14001, at the cost of a few right matches.

### 11.5 Embedding floor
| Floor | New matches | Total match share | Quality (impression from about 20 samples per band, not labelled) |
|---|---|---|---|
| 0.75 | 11,750 | 86.5% | Not sampled |
| 0.80 | 9,304 | 72.4% | 0.80–0.85: mostly wrong or loosely related |
| 0.85 | 5,941 | 53.0% | 0.85–0.90: mixed |
| **0.90** | 2,817 | 35.0% | 0.90–0.95: mostly right |
| 0.95 | 728 | 23.0% | Almost all right |

| Skill | Closest concept | Cosine | Right? | At 0.80 | At 0.90 |
|---|---|---|---|---|---|
| inventory management | manage inventory | 0.956 | yes | accepted | accepted |
| microsoft office | use spreadsheets software | 0.932 | **no** | accepted | accepted |
| docker | dock operations | 0.898 | **no** | accepted | rejected |
| excel | use spreadsheets software | 0.882 | yes | accepted | rejected |
| seo | search engine optimisation | 0.841 | yes | accepted | rejected |
| word | identify new words | 0.808 | **no** | accepted | rejected |

**Why it was raised (0.80 → 0.90):** right and wrong matches overlap, so every floor is a compromise. A wrong concept can create a false 1.0 between two unrelated skills, while a rejected skill can still match by name. "microsoft office" (222 occurrences) shows that a floor alone is not enough; a short manual override list is planned.

### 11.6 Noise threshold and the final score
**Cosine between unrelated skills is not close to 0 with this model.** For 200,000 random pairs of unmatched job skills the median is 0.54, and 95% are below 0.64. Examples: docker ↔ payroll 0.585, docker ↔ kubernetes 0.699, rest api ↔ rest apis 0.949.

The threshold decides which cosine values count in the matrix; smaller ones become 0. Average Chamfer score of the synthetic CVs, embedding floor 0.90:

| Noise threshold | Jobs in the same domain | Jobs in other domains | Ranking quality |
|---|---|---|---|
| No cosine cells | 12.4 | 4.3 | 0.642 |
| 0.35 (planned) | 73.6 | 67.4 | 0.767 |
| 0.60 | 69.3 | 57.6 | 0.742 |
| **0.70** | 41.1 | 20.0 | 0.753 |
| 0.75 | 29.2 | 11.9 | 0.729 |
| 0.80 | 22.4 | 8.6 | 0.702 |
| 0.85 | 17.9 | 6.8 | 0.677 |

*Ranking quality* (AUC) = the chance that a random job from the CV's own domain scores higher than a random job from another domain: 0.5 is guessing, 1.0 is perfect. Domain is only a rough stand-in for "suitable job".

- **0.35 has no effect:** the results equal a threshold of 0. An unrelated job scores 67%, which is meaningless to a user, although the ranking is good.
- **Cosine cells help the ranking at every threshold tested** (at least 0.677, against 0.642 without them).
- **0.70 looks like the best compromise:** nearly the best ranking, with the largest gap between related and unrelated jobs (21 points). *Not decided yet; to be confirmed on the evaluation set.* *(2026-12-27: 0.70 is the value in `config.json`; the confirmation on the evaluation set is still open.)*

**The embedding floor seen through the same test** (no cosine cells):

| Floor | Same domain | Other domains | Ranking quality |
|---|---|---|---|
| No embeddings | 10.7 | 3.5 | 0.628 |
| 0.80 | 17.7 | 6.3 | 0.680 |
| 0.85 | 16.2 | 5.9 | 0.668 |
| **0.90** | 12.4 | 4.3 | 0.642 |
| 0.95 | 11.0 | 3.6 | 0.632 |

This points the other way from 11.5: at domain level a lower floor ranks slightly **better**, because even loosely related concepts keep jobs of one field together. The 0.90 choice therefore favours correct explanations (which skill matched which) over ranking. The cosine cells recover the lost ranking quality. The labelled evaluation set has to settle this.

### 11.7 Other settings with a known effect
| Setting | Change | Effect | Date |
|---|---|---|---|
| Description selector (scraper) | Exact class string → `.job-description` | New jobs with a description: 0 of 305 → 199 of 200; 1,897 older jobs repaired | 2026-12-26 |
| Hyphen normalization | Unicode hyphens mapped to "-" | About 70 job skills with non-breaking hyphens could match again | 2026-11-11 |
| Extraction prompt | English-only, one skill per item | 401 already extracted rows corrected to the same rules | 2026-11-11 |

### 11.8 Not measured yet
- **Seniority multipliers** (1.00 / 0.85 / 0.65 / 0.45) and the CV tier limits: in the config, but not used in the score yet.
- **Metric:** only Chamfer exists; Tversky (α, β), Soft Cosine and Hungarian are still to come.
- **Precision** of any setting: needs the hand-labelled matches and the 20 labelled CV–job pairs.
- **Real CVs:** the scores in 11.6 come from synthetic ones.
- *(2026-12-28)* **The running system:** shares and scores after the regrounding, to replace the simulated values above.

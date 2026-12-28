# Plan — docs cleanup + 2-week minimal slice (2026-10-29)

## Context
JobWebScraper is the user's **bachelor thesis**. The learning focus is the backend matching work (grounding, embeddings, similarity, metrics). Routing is low priority. A job-market analyzer is a later bonus.

The user needs concrete guidance: what data, where it lives, how to use it, how the parts fit. The tracking docs have drifted from the code and from each other.

**New deadline (user, 2026-10-29):**
- **By ~2026-11-12**, a minimal working project:
  - at least **exact + fuzzy grounding**;
  - **one compare method (Chamfer)**;
  - the **end-to-end flow**: upload CV → click job → real score + missing skills in the UI.
- **By March 2027**, mostly done.
- Implementation is postponed, never dropped, unless time runs out.

Constraints: Claude edits docs/frontend only (hook). Backend is written by the user. Rule 5 applies: dated, nothing overwritten, change-log rows. Memory stays project-only, in `CLAUDE.md`.

## Decisions taken 2026-10-29 (to record)
| # | Decision | Replaces |
|---|---|---|
| P1 | Grounding stays at `backend/matching/grounding.py`. It is shared by job and CV skills; `esco/` = ESCO data layer only (loader, index, graph). | `esco/grounding.py` in the roadmap tree |
| P2 | **Chamfer first**, then Tversky → Soft Cosine → Hungarian. | Hardest-first order (Tversky first) |
| P3 | Slice uses an **in-memory dict** cache; `grounding.sqlite` follows in November. | Cache DB before embeddings (build step 6) |
| P4 | **Keep FastAPI** for the slice; T2 reconsidered after March, if at all. | "Reconsider week of 2026-10-26" |
| P5 | Thin end-to-end slice by ~2026-11-12, then deepen. | Strict dependency-driven build order to the end |
| P6 | Help depth: concrete guidance for each step (data, file/table, function/library call, inputs/outputs, how it connects) plus a tiny snippet of the key call. No full code. Full solution only when asked directly. | Rule 3 "snippet only when stuck" |

## Slice (user builds backend; Claude does FE on request)
*Assumption:* without step C, the matrix is 1.0 for the same ESCO concept or the same normalized string, else 0. Chamfer then = share of job requirements matched. Step C (embeddings + cosine) is a **stretch goal** inside the 2 weeks.

**Week 1 (10-29 → 11-04):**
1. Finish step B in `grounding.py`:
   - rapidfuzz `process.extract` over index keys of length ≥ `fuzzy_min_length`;
   - accept if score ≥ `fuzzy_threshold` **and** gap to 2nd ≥ `gap_acceptance_min`;
   - numbers must match;
   - return `MatchResult(method="fuzzy")`.
2. `ground(skill)` chains: exact → fuzzy → unresolved, with an in-memory dict cache.
3. CV parser minimum: CV1 (path/stream input), CV4 (fixed JSON shape, `cv_tier_map` names), CV5 (parse + validate), CV6 (return dict).

**Week 2 (11-05 → 11-11):**
4. Matrix: CV skills × job requirements (rule as in the assumption above).
5. `metrics/chamfer.py`: for each job requirement, take the best CV score; the result is the mean. Keep the per-requirement best match.
6. Minimal report: % score, best CV skill per requirement, missing requirements.
7. FastAPI: `POST` CV upload (session) + score for a job id (user).
8. FE (Claude, on request): replace the mock 72 (L5/I5), show missing skills, real upload (I4/CV11: PDF only).

**Stretch:** `embeddings.py` (bge-small, `model_folder` + `revision` from config) + step C full search, floor 0.80; cosine in the matrix.

**November → March, in order:**
- `grounding.sqlite` cache;
- step C if not done; acronyms + overrides; ambiguity rule (candidates + gap);
- ESCO graph + subsumption boost; seniority;
- Tversky → Soft Cosine → Hungarian;
- eval set (20 pairs) + batch grounding stats;
- full report; remaining CV items;
- analyzer (bonus); thesis writing (from `BE_IMPLEMENTATION.md`, start early).

## Doc edits (all dated 2026-10-29)

### `docs/MATCHING_ROADMAP.md`
- **Status ticks:**
  - Phase 0 skeleton/config → done 2026-10-26.
  - Requirements file → done 2026-10-26 (extract.yml part dropped).
  - Phase 1 normalization → done 2026-10-26.
  - Phase 2 index + A. Exact → done 2026-10-27.
  - Build step 4: "exact done 2026-10-27; fuzzy in progress 2026-10-28".
- **Goal line:** "every available job" → *until 2026-10-26*; current goal: one CV vs one clicked job.
- **File tree:**
  - `grounding.py` moved to `matching/` (P1);
  - add `match_result_object.py`;
  - note that `data/models` and `data/cache` are per-machine.
- **Config table:**
  - ESCO version → 1.2.1;
  - add a `model_folder` row;
  - "fuzzy min gap" → key `gap_acceptance_min`;
  - `grounding` group added 2026-10-28.
- **Step C:** clarify that the general search has no gap rule, while ambiguous-candidate search needs floor + gap.
- **Fără counts:** label the scope. 109 = available + skills (2026-10-22); 174 = all rows (2026-10-26); 2026-10-29: 178 all / 111 available / 95 available + skills.
- **New section "Minimal slice (since 2026-10-29)"** with the plan above, and the build-order changes P2/P3/P5 (old order kept with *until*).
- **New section "How it fits together"** — walkthrough. For each stage: input data, source (file/table/column), module + function, output type, where it goes next. Planned stages are marked *planned*. Stages:
  1. `Jobs.required_skills` JSON string / CV parser dict;
  2. filter the failure marker and empty lists;
  3. `normalization.py`;
  4. index simplification + `exact_match` → `MatchResult`;
  5. fuzzy;
  6. embeddings (encode ESCO labels once → vectors in `data/cache/`);
  7. grounding cache;
  8. matrix;
  9. seniority;
  10. Chamfer;
  11. report;
  12. API → FE.

  Worked example with "Python (Programming)", "MS Excel" and "CI/CD".
- **Change-log rows** for P1–P5 and the cleanup.

### `docs/BE_IMPLEMENTATION.md`
- **§1:**
  - thesis context, learning focus, analyzer = future bonus;
  - timeline: slice by ~2026-11-12, mostly done March 2027.
- **§2:**
  - T2: P4 note.
  - T10: v1.2.1, in progress since 2026-10-26.
  - T11: close the old row (*until 2026-10-26*) and add a new row: bge-small-en-v1.5 at its pinned revision, local/app server only, no CI.
  - T12 rapidfuzz: in progress 2026-10-28.
  - Update the "Last changed" dates.
- **§3:** matching engine → partially implemented, list the modules.
- **§5.4:**
  - status "in progress";
  - goal line fixed (old text → §10);
  - slice + P2/P3 summarized.
- **§7:** new "Setting up a new machine" subsection:
  - venv: `py -m venv .venv`; in the Claude `!` shell, bash needs forward slashes;
  - two `pip install -r` steps;
  - pip never installs model weights; the first load downloads from Hugging Face to `data/models/` only if `model_folder` is passed (otherwise `~/.cache/huggingface/hub`); alternatives: `hf download` or copy the folder;
  - `data/models` and `data/cache` start empty on a new machine;
  - the hook needs `.venv`;
  - laptop Python 3.14 vs CI 3.11.
- **§8:** new open items:
  - the relative `model_folder` path depends on the working directory;
  - cross-reference B11 (uvicorn missing, fastapi unpinned).
- **§9 change-log rows; §10** superseded texts.

### `docs/ASSIST_LOG.md` (status/notes only)
- CV4: "key names superseded 2026-10-26 by `cv_tier_map` (entry/junior/mid/senior)".
- DB test section: "tests moved to `tests/` (+ `test_index.py`) — 2026-10-29".

### `CLAUDE.md` (project memory)
- Project at a glance: add `backend/matching/` + `requirements-matching.txt`; thesis + learning focus; deadlines.
- Rule 3: add P6 (since 2026-10-29).
- Memory rule: project-only, in this file; no global memory.

## Verification
- Re-read each edited doc: every change has a date and a change-log row; nothing was deleted.
- Check every "done" claim against the code: `config.py`, `normalization.py`, `esco/loader.py`, `esco/index.py` (`exact_match`), `grounding.py`, `requirements-matching.txt`, `tests/test_index.py`.
- Search the docs for stale text outside history/superseded blocks: "MiniLM or", "v1.2.0?", "every available job", "esco/grounding.py".

---

# Plan — Analyzer page design (2026-10-30)

## Context
The user described the `/analyzer` page (currently a placeholder, FE_NOTES L4) with three sections:
1. **Extraction:** parsed skills, CV vs jobs, time per skill, method (exact / fuzzy / embedding), other performance metrics.
2. **Matching:** CV–job scoring, what matches what, insight into the algorithm.
3. **Jobs:** market overview, popular skills sortable by domain and week/year, most/least common per domain.

Goal of this step: **record the design only.** No code. Nothing is built before the minimal slice (~2026-11-12) is done.

## Decisions (user, 2026-10-30)
| # | Decision | Effect |
|---|---|---|
| AN1 | Build **after the slice** (November); design recorded now | The analyzer moves from "bonus after March" to "after the slice"; it waits for the batch grounding stats and `grounding.sqlite` |
| AN2 | Measure and store **all three** timings: grounding per skill, LLM extraction per job, CV parsing per upload | Grounding: new columns in the planned `SkillGrounding` table. LLM extraction: new `Jobs` columns written by the extraction service (user's backend change; links to ASSIST_LOG T8). CV: session only |
| AN3 | Skill rankings count **ESCO concepts**; unresolved skills are counted by normalized string | Needs the batch grounding of all job skills first |
| AN4 | CV data in the analyzer = **current session only** | Keeps the 2026-10-26 privacy decision; no stats across CVs |

## Sections (design to record)

### 1. Extraction
**Data needed:**
- `SkillGrounding` rows plus new columns: `duration_ms` (first lookup only; cache hits are not timed), `source` (job / cv).
- New `Jobs` columns: `extracted_at` (date), `extraction_ms`, optional `tokens`.
- CV parse time and grounding time, kept in the session.

**Views:**
- Coverage funnel: jobs → with description → extracted → failed.
- Share of skills found by each method; fuzzy score histogram.
- Latency per method (median, slowest 5%); LLM time per job; cache hit rate.
- Skills per job.
- Top unresolved skills: the to-do list for overrides and acronyms.
- The current CV's skills with method and time, shown next to the job aggregates.

**Caveat:** timings exist only from the date the columns are added. Older rows stay NULL; record that start date.

### 2. Matching (current session CV vs one chosen job)
- Similarity matrix heatmap.
- Lines from each requirement to its best CV skill, with score and method.
- Metric comparison (Chamfer in the slice; all four by March).
- Threshold / floor sliders, which recompute live.
- "Skills to learn": the most frequent missing concepts across one domain's jobs.

The match panel on the Jobs page keeps the compact view; the analyzer is the detailed view.

### 3. Jobs (market overview)
- Sortable table of top concepts, filterable by domain and by week/month of `scraped_date`.
- Most common and **distinctive** concepts per domain (common in this domain, rare elsewhere). Raw "least common" is mostly typos.
- Skills that often appear together.
- Experience level per domain; city × domain counts; salary vs skills where salary is given.
- Ad lifetime once a last-seen date exists (T8).

**Caveat:** `scraped_date` is the first-seen date and NULL for 3,664 older rows, so trends are reliable only from ~October 2026.

## Doc edits (dated 2026-10-30)
- **`docs/MATCHING_ROADMAP.md`:** new section "Analyzer page (design since 2026-10-30)" with AN1–AN4 and the three sections. Build order: step 17 stays "API endpoint + analyzer page", now *after the slice* (AN1). Add `duration_ms` and `source` to the planned `SkillGrounding` columns. Change-log row.
- **`docs/BE_IMPLEMENTATION.md`:**
  - §1 timeline: analyzer moves to after the slice; the superseded row gets *until*.
  - §5.4: timing columns in the grounding cache.
  - §8: new `Jobs` timing columns as a planned data-model change (T8 link).
  - §9 change-log rows.
- **`frontend/FE_NOTES.md`:** add to L4 the design reference to the roadmap and "build after the slice". Change-log row.
- **`docs/ASSIST_LOG.md`:** T8 note, append only — "2026-10-30: extraction timing/date requested for the analyzer (AN2)".

## Verification
- Every new item carries 2026-10-30; nothing deleted; replaced timeline row has an *until* date.
- The analyzer design is consistent with P3 (in-memory cache in the slice; the analyzer only after `grounding.sqlite` exists) and with the 2026-10-26 CV privacy decision.

---

# Plan — Jobs tab, view 1: "Most required skills" (2026-10-30)

## Context
The user finds the Jobs-tab tables hard to read and not relevant to the thesis. The tab is redesigned **one view at a time**. This section settles view 1 only; the other views (slope, specificity, bundles, treemap, must-have, experience level) are decided later, one by one, and stay untouched until then.

## Decisions (user, 2026-10-30)
| # | Decision |
|---|---|
| J1 | **Chart only**: no table, no Chart/Table toggle. Exact numbers live in the bar labels and the tooltip. |
| J2 | **Horizontal bars**, ranked high → low: full skill name on the left in one line, bar to the right. |
| J3 | **Top 10** skills. |
| J4 | Axis = **% of postings**; label at the bar end = `24% · 412 jobs`. |
| J5 | **100% = postings with extracted skills** that match the filters (no failure marker, non-empty list). Not extracted / failed ads are left out. |
| J6 | Counted **by ESCO concept, once per job** ("Excel" and "MS Excel" in one ad count once). Shown with the short name (qualifier removed). |
| J7 | Skills **not in ESCO** (Docker, CI/CD) are included, counted by their cleaned name, with a small **"not in ESCO"** marker. |
| J8 | Filters: **Domain, Experience level, City, Period**. |

## Frontend (mock, Claude)
- **New `frontend/src/lib/components/analyzer/TopSkillsBars.svelte`**, replacing `ShareColumnChart.svelte` (deleted):
  - grid rows `[name | bar | label]`;
  - one teal hue for every bar (a ranking, not identities);
  - "not in ESCO" as a small outlined tag after the name, plus a hatched lighter bar, so it is never shown by color alone;
  - tooltip: full ESCO label, share, jobs, and how many postings the 100% is.
- **`JobsView.svelte`:**
  - filter row with Domain, Experience (labels from `EXPERIENCE_LABELS` in `lib/jobs.ts`), City and Period. Domain and city options come from `/api/filters` (layout data), so `analyzer/+page.svelte` also passes `cities`;
  - remove the table, the toggle, the sort state and `rows`/`maxJobs`;
  - subtitle: "% of N postings with extracted skills · filters";
  - "click to highlight" is removed: it only existed for the slope chart, which is decided later. The slope keeps its default highlight of the top 6 until then.
- **`analyzerMock.ts`:** `topSkills(filters)` returns `{ postings, skills: [{ concept, label, jobs, share, inEsco }] }`, top 10 by share; mock includes 2 unresolved skills (Docker, CI/CD). `topConcepts`/`ConceptRow` are removed if nothing else uses them.
- **`FE_NOTES.md`:** dated change-log row.

## Backend data path (user implements later, after batch grounding; recorded in docs)
1. Filter `Jobs` by `domain`, `experience_level`, `city` and `scraped_date` (period), with `available = 1` and extracted skills only → the 100%.
2. Per job: `json.loads(required_skills)` → each string → grounding cache (`data/cache/grounding.sqlite`, filled by the batch script) → concept key (ESCO URI, or `unresolved:<cleaned key>`). Make it a set per job.
3. Count jobs per key; share = count ÷ jobs in the set; top 10.
4. Label: ESCO preferred label from `esco/loader.py` (qualifier removed), or the cleaned string for unresolved; `inEsco` flag.
5. Endpoint (FastAPI, P4), e.g. `GET /api/analyzer/top-skills?domain=&level=&city=&period=` → `{ postings, skills: [...] }`. ~1.7k jobs × ~9 skills: fine in Python per request. Optional later: a rebuildable `JobSkill(slug, concept_key)` table in the cache DB.
6. **No ESCO hierarchy / "ESCO domain" data is needed** for this view (only for a future treemap).

## Docs (dated 2026-10-30)
- `docs/MATCHING_ROADMAP.md` → *Analyzer page* §3: view 1 spec (J1–J8) and the data path; change-log row.
- `docs/BE_IMPLEMENTATION.md` §9: change-log row (Analyzer design, view 1).

## Verification
- `npx svelte-check` (0 errors, 0 warnings) and `npx vite build` in `frontend/`.
- The rendered `/analyzer` contains 10 bars, `% · N jobs` labels, the "not in ESCO" marker on the mock unresolved skills, the four filters, and no table/toggle.
- Changing a filter changes the bars and the postings count in the subtitle.

---

# Plan — Analyzer: real data on top, previews grayed below (2026-10-30)

## Context
Only some analyzer views can be filled with trustworthy data today. The user's spec (pasted 2026-10-30, numbers verified against the DB) puts verified counts on top and moves everything else into a grayed "preview" section below the fold.

## Decisions (user, 2026-10-30)
| # | Decision |
|---|---|
| R1 | **Extraction tab, real:** (1) coverage: 3 KPI cards + a 100% segmented bar (extracted / waiting / no description / empty / failed), an inspection drawer for empty and failed ads, and a warning banner for ads processed with an empty description (T7); (2) skills-per-job histogram: bins 1–3 … 21+, median line, max-outlier badge with an ad link. |
| R2 | **Jobs tab, real:** (3) experience level ordered by career stage, NULL shown as coverage in the subtitle, "No experience" and "Entry" kept separate; (4) jobs per domain and per city, cross-filtered by click; domains with 0 extracted (Management) pinned at the bottom as queued; footnote that a multi-city ad is stored once. |
| R3 | **Everything else is a preview:** 48px gap, dashed divider, header "Pending grounding & time-series backfill (preview only)", opacity 0.45 + grayscale 80%, full colour on hover. |
| R4 | **Matching tab:** kept, fully in the preview style. |
| R5 | **Data:** the Jobs views and the histogram compute from `/api/jobs` (= the 1,757 extracted available ads). Coverage, the drawer, the warning and the queued counts come from a **new endpoint the user writes first**: `GET /api/analyzer/coverage`. Until it exists, those parts say so; no fake numbers. |

## Endpoint spec (backend, the user implements)
See `docs/MATCHING_ROADMAP.md` → *Analyzer page* → coverage endpoint.

## Frontend (Claude)
- `lib/api/fetchCoverage.ts`: a 404 shows the "endpoint not available yet" state.
- New components in `components/analyzer/`: `PreviewSection`, `CoverageCard`, `SkillsHistogram`, `ExperienceLadder`, `DomainCityCards`.
- Analyzer page fetches `/api/jobs` once and passes the list down; JobsView / ExtractionView / MatchingView rearranged.

## Verification
- svelte-check and the build pass.
- The rendered page shows 1,757-based numbers (levels 95/220/527/247/61 + 607 unspecified; cities 782/546/429; bins 324/465/358/195/141/141/133).
- Coverage shows the "endpoint not available yet" state.

---

# Plan — pre-grounded jobs, score every job at CV upload (2026-11-16)

## Context
The user wants every job card to show its score right after the CV upload, instead of clicking a job to see it. A read-only study on 2026-11-16 measured grounding all 9,219 distinct job keys at ~156 s cold (fuzzy ~17 ms per key), while scoring all 2,149 jobs takes milliseconds. Decision (G1–G7, `docs/MATCHING_ROADMAP.md` → *Pre-grounded jobs*): ground job skills ahead of time in GitHub Actions and store them in `Jobs`; at upload ground only the CV and compare. Backend written by the user; Claude does FE on request.

## Step 1 — saved exact + fuzzy grounding (open → done 2026-11-23)
- `Jobs` columns `grounded_skills` (JSON parallel to `required_skills`: key, status, concept/candidates, method, score) and `grounding_fingerprint` (hash of the `grounding` config + ESCO version).
- Repository: rows to ground (skills present, not `[]` / failure marker, column NULL or stale fingerprint); save; one bulk read for all available jobs.
- Batch service (`skill_grounding_service.py`, `python -m` entry): `json.loads` → `ground()` per skill → write both columns.
- `extract.yml`: after extraction, install `rapidfuzz==3.14.6` only, run the batch; the existing commit step commits the DB. Check the code on CI Python 3.11.
- First full run; **save the stats** (share per method, unresolved rate) for the before/after comparison.

## Step 2 — matching engine on the saved data (open → done 2026-11-23)
- CV side: parser takes the uploaded file (CV1), returns the dict, writes no CV files to `data/cv/`; CV grounding: keys found in the saved job results reuse them, the rest go through `ground()`; results stay in the session.
- Engine first testable with a hand-written CV dict in the parser's shape.
- Matrix (same concept or same key = 1.0, else 0) → Chamfer → `matcher_service.py` (scores for all jobs + detail for one job; takes a grounded CV object, G7).
- Endpoints: CV upload (returns a session id + scores) and match detail; ESCO index built at app startup.
- FE (Claude, on request): score on every card, sort by score, detail panel.

## Step 3 — embeddings + reground (open → in progress 2026-12-27, see the guide below)
- `embeddings.py` + step C (floor 0.80; candidates-only search for ambiguous keys).
- Fingerprint changes → the batch regrounds every row; compare the stats with step 1.

## Open (user decisions)
CV cache in memory or on disk; workflow step or separate workflow; scores in the upload response or a separate request; ambiguous skills in the matrix before step C; embeddings in Actions or locally; analyzer grounding timings. Listed in `BE_IMPLEMENTATION.md` §8.

## Verification
- `db-tester` (DB copy): every available job with skills gets `grounded_skills`; a second run changes nothing; a changed fingerprint regrounds; `[]` and failure-marker rows are skipped.
- `grounding-evaluator`: shares per method + timings.
- Time the CV upload end to end (target ≈ parse + 1 s).

---

# Guide — Embeddings, step C (2026-12-26)

Work on branch `BE-matching`. Backend code is written by the user; this section explains each step. Items marked *proposal* are not decided yet.

## Short version
1. `config.py`: make the model and cache folders absolute.
2. `embeddings.py` (new): text → vectors, plus the ESCO vectors saved in `data/cache/`.
3. `grounding.py`: exact → fuzzy → **embedding** → unresolved.
4. Hand-check the matches and settle the floor.
5. `similarity.py`: cosine for pairs that are not the same skill.
6. Switch it on in `config.json`, update `extract.yml`, reground every job, compare the stats.

Do them in this order. Each step has a check; do not go on until it passes.

## Background
- An **embedding** is a list of 384 numbers that represents the meaning of a text. Similar meanings give vectors that point in similar directions.
- **Cosine similarity** measures that direction. If vectors are normalized (length 1), cosine is just the dot product `a @ b`.
- Exact and fuzzy compare *letters*; embeddings compare *meaning* ("spreadsheet software" ↔ "use spreadsheets software").

## Measured on 2026-12-26 (available jobs, bge-small)
- 7,438 distinct job skills are not matched by exact or fuzzy. These are what step C works on.
- **Unrelated skills do not score near 0.** Cosine of 200,000 random pairs of job skills: median **0.54**, 95% are below 0.64, 99.9% are below 0.79. Example: docker ↔ payroll = 0.585.
- Related pairs: rest api ↔ rest apis = 0.949, docker ↔ kubernetes = 0.699.
- **Consequence:** the planned noise threshold of 0.35 filters almost nothing (0.005% of random pairs are below it). With raw cosine in the matrix, a requirement compared with 40 *random* skills already gets a best value of about 0.66, so an unrelated CV would score about 66%. See step 5.
- Only 16 distinct skills (41 occurrences) are *ambiguous*, so that part can wait.
- **The 0.80 floor accepts many wrong matches.** Best ESCO match for each of the 7,438 unmatched skills (14,045 occurrences):

  | Floor | Skills accepted (distinct) | Occurrences accepted | Impression from ~20 random samples per band (Claude, not hand-labelled) |
  |---|---|---|---|
  | 0.80 | 65.5% | 68.1% | 0.80–0.85: mostly wrong or only loosely related |
  | 0.85 | 37.0% | 43.3% | 0.85–0.90: mixed |
  | 0.90 | 13.8% | 20.5% | 0.90–0.95: mostly right |
  | 0.95 | 2.2% | 5.2% | above 0.95: almost all right |

- Wrong matches above 0.80: docker → *dock operations* (0.898), erp → *SAP R3* (0.887), c → *Objective-C* (0.863), outlook → "outlook time" (0.878, though its concept is acceptable), word → *identify new words* (0.808), ppap → *LDAP* (0.801), iso 27000 → "iso 14000" (0.817).
- Right matches: microsoft word → *use word processing software* (0.954), inventory management → *manage inventory* (0.956), autocad → *CAD software* (0.961), payroll processing → *manage payroll* (0.877), seo → *search engine optimisation* (0.841).
- Right and wrong overlap between 0.84 and 0.90, so no single floor separates them. *Proposal → decided 2026-12-27 (user):* floor **0.90**, plus the planned overrides / acronym list for the most frequent skills below it (excel, powerpoint, seo, docker, erp).
- Digit rule: 72 of the 4,875 skills accepted at 0.80 have different numbers from their match.
- Speed on this PC (4 threads): encoding all 99,873 ESCO keys took **10 minutes** (once), encoding the 7,438 skills 28 s, one search 8 ms.

## Step 1 — absolute folders (`matching/config.py`)
- **Why:** `model_folder` and `cache_folder` are relative, so starting Python from another folder downloads a second copy of the model.
- **Do:** in `get_config()`, next to the existing `data_folder` line and **after** the fingerprints are made, do the same for both folders:
  ```python
  config["model"]["model_folder"] = PROJECT_ROOT / config["model"]["model_folder"]
  ```
- Also add a `"model"` group to `REQUIRED_KEYS` (`name`, `revision`, `model_folder`, `cache_folder`).
- **Check:** `get_config()["grounding_fingerprint"]` is still `EF0-ec052223`, and both folders print as full paths.

## Step 2 — `matching/embeddings.py` (new file)
Three small functions.

**2a. `get_model()`** → the loaded model, cached with `@lru_cache(maxsize=1)` because loading takes seconds.
```python
SentenceTransformer(name, revision=revision, cache_folder=str(model_folder), device="cpu")
```
- Import `SentenceTransformer` **inside** the function. The import is slow, and this way exact + fuzzy still work where torch is not installed (GitHub Actions today).
- The first call downloads the model into `data/models/`.

**2b. `encode(texts)`** — input: list of strings; output: numpy array of shape `(len(texts), 384)`.
```python
get_model().encode(texts, batch_size=128, normalize_embeddings=True)
```
- `normalize_embeddings=True` is what makes the dot product equal the cosine.
- Always encode the **simplified key** (`qualifier_remover(skill)`), on both sides. The ESCO index holds simplified keys.
- Do not add bge's "Represent this sentence…" prefix: it is meant for short query → long passage, and here both sides are short.

**2c. `esco_vectors()`** → `(keys, matrix)`: the ~100,000 index keys and their vectors, cached with `lru_cache`.
- **Input:** `list(index_lookup_table())`.
- **Save:** `np.save` for the matrix (about 150 MB) and a JSON file for the keys, in `data/cache/` (create the folder if missing).
- **Row `i` of the matrix must belong to `keys[i]`.** Save both together, and when loading, compare the saved keys with the current index. If they differ, rebuild.
- Put the ESCO version and the first characters of the model revision in the file name, so another model never reuses old vectors.
- The first build takes about 10 minutes; later loads are quick. Test the function with the first 1,000 keys before building all of them.

**Check**
- `encode(["python"]).shape` is `(1, 384)`, and the vector's dot product with itself is about 1.0.
- `encode(["rest api"]) @ encode(["rest apis"]).T` is about 0.95.
- The second start loads the saved files instead of encoding again.

## Step 3 — `embedding_match(skill)` in `matching/grounding.py`
- **Input:** a skill string. **Output:** a `MatchResult`, like `fuzzy_match`.
- **Flow:** key → vector → compare with all ESCO vectors → best row → floor → concept.
  ```python
  scores = matrix @ encode([key])[0]   # one cosine per ESCO key
  best = int(scores.argmax())
  ```
- Best cosine below `embedding_floor` → `status="not found"`.
- Otherwise look up `table[keys[best]]["uris"]`: one URI → `match`; several → `ambiguous` with sorted candidates, exactly as in `fuzzy_match`.
- Set `method="embedding"`. Store `score` as `round(float(cosine) * 100, 1)`: exact and fuzzy use 0–100, and a numpy number would break `json.dumps` in the batch.
- *Proposal:* reuse the digit rule from `fuzzy_match`, so "iso 9001" can never match "iso 14001".

**In `ground()`**: after fuzzy returns "not found", try the embedding step only if `"embedding"` is in `config["grounding"]["methods"]`. Leave exact and fuzzy as they are. If exact returns *ambiguous*, keep it ambiguous for now.
- *Later, for ambiguous keys:* compare with each candidate's **preferred label**, not with the index keys. The key is identical to a label of every candidate, so all of them would score 1.0.

**Check**
- "python" is still `exact`; "spreadsheet software" resolves to a spreadsheet concept.
- An invented word such as "qwxzv" stays unresolved. If it does not, note its score for step 4.
- With `methods` = exact, fuzzy the results are the same as before.

## Step 4 — check the floor by hand
- Ground the 100 most frequent unresolved skills and print: skill, best ESCO key, cosine.
- Mark each right or wrong, and see at which cosine the wrong ones start. Precision matters more than coverage: a wrong concept can give a wrong 1.0 in the matrix, while an unresolved skill can still match by key or cosine.
- Save the table: it is evidence for the thesis (threshold chosen on data).
- Start from the measurements above: compare the floors 0.80, 0.85 and 0.90. The floor is part of the fingerprint, so settle it before step 6.
- Acronyms (ERP, SEO, FMEA) are the known weak spot; they are handled later by the acronym list.

## Step 5 — cosine cells in `matching/similarity.py`
- **Rule:** same concept or same key → 1.0 (unchanged). Otherwise → cosine of the two keys, or 0 if it is below the noise threshold.
- *Proposal:* noise threshold **0.75–0.80** instead of 0.35 (see the measurements), in `config.json` under a new `similarity` group, tuned later on the evaluation set. *(2026-12-27: a test with synthetic CVs points to **0.70** instead, see `BE_IMPLEMENTATION.md` §11.6; not decided.)* *(Later on 2026-12-27: implemented with 0.70 in `config.json`; confirmation on the evaluation set open.)* Trade-off: at 0.80, docker ↔ kubernetes (0.70) counts as 0.
- **Where the vectors come from:** build one dictionary `key → vector` for all job keys once, encoded in batches. Then for each job:
  ```python
  cosines = job_vectors @ cv_vectors.T   # rows = requirements, columns = CV skills
  ```
- Do **not** call `encode` inside `cell()`: that runs the model once per pair, and there are hundreds of thousands of pairs per CV.
- `matcher_service.py` needs those job vectors at startup or at the first upload. Save them in `data/cache/` like the ESCO vectors, and encode only keys that are new.
- `chamfer.py` needs no change. `report.py` still works because values below the threshold are 0, so they are listed as missing.

**Check**
- Identical skill lists → 100. A CV from an unrelated field → close to 0, **not** 60.
- Time one upload: without the LLM call, scoring all jobs should stay around a second.

## Step 6 — switch on and reground
1. **Test on a copy of the database first** and save the output: shares per method, before and after. Baseline (2026-11-23): 18.2% match, 0.2% ambiguous, 81.6% not found.
2. `config.json`: `"methods": ["exact", "fuzzy", "embedding"]`. The fingerprint becomes `EFM-…`, so every job is regrounded by the next batch run.
3. **`extract.yml` must change in the same merge.** It installs only `rapidfuzz`; without torch the grounding step fails every day, and because of `continue-on-error` the run still looks green while new jobs get no scores. Install `requirements-matching.txt`, and use `actions/cache` for `data/models` and `data/cache` so they are not rebuilt daily.
4. Merge, then start the extraction workflow by hand. Let **Actions** write the regrounded database, not your PC: the file is binary, so two versions cannot be merged.

*Open since 2026-11-16, needs a decision before step 6:* embeddings in Actions (recommended above) or only locally. → *2026-12-27: `extract.yml` is prepared for Actions; not run yet.*

## Common problems
- **Everything scores 0.5–0.7:** normal for this model; only the ranking and a high threshold mean something.
- **`Object of type float32 is not JSON serializable`:** convert with `float()`.
- **Matches make no sense:** `keys` and matrix rows are out of step; delete the vector files in `data/cache/` and rebuild.
- **Results do not change after an edit:** `_ground_cache` and `lru_cache` live until Python restarts.
- **The model downloads again:** `cache_folder` was not passed, or step 1 is missing.

## Progress
- [x] Step 1 — absolute folders — done 2026-12-26
- [x] Step 2 — `embeddings.py` — done 2026-12-27
- [x] Step 3 — embedding step in `ground()` — done 2026-12-27
- [ ] Step 4 — floor checked by hand — floor set to 0.90 on 2026-12-27; hand-labelled table still open
- [x] Step 5 — cosine cells — done 2026-12-27 (noise threshold 0.70, `tests/test_similarity.py`)
- [ ] Step 6 — jobs regrounded, before/after stats saved — in progress 2026-12-27: config switched on, `extract.yml` prepared; open: test on a DB copy, merge, first workflow run, stats

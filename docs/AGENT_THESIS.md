# Agent thesis notes

Claude's notes behind the numbers in [thesis.md](thesis.md), which holds the author's own notes. Nothing is overwritten: a recalculation adds a new dated column and keeps the old one.

## Values

| ID | Value | Used in | 2026-12-28 | Next recalculation |
|---|---|---|---|---|
| M1 | Average skills per entry-level IT ad | Motivation | **13** (13.4) | |
| M2 | Median skills per entry-level IT ad | Motivation | **11** | |
| M3 | Entry-level IT ads asking for at least 1 year of experience | Motivation | **26%** (12 of 46) | |
| M4 | Different skills found in only one entry-level IT ad ("most of them") | Motivation *(removed and added back 2026-12-28, by the author; depends on sample size, see below)* | **82%** (356 of 434) | |
| M5 | Share of a typical entry-level IT ad's skills covered by the 20 most common skills | Motivation *(added and removed 2026-12-28)* | **17%** (19% before the tie rule below) | |
| M6 | Skills per average entry-level IT ad that are among the 20 most common | Motivation *(since 2026-12-28)* | **3** (2.6 of 13.4) | |
| F1 | Entry-level IT ads listing 15 or more skills (chart) | Motivation *(since 2026-12-28)* | **one in three** (15 of 46, 33%) | |
| F2 | Minimum experience asked for: none stated / 1 year / 2 years or more (chart) | Not used *(added to and removed from Motivation 2026-12-28)* | **74% / 13% / 13%** (34 / 6 / 6 ads) | |
| F3 | **Fig. 2 in the thesis:** share of all skill mentions covered by the most common skills (title and chart) | Motivation *(since 2026-12-28)* | **top 20: 20%** (19.6%); 87 skills (20%): **44%**; gap to 80/20: **36%** | |
| | Sample size | | 46 ads | |

## Sample (2026-12-28)

- **Source:** bestjobs.eu ads for Timișoara, Bucharest and Brașov, in `data/jobs/JobsDatabase.sqlite`, table `Jobs`.
- **Snapshot:** `origin/master`, commit `3027a59` (2026-12-27), 8,907 ads. The copy on the `BE-matching` branch is older.
- **Filter:** `domain_name = 'IT'`, `experience_level = 'Entry'`, and `required_skills` present, not empty and not marked as failed.
- **Result:** 46 of 73 ads (26 were waiting for skill extraction, 1 had no skills): Bucharest 20, Timișoara 19, Brașov 7.
- Expired ads are included; 17 of the 46 were still available.
- **"Fără" ads are excluded.** In IT that label covers senior roles such as *Head of Digitalization*, and 17 of 28 ask for at least 2 years. With them included (74 ads): average 12.1, median 10, experience 39%.

## Calculation

**M1, M2.** The skills are the ones the LLM extracted from each description. Each is normalized with `qualifier_remover` (`backend/matching/normalization.py`: lower case, trailing brackets removed) and counted once per ad. M1 and M2 are the mean and median of those counts.

**M4.** Same normalized skills: the share of different skills that appear in exactly one of the 46 ads. Counted by mentions it is 58% (356 of 616), so "most" holds both ways. Different spellings of one skill are not fully merged, which raises it somewhat.

**M4 depends on the sample size** *(noted 2026-12-28, raised by the author)*. The fewer the ads, the more skills appear only once, so 82% must not be presented as a fact about the market:

| Sample | Skills in only one ad | Top 20 skills' share of mentions |
|---|---|---|
| 46 Entry IT ads | 82% | 20% |
| 46 random IT ads (mean of 300 draws) | 84% | 15% |
| All 977 IT ads with skills | 67% | 13% |

The top-20 share changes much less with size, so it is the safer way to show scattered demand. M1–M3 do not drift with size in the same way, but they are imprecise at 46 ads: the 95% interval for M3 is about 16–40%.

**M5** *(since 2026-12-28)*. For each ad: how many of its skills are among the 20 most common, divided by its number of skills; M5 is the median over the ads. Skills must have the same normalized name, so different spellings lower it somewhat.

| Ads | Top 20 taken from | Median covered |
|---|---|---|
| 46 Entry IT | the same 46 ads | 17% |
| 46 Entry IT | the other 45 ads, for each ad | 14% |
| 46 Entry IT | all 977 IT ads | 11% |
| All 977 IT | the same 977 ads | 9% |

**Tie rule** *(2026-12-28)*: skills named in the same number of ads are ordered alphabetically. It matters: eight skills tie for the last four places in the top 20. Over the 70 possible choices M5 runs from 15% to 22%, and 6 of them reach 20% or more. The first figures here (19% and 13%) and the claim that "less than 20%" always holds came from an unfixed order and were wrong.

**M6** *(since 2026-12-28)*. Mentions of the 20 most common skills divided by the number of ads. Ties cannot change it: an average ad has 2.6 of the 20 most common skills among its 13.4 (121 of 616 mentions); for the top 10 it is 1.6.

**F1.** The chart is `docs/figures/skills_per_ad.svg`, drawn by `docs/figures/skills_per_ad.py` from the same ads and the same counting as M1 and M2. The bars, median, average and "15 of 46" come from the database. The figure title is "Skills per listing" *(since 2026-12-28; before: "One in three entry-level ads lists 15 or more skills")*, so it no longer changes with the data. The number of ads in the label ("?46 ads") is text in `thesis.md` and has to be updated by hand.

**F2.** The chart is `docs/figures/experience.svg`, drawn by `docs/figures/experience.py`. Its counts are the M3 ads below, split by the minimum they state ("1–2 years" counts as 1). "No minimum year stated" includes ads that ask for experience without a number, for less than a year, or only as an advantage. M3 is read by hand, so the counts are typed at the top of the script.

**F3 (Fig. 2 in the thesis).** The chart is `docs/figures/skill_coverage.svg`, drawn by `docs/figures/skill_coverage.py`. Skills are sorted from most to least common and their mentions added up; each point is that sum divided by all 616 mentions (one mention = one skill in one ad). The curve turns straight where the skills named in only one ad begin (after skill 78). The gap is 80% − 44% = 36 percentage points, at 20% of the skills (87 of 434).
- **Dashed line:** not data. It is the Pareto curve on which 20% of the skills cover 80% of the mentions: share = (k / 434) ^ (ln 0.8 / ln 0.2).
- **By hand in `thesis.md`:** the ?20% in the title and the ?46 in the label. Everything inside the image comes from the database.
- **The gap depends strongly on sample size**, like M4 *(measured 2026-12-28 on random IT ads of all levels, mean of 100 draws)*. It must not be read as a fixed property of the market:

| IT ads | Covered by 20% of the skills | Gap to 80% | Top 20 skills cover | Skills in one ad |
|---|---|---|---|---|
| 46 | 39% | 41% | 15% | 85% |
| 100 | 46% | 34% | 14% | 80% |
| 200 | 52% | 28% | 13% | 76% |
| 400 | 58% | 22% | 13% | 72% |
| 977 (all) | 66% | 14% | 13% | 67% |

**F3 check** *(2026-12-28)*. A separate recount in plain SQL (only trimmed and lower-cased names) gave the same 46 ads, 434 skills, 616 mentions, 19.6%, 43.7% and 356. The lines read back from the image match the database. Share of mentions covered by the top 20% of skills in the real data, all levels unless stated: IT Entry 44%, all IT 66%, the other eight domains 34% to 67%, all 4,981 ads together 66%. **No group reaches 80%**, so "80% expected" is the 80/20 rule of thumb, not something these data suggest.

**M3.** The script lists every ad whose text contains a number of years, and a person or Claude reads the context.
- **Counted:** at least 1 year of work experience stated as a requirement, even if exceptions are possible.
- **Not counted:** experience given as an advantage, less than 1 year, years of study, company history, contract length, or "experience" without a number.

### Ads counted for M3 (2026-12-28)

| Slug | Company | Asks for |
|---|---|---|
| `technical-support-specialist-150` | Nagarro | 1–2 years |
| `react-developer-100` | UPFIT | min. 1 year |
| `react-mobile-developer-1` | UPFIT | min. 1 year (same text as the ad above) |
| `l1-tech-support-engineer` | Confidențial | at least 1 year |
| `technical-support-specialist-level-1-bilingual-german-speaking-bucharest` | SOTI | 1–2 years, exceptions possible |
| `customer-product-engineer-emea` | ALCHEMY | 1+ years |
| `web-developer-php-mysql-mid-senior` | UPfit.cloud | 2–3 years |
| `web-developer-php-mysql-10` | UPfit.cloud | 2–3 years |
| `jonctor-fo-3` | GAUSS | min. 2 years |
| `administrator-retea-desktop-suport-delivery-retea` | CEC Bank | 3 years of work, 2 in the field |
| `project-product-manager-1` | Lucy Group | 3+ years |
| `data-scientist-ai-for-demand-forecasting-m-f-d` | AUMOVIO | at least 5 years |

Six ask for a minimum of 1 year and six for 2 or more. Without the repeated UPFIT ad, M3 is 11 of 45 (24%).

Read but not counted: `analist-baza-de-date-erp-si-it-4` and `hospital-care-complaint-specialist-1-year-timis` (advantage), `software-engineer-intern-8` (university year), `junior-site-reliability-engineer-2` (6+ months).

## Limits

- 46 ads from one site and three cities is a small sample: always state n.
- It is one snapshot. It shows the current level, not that requirements have risen.
- The LLM extracts required and nice-to-have skills alike, so ads "list" skills rather than "require" them.
- "Entry" is the label given on bestjobs.eu; at least one such ad has "Mid-Senior" in its title.

## How to recalculate

1. Use the newest database from `master` and note its commit and date.
2. Save the script below outside the project and run it from the project root: `.venv\Scripts\python.exe -X utf8 <script> <database>`.
3. Read the ads it lists and apply the M3 rules.
4. Redraw the chart: `.venv\Scripts\python.exe docs/figures/skills_per_ad.py <database>`, and update the number of ads in the Fig. 1 label. Do the same with `docs/figures/skill_coverage.py` (Fig. 2) and compare its title with the share it prints. For F2, type the new M3 counts into `docs/figures/experience.py` and run it.
5. Fill in a new dated column in *Values*, add a new dated sample and ad list, then give the author the new values for `thesis.md`.

```python
import json, re, sqlite3, statistics, sys
from collections import Counter
sys.path.insert(0, ".")
from backend.matching.normalization import qualifier_remover

db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
rows = db.execute("""SELECT slug, description, required_skills FROM Jobs
    WHERE domain_name = 'IT' AND experience_level = 'Entry' AND required_skills IS NOT NULL
    AND required_skills NOT IN ('[]', '["__EXTRACTION_FAILED__"]')""").fetchall()
skills = [{qualifier_remover(s) for s in json.loads(r[2])} - {""} for r in rows]
counts = [len(s) for s in skills]
ads_per_skill = Counter(k for s in skills for k in s)
print("in one ad", sum(n == 1 for n in ads_per_skill.values()), "of", len(ads_per_skill), "skills,", sum(counts), "mentions")
print("top 20 skills per average ad", round(sum(sorted(ads_per_skill.values(), reverse=True)[:20]) / len(rows), 1))
top = set(sorted(ads_per_skill, key=lambda k: (-ads_per_skill[k], k))[:20])
print("covered by top 20, median %", round(statistics.median(100 * len(s & top) / len(s) for s in skills)))
print("ads", len(rows), "average", round(statistics.mean(counts), 1), "median", statistics.median(counts))

years = re.compile(r"\b(\d+\+?(\s*[-–]\s*\d+)?|one|two|three|four|five|un|doi|trei|patru|cinci|several|câțiva)"
                   r"\s*(\(\w+\)\s*)?\+?\s*(de\s+)?(years?|yrs|ani|an)\b", re.I)
for slug, text, _ in rows:
    text = " ".join((text or "").split())
    for m in years.finditer(text):
        print(slug, "|", text[max(0, m.start() - 75):m.end() + 65])
```

## Notes on the motivation draft (2026-12-28)

- "The barrier has risen significantly" and its cause (AI, frameworks) need a published source: this data is one snapshot.
- "One or even two years" understates M3: 6 of the 12 ads ask for 2 or more. "At least one year" is accurate.
- "Junior-labelled": the site's label is "Entry".
- State the sample size (46 ads).

## Other results (2026-12-28)

Same snapshot and skill counting. "Both" means the labels Entry and Fără together.

| | All domains, both | IT, both | IT, Entry |
|---|---|---|---|
| Ads | 620 | 74 | 46 |
| Average / median skills | 6.7 / 5 | 12.1 / 10 | 13.4 / 11 |
| Middle half of ads | 3–9 | 8–15 | 8–17 |
| Minimum / maximum | 1 / 39 | 2 / 39 | 2 / 39 |
| Different skills / mentions | 2,485 / 4,168 | 646 / 894 | 434 / 616 |
| Top 20 skills' share of mentions | 14% | 16% | 20% |
| Skills needed for 80% of mentions | 1,652 | 468 | 311 |
| Skills in only one ad | 78% | 84% | 82% |
| Ask for at least 1 year | 139 (22%) | 29 (39%) | 12 (26%) |
| Ask for at least 2 years | 67 (11%) | 23 (31%) | 6 (13%) |

- **No 80/20 split:** demand is a long, scattered tail. Different spellings of one skill are not fully merged, which exaggerates this somewhat.
- **Entry share of IT:** 111 of 1,690 IT ads (6.6%) are labelled Entry (73) or Fără (38). Another 335 have no label.

Skill categories in IT, as share of mentions (sorted by hand, approximate):

| Category | Both | Entry |
|---|---|---|
| Languages & core CS | 19% | 24% |
| Networking, systems, security & hardware | 27% | 24% |
| Business software | 18% | 14% |
| Frameworks & developer tools | 8% | 11% |
| Cloud & DevOps | 10% | 10% |
| AI & machine learning | 6% | 6% |
| Methods, domain & other | 13% | 10% |

At least one cloud or AI skill: 38 of 74 ads (51%), or 27 of 46 (59%).

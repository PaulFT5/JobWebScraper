# Chapter I. Introduction

## 1.1 Motivation

Accelerated by the rise of AI and the rapid turnover of modern frameworks, the barrier for entry-level IT jobs has risen significantly. An analysis of current job listings shows that entry-level roles list an average of ?13 skills (median of ?11), as shown in Fig. 1. On top of that, ?26% of junior-labelled postings fall into the experience paradox: asking for one or even two years of prior experience.

Demand is heavily fragmented: out of the ?13 skills an entry-level ad lists on average, only about ?3 belong to the 20 most common skills, and ?82% of all skills appear once (Fig. 2). Without an objective way to see where they stand beyond their university curriculum, students are forced to guess which industry trends to chase, which creates a clear need for a realistic, data-driven matching and analysis tool on the current job market.

Starting as a curiosity about the IT market in Romania, the aim of this project became to uncover market trends, provide users with realistic, standardized data on skills and identify the skill gaps that most impact their employability, all integrated into a modern, intuitive graphical interface.

**Skills per listing**

![Number of entry-level IT ads by how many skills each one lists, with the median and the average](figures/skills_per_ad.svg)

**Fig. 1.** Number of skills listed per entry-level IT ad (?46 ads)

**The top 20 skills cover only ?20% of what ads list**

![Share of all skill mentions covered by the most common skills, compared with an ideal 80/20 curve](figures/skill_coverage.svg)

**Fig. 2.** Share of all skill mentions covered, from the most to the least common skill (?46 entry-level IT ads). The dashed line is a theoretical reference, not data.

## 1.2 Proposed Solution

To address the high volume of listings and fragmentation across terminology, this project proposes a full end-to-end pipeline that turns raw job postings into standardized skills for clear CV-to-job match scores. The pipeline works in 5 stages:

1. **Collection:** An automatic workflow that runs weekly and searches for new job listings, finding raw and relevant data such as description, experience, salary, location etc.
2. **Extraction:** A daily workflow processes batches of 90 job descriptions (scoped to the free tier Groq API) and extracts skills into a structured JSON format. The same large language model (LLM) extracts the skills from the user's CV when it is uploaded.
3. **Standardization:** Each extracted skill is mapped to the ESCO (European Skills, Competences, Qualifications and Occupations) taxonomy using a three-step fallback: exact name match, spelling similarity, and semantic meaning.
4. **Comparison:** For every skill listed in a job ad, the system identifies the closest corresponding skill in the user's CV and aggregates the matches into a single compatibility score.
5. **Presentation:** Compatibility scores, identified skill gaps, and aggregated market analytics are displayed in a modern, intuitive web interface.

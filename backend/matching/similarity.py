"""Similarity between grounded skills.

Both sides (job requirements and CV skills) are lists of MatchResult dicts,
the format stored in Jobs.grounded_skills and produced by asdict(ground(skill)).
"""


def cell(job_entry, cv_entry, cosine=0.0, noise=1.0):
    """1.0 if the two skills are the same, else their cosine, or 0.0 below the noise threshold.

    Same = same ESCO concept, or (when a concept is missing on either side,
    e.g. unresolved or ambiguous) the same normalized key.
    """
    job_concept, cv_concept = job_entry.get("concept"), cv_entry.get("concept")
    if job_concept and job_concept == cv_concept:
        return 1.0

    job_key, cv_key = job_entry.get("simplified_key"), cv_entry.get("simplified_key")
    if job_key and job_key == cv_key:
        return 1.0

    return min(cosine, 1.0) if cosine >= noise else 0.0


def build_matrix(job_entries, cv_entries, cosines=None, noise=1.0):
    """Rows = job requirements, columns = CV skills; values from cell().

    cosines: same shape, similarity of every pair (None = only identical skills count).
    """
    if cosines is None:
        return [[cell(job, cv) for cv in cv_entries] for job in job_entries]
    return [
        [cell(job, cv, cosine, noise) for cv, cosine in zip(cv_entries, row)]
        for job, row in zip(job_entries, cosines)
    ]

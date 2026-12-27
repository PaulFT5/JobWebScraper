"""Matcher: score one uploaded CV against every available job; detail for one job.

The grounded CV lives in memory only (session-only rule): it is never written to disk.
"""
import json
import uuid

from backend.cv_parser.parser import parse_cv_pdf
from backend.database.connection import database_connect
from backend.database.repositories.jobGroundingRepository import get_grounded_available_jobs
from backend.matching.config import get_config
from backend.matching.cv_grounding import ground_cv
from backend.matching.embeddings import (
    embeddings_enabled, encode, esco_vectors, get_model, skill_vectors, stack_vectors,
)
from backend.matching.grounding import get_table
from backend.matching.metrics.chamfer import chamfer
from backend.matching.report import make_report
from backend.matching.similarity import build_matrix
from backend.services.llm_output_validator import MalformedJSONError

MAX_SESSIONS = 50
_sessions = {}  # session id -> {"names": [...], "tiers": [...], "entries": [...], "vectors": array or None}


def load_jobs():
    cursor, conn = database_connect()
    try:
        return get_grounded_available_jobs(cursor)
    finally:
        conn.close()


def parse_with_retry(pdf_bytes):
    """The LLM sometimes returns an empty reply (token limit); one retry is usually enough."""
    try:
        return parse_cv_pdf(pdf_bytes)
    except MalformedJSONError:
        return parse_cv_pdf(pdf_bytes)


def remember(session):
    while len(_sessions) >= MAX_SESSIONS:
        _sessions.pop(next(iter(_sessions)))  # drop the oldest
    session_id = uuid.uuid4().hex
    _sessions[session_id] = session
    return session_id


def warm_up():
    """Load everything the first CV upload needs, so that upload is not slow."""
    get_table()
    if embeddings_enabled():
        get_model()
        esco_vectors()
        skill_vectors(entry["simplified_key"] for *_, grounded in load_jobs() for entry in json.loads(grounded))


def cv_vectors(entries):
    """One row per CV skill, kept in the session only (never saved); None when embeddings are off."""
    if not entries or not embeddings_enabled():
        return None
    keys = [entry["simplified_key"] for entry in entries]
    texts = sorted({key for key in keys if key})
    return stack_vectors(keys, dict(zip(texts, encode(texts))) if texts else {})


def score_job(job_entries, session, vectors):
    """One job against the CV -> (score, best CV skill per requirement)."""
    cosines = None
    if job_entries and session["vectors"] is not None:
        job_matrix = stack_vectors([entry["simplified_key"] for entry in job_entries], vectors)
        cosines = (job_matrix @ session["vectors"].T).tolist()
    noise = get_config()["similarity"]["noise_threshold"]
    return chamfer(build_matrix(job_entries, session["entries"], cosines, noise))


def job_vectors(jobs, session):
    """Vectors of every skill in the given jobs ([entries, ...]); {} when embeddings are off."""
    if session["vectors"] is None:
        return {}
    return skill_vectors(entry["simplified_key"] for entries in jobs for entry in entries)


def match_cv(pdf_bytes):
    """PDF bytes -> {"session_id", "skills": [{name, tier, status}], "scores": {"source/slug": score}}."""
    cv = parse_with_retry(pdf_bytes)
    names, tiers, entries = ground_cv(cv)
    session = {"names": names, "tiers": tiers, "entries": entries, "vectors": cv_vectors(entries)}
    session_id = remember(session)

    jobs = [(source, slug, json.loads(grounded)) for source, slug, _, grounded in load_jobs()]
    vectors = job_vectors([job_entries for *_, job_entries in jobs], session)

    scores = {}
    for source, slug, job_entries in jobs:
        score, _ = score_job(job_entries, session, vectors)
        if score is not None:
            scores[f"{source}/{slug}"] = score

    skills = [
        {"name": name, "tier": tier, "status": entry["status"]}
        for name, tier, entry in zip(names, tiers, entries)
    ]
    return {"session_id": session_id, "skills": skills, "scores": scores}


def match_detail(session_id, source, slug):
    """Report for one job, or None if the session or the job is unknown."""
    session = _sessions.get(session_id)
    if session is None:
        return None

    for job_source, job_slug, required_skills, grounded_skills in load_jobs():
        if job_source == source and job_slug == slug:
            job_entries = json.loads(grounded_skills)
            score, best = score_job(job_entries, session, job_vectors([job_entries], session))
            return make_report(json.loads(required_skills), session["names"], score, best)
    return None

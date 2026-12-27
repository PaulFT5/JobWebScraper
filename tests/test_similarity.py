"""Cosine cells, noise threshold and matcher scoring. No network, no LLM, no real DB, no model:
vectors are small hand-made ones, so every expected value can be checked by hand."""
from unittest import mock

import numpy as np

from common import check, summary

from backend.matching import embeddings
from backend.matching.config import get_config
from backend.matching.metrics.chamfer import chamfer
from backend.matching.similarity import build_matrix, cell
from backend.services import matcher_service as svc


def entry(key, concept=None):
    return {"simplified_key": key, "concept": concept, "status": "match" if concept else "not found"}


def vec(*values):
    row = np.zeros(384, dtype=np.float32)
    row[:len(values)] = values
    return row / np.linalg.norm(row)


# --- cell -------------------------------------------------------------------
check("S1", "same concept is 1.0 even with a low cosine", cell(entry("a", "C1"), entry("b", "C1"), 0.1, 0.7) == 1.0, "")
check("S2", "same name is 1.0 without ESCO", cell(entry("docker"), entry("docker"), 0.1, 0.7) == 1.0, "")
check("S3", "cosine above the threshold is kept", cell(entry("a"), entry("b"), 0.82, 0.7) == 0.82, "")
check("S4", "cosine equal to the threshold is kept", cell(entry("a"), entry("b"), 0.7, 0.7) == 0.7, "")
check("S5", "cosine below the threshold is 0", cell(entry("a"), entry("b"), 0.699, 0.7) == 0.0, "")
check("S6", "rounding above 1 is capped", cell(entry("a"), entry("b"), 1.0000001, 0.7) == 1.0, "")
check("S7", "two empty skills never match", cell(entry(None), entry(None), 0.0, 0.7) == 0.0, "")
check("S8", "without cosines only identical skills count", build_matrix([entry("a"), entry("b")], [entry("a")]) == [[1.0], [0.0]], "")

# --- worked example: 1.0 + 0.8 + 0 over 3 requirements = 60 ------------------
JOBS = {"excel": vec(1), "rest apis": vec(0, 0.8, 0.6), "payroll": vec(0, 0, 0, 1)}
CV = {"ms excel": vec(0, 0, 0, 0, 1), "rest api": vec(0, 1)}
job = [entry("excel", "X"), entry("rest apis"), entry("payroll")]
cv = [entry("ms excel", "X"), entry("rest api")]

with mock.patch.object(svc, "encode", lambda texts: np.stack([CV[t] for t in texts])):
    vectors = svc.cv_vectors(cv)
    empty_cv = svc.cv_vectors([])
    blank_cv = svc.cv_vectors([entry(None)])
session = {"entries": cv, "vectors": vectors}
score, best = svc.score_job(job, session, JOBS)
check("M1", "score of the worked example", score == 60.0, f"score={score}")
check("M2", "best CV skill per requirement", [c for _, c in best] == [0, 1, None], f"best={best}")
check("M3", "job without skills has no score", svc.score_job([], session, JOBS)[0] is None, "")
check("M4", "CV without skills scores 0", empty_cv is None and svc.score_job(job, {"entries": [], "vectors": None}, {})[0] == 0.0, "")
check("M5", "blank CV skill matches nothing", svc.score_job(job, {"entries": [entry(None)], "vectors": blank_cv}, JOBS)[0] == 0.0, "")

off = {**get_config(), "grounding": {**get_config()["grounding"], "methods": ("exact", "fuzzy")}}
with mock.patch.object(embeddings, "get_config", lambda: off):
    vectors_off = svc.cv_vectors(cv)
    score_off = svc.score_job(job, {"entries": cv, "vectors": vectors_off}, {})[0]
check("M6", "embeddings off: no model call, only identical skills count", vectors_off is None and score_off == 33.3, f"score={score_off}")

# --- order and extra skills ---------------------------------------------------
extra = {"entries": cv + [entry("cooking")], "vectors": np.vstack([vectors, vec(0, 0, 0, 0, 0, 1)])}
check("M7", "extra CV skills never lower the score", svc.score_job(job, extra, JOBS)[0] == score, "")
check("M8", "chamfer unchanged for an identity matrix", chamfer([[1.0, 0.0], [0.0, 1.0]])[0] == 100.0, "")

raise SystemExit(summary())

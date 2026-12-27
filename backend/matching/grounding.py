import time

from dataclasses import replace
from rapidfuzz import process, fuzz
from functools import lru_cache
from backend.matching.config import get_config
from backend.matching.embeddings import esco_vectors, encode
from backend.matching.esco.index import index_lookup_table, exact_match
from backend.matching.match_result_object import MatchResult
from backend.matching.normalization import qualifier_remover
import re


def fuzzy_match(skill, table=None):
    config = get_config()
    threshold = config["grounding"]["fuzzy_threshold"]
    gap = config["grounding"]["gap_acceptance_min"]
    min_len = config["grounding"]["fuzzy_min_length"]

    if table is None:
        table = index_lookup_table()
        valid_keys = build_valid_keys(min_len)
    else:
        valid_keys = [k for k, v in table.items() if len(k) >= min_len]

    key = qualifier_remover(skill or "")
    not_found = MatchResult(status="not found", simplified_key=key, method="fuzzy")

    if not key or len(key) < min_len:
        return not_found

    cutoff = threshold - gap
    results = process.extract(
        key,
        valid_keys,
        scorer=fuzz.ratio,
        score_cutoff=cutoff,
        limit=5,
    )

    if not results:
        return not_found

    best_key, best_score, _ = results[0]
    if best_score < threshold:
        return not_found

    input_digits = re.findall(r"\d+", key)
    match_digits = re.findall(r"\d+", best_key)
    if input_digits != match_digits:
        return not_found

    best_uris = table[best_key]["uris"]

    rival_score = None
    for k, score, _ in results[1:]:
        if table[k]["uris"] != best_uris:
            rival_score = score
            break

    if rival_score is not None and (best_score - rival_score) < gap:
        return not_found


    if len(best_uris) == 1:
        (concept,) = best_uris
        return MatchResult(status="match", simplified_key=key, method="fuzzy",
                           concept=concept, label_kind=table[best_key]["kind"], score=best_score)
    else:
        return MatchResult(status="ambiguous", simplified_key=key, method="fuzzy",
                           candidates=tuple(sorted(best_uris)), label_kind=table[best_key]["kind"], score=best_score)


def embedding_match(skill, table=None):
    if table is None:
        table = index_lookup_table()
    floor = get_config()["grounding"]["embedding_floor"]

    # 1. same simplified form as the ESCO keys
    key = qualifier_remover(skill or "")
    not_found = MatchResult(status="not found", simplified_key=key, method="embedding")
    if not key:
        return not_found

    # 2. compare with every ESCO key and take the closest
    keys, matrix = esco_vectors()
    scores = matrix @ encode([key])[0]
    best = int(scores.argmax())
    best_score = float(scores[best])

    # 3. not similar enough
    if best_score < floor:
        return not_found

    # numbers must be equal, as in fuzzy_match (iso 27000 is not iso 14000)
    best_key = keys[best]
    if re.findall(r"\d+", key) != re.findall(r"\d+", best_key):
        return not_found

    # 4. key -> ESCO concept(s)
    entry = table[best_key]
    uris = entry["uris"]
    score = round(best_score * 100, 1)

    if len(uris) == 1:
        (concept,) = uris
        return MatchResult(status="match", simplified_key=key, method="embedding",
                           concept=concept, label_kind=entry["kind"], score=score)
    return MatchResult(status="ambiguous", simplified_key=key, method="embedding",
                       candidates=tuple(sorted(uris)), label_kind=entry["kind"], score=score)


@lru_cache(maxsize=1)
def build_valid_keys(min_len):
    table = index_lookup_table()
    return [k for k, v in table.items() if len(k) >= min_len]


_ground_cache = {}


@lru_cache(maxsize=1)
def get_table():
    return index_lookup_table()


def ground(skill):
    key = qualifier_remover(skill or "")
    if not key:
        return MatchResult(status="not found", method="unresolved")

    if key in _ground_cache:
        return _ground_cache[key]

    table = get_table()

    res = exact_match(skill, table)
    if res.status != "not found":
        res = replace(res, score=100.0)
    else:
        res = fuzzy_match(skill, table)
        if res.status == "not found" and "embedding" in get_config()["grounding"]["methods"]:
            res = embedding_match(skill, table)
        if res.status == "not found":
            res = MatchResult(status="not found", simplified_key=key, method="unresolved")

    _ground_cache[key] = res
    return res

def tester():

    t0 = time.perf_counter()
    res1 = fuzzy_match("python")
    t1 = time.perf_counter() - t0
    print(res1)
    print(f"First call time: {t1 * 1000:.2f} ms")

    t0 = time.perf_counter()
    res2 = fuzzy_match("javascript")
    t2 = time.perf_counter() - t0
    print(res2)
    print(f"Second call time: {t2 * 1000:.2f} ms")

    t0 = time.perf_counter()
    res3 = fuzzy_match("iso 9001")
    t3 = time.perf_counter() - t0
    print(res3)
    print(f"Third call time: {t3 * 1000:.2f} ms")

#tester()
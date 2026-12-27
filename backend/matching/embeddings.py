import json
from functools import lru_cache

import numpy as np

from backend.matching.config import get_config
from backend.matching.esco.index import index_lookup_table


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer

    model = get_config()["model"]
    return SentenceTransformer(
        model["name"],
        revision=model["revision"],
        cache_folder=str(model["model_folder"]),
        device="cpu",
    )

def encode(texts):
    return get_model().encode(texts, batch_size=128, normalize_embeddings=True)

@lru_cache(maxsize=1)
def esco_vectors():
    config = get_config()
    folder = config["model"]["cache_folder"]

    # 1. file names: include versions, so another model never reuses old vectors
    tag = f"{config['esco']['version']}_{config['model']['revision'][:8]}"
    vectors_path = folder / f"esco_vectors_{tag}.npy"
    keys_path = folder / f"esco_keys_{tag}.json"

    # 2. the ESCO keys we need vectors for
    keys = list(index_lookup_table())

    # 3. already saved, and still the same keys? load and stop here
    if vectors_path.exists() and keys_path.exists():
        saved_keys = json.loads(keys_path.read_text(encoding="utf-8"))
        if saved_keys == keys:
            return keys, np.load(vectors_path)

    # 4. otherwise calculate them and save both files
    matrix = encode(keys)
    folder.mkdir(parents=True, exist_ok=True)
    np.save(vectors_path, matrix)
    keys_path.write_text(json.dumps(keys), encoding="utf-8")
    return keys, matrix


def embeddings_enabled():
    return "embedding" in get_config()["grounding"]["methods"]


@lru_cache(maxsize=1)
def saved_skill_vectors():
    """Vectors of job skills from earlier runs: {key: vector}. Filled further by skill_vectors()."""
    keys_path, vectors_path = skill_vector_paths()
    if keys_path.exists() and vectors_path.exists():
        keys = json.loads(keys_path.read_text(encoding="utf-8"))
        matrix = np.load(vectors_path)
        if len(keys) == len(matrix):
            return dict(zip(keys, matrix))
    return {}


def skill_vector_paths():
    model = get_config()["model"]
    tag = model["revision"][:8]
    return model["cache_folder"] / f"skill_keys_{tag}.json", model["cache_folder"] / f"skill_vectors_{tag}.npy"


def skill_vectors(keys):
    """{key: vector} covering every given key; only keys never seen before are encoded, then saved."""
    known = saved_skill_vectors()
    new = sorted({key for key in keys if key and key not in known})
    if new:
        known.update(zip(new, encode(new)))
        keys_path, vectors_path = skill_vector_paths()
        keys_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(vectors_path, np.stack(list(known.values())))
        keys_path.write_text(json.dumps(list(known)), encoding="utf-8")
    return known


def stack_vectors(keys, vectors):
    """One row per key; a missing key (None or "") gets zeros, so its cosine with anything is 0."""
    empty = np.zeros(384, dtype=np.float32)
    return np.stack([vectors[key] if key else empty for key in keys])

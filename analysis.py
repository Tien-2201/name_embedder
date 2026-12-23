"""Embedding và phân tích hình học của các tên."""
from functools import lru_cache
from itertools import combinations
from threading import Lock
import unicodedata

import numpy as np
from sklearn.decomposition import PCA

MODEL_NAME = 'paraphrase-multilingual-MiniLM-L12-v2'
_model = None
_load_lock = Lock()
_encode_lock = Lock()


def normalize_name(name):
    return unicodedata.normalize('NFC', name.strip())


def validate_names(values):
    if not isinstance(values, list) or not 2 <= len(values) <= 100:
        raise ValueError('Nhập từ 2 đến 100 tên.')
    if any(not isinstance(v, str) for v in values):
        raise ValueError('Mỗi tên phải là chuỗi.')
    names = [normalize_name(v) for v in values]
    if any(not n or len(n) > 200 for n in names):
        raise ValueError('Tên không được trống và tối đa 200 ký tự.')
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError('Vui lòng nhập các tên khác nhau.')
    return names


def get_model():
    global _model
    with _load_lock:
        if _model is None:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer(MODEL_NAME)
    return _model


def analyze(names):
    names = validate_names(names)
    return _analyze_cached(tuple(names))


@lru_cache(maxsize=16)
def _analyze_cached(names):
    model = get_model()
    with _encode_lock:
        vectors = model.encode(list(names), convert_to_numpy=True,
                               normalize_embeddings=True, show_progress_bar=False)
    return analyze_vectors(names, vectors)


def analyze_vectors(names, vectors):
    """Tính cosine trong không gian gốc và PCA một lần cho cả hai hình."""
    vectors = np.asarray(vectors, dtype=np.float64)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(vectors).all() or np.any(norms == 0):
        raise ValueError('Vector không hợp lệ.')
    unit = vectors / norms
    similarity = np.clip(unit @ unit.T, -1, 1)
    if np.allclose(unit, unit[0], rtol=0, atol=1e-12):
        coords = np.zeros((len(names), 3))
        variance = np.zeros(3)
    else:
        count = min(3, len(names) - 1, unit.shape[1])
        pca = PCA(n_components=count, svd_solver='full')
        coords = np.pad(pca.fit_transform(unit), ((0, 0), (0, 3 - count)))
        variance = np.pad(np.nan_to_num(pca.explained_variance_ratio_), (0, 3 - count))
    return {'names': list(names), 'vectors': vectors.tolist(), 'norms': norms.ravel().tolist(), 'similarity': similarity.tolist(),
            'coords': coords.tolist(), 'variance': variance.tolist(), 'model': MODEL_NAME}


def ranking(result, reference):
    names = result['names']
    if type(reference) is not int or not 0 <= reference < len(names):
        raise ValueError('Tên tham chiếu không hợp lệ.')
    return sorted(({'name': n, 'score': result['similarity'][reference][i], 'index': i}
                   for i, n in enumerate(names) if i != reference),
                  key=lambda row: -row['score'])


def pair_ranking(result):
    """Mọi cặp tên, sắp từ gần nhất (cosine lớn) đến xa nhất (cosine nhỏ)."""
    names, similarity = result['names'], result['similarity']
    pairs = [{'a': i, 'b': j, 'names': [names[i], names[j]], 'score': similarity[i][j]}
             for i, j in combinations(range(len(names)), 2)]
    return sorted(pairs, key=lambda pair: -pair['score'])


def extreme_pairs(pairs):
    """Trả về (các cặp gần nhất, các cặp xa nhất), giữ cả trường hợp bằng điểm."""
    closest = [p for p in pairs if abs(p['score'] - pairs[0]['score']) < 1e-9]
    farthest = [p for p in pairs if abs(p['score'] - pairs[-1]['score']) < 1e-9
                and p not in closest]
    return closest, farthest

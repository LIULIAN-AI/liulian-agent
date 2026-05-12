"""station_matcher — replace neobanker's bank_matcher.

Fuzzy-matches user-typed station names against the manifest's
station catalog. Handles common typos, prefix-matching, and a
small alias table for Swiss river stations.
"""

from __future__ import annotations

from typing import Any

# Day-1 fallback catalog; Day-3 sprint replaces this with a call to
# liulian-api `/datasets/{id}/stations` once that endpoint lands.
_FALLBACK_CATALOG: list[dict[str, Any]] = [
    {'id': 'aare-bern', 'name': 'Aare at Bern', 'aliases': ['bern', 'aare bern', 'aare-bern']},
    {'id': 'aare-thun', 'name': 'Aare at Thun', 'aliases': ['thun', 'aare thun']},
    {'id': 'aare-hagneck', 'name': 'Aare at Hagneck', 'aliases': ['hagneck']},
    {'id': 'rhine-basel', 'name': 'Rhine at Basel', 'aliases': ['basel', 'rhein', 'rhine basel']},
    {'id': 'rhine-rekingen', 'name': 'Rhine at Rekingen', 'aliases': ['rekingen']},
    {'id': 'reuss-luzern', 'name': 'Reuss at Luzern', 'aliases': ['luzern', 'lucerne', 'reuss']},
    {'id': 'limmat-zurich', 'name': 'Limmat at Zurich', 'aliases': ['zurich', 'zürich', 'limmat']},
    {'id': 'inn-martina', 'name': 'Inn at Martina', 'aliases': ['martina', 'inn']},
    {'id': 'rhone-porte', 'name': 'Rhone at Porte du Scex', 'aliases': ['porte du scex', 'rhone', 'rhône']},
    {'id': 'brienzersee-brienz', 'name': 'Brienzersee at Brienz', 'aliases': ['brienz', 'brienzersee']},
]


def _normalise(s: str) -> str:
    return s.lower().strip().replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('-', ' ').replace('_', ' ')


def _levenshtein(a: str, b: str) -> int:
    """Tiny pure-Python Levenshtein. Sufficient for short station names."""
    if len(a) < len(b):
        return _levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        cur = [i + 1]
        for j, cb in enumerate(b):
            cur.append(min(prev[j + 1] + 1, cur[j] + 1, prev[j] + (ca != cb)))
        prev = cur
    return prev[-1]


async def match_stations(input_data: dict[str, Any], client: Any = None) -> dict[str, Any]:
    """
    Fuzzy-match user-typed station name(s) to canonical IDs.

    Input shape:
      query: str                  # user-typed name
      top_k: int = 3              # max matches to return
      threshold: float = 0.6      # similarity floor [0, 1]
      catalog: list | None        # optional override (else uses fallback)

    Output:
      matches: list of {id, name, score: 0..1, reason: 'alias-exact'|'fuzzy'|'prefix'}
      query_normalised: str
    """
    query = input_data.get('query', '')
    top_k = int(input_data.get('top_k', 3))
    threshold = float(input_data.get('threshold', 0.6))
    catalog = input_data.get('catalog') or _FALLBACK_CATALOG

    q = _normalise(query)
    if not q:
        return {'matches': [], 'query_normalised': '', 'error': 'empty query'}

    candidates: list[tuple[float, dict[str, Any], str]] = []
    for s in catalog:
        # Exact alias match
        aliases_norm = [_normalise(a) for a in s.get('aliases', [])]
        if q in aliases_norm:
            candidates.append((1.0, s, 'alias-exact'))
            continue
        # Prefix match
        if any(a.startswith(q) or q.startswith(a) for a in aliases_norm if a):
            candidates.append((0.85, s, 'prefix'))
            continue
        # Fuzzy via Levenshtein normalised by length
        best = min(_levenshtein(q, a) for a in aliases_norm) if aliases_norm else 1000
        max_len = max(len(q), max((len(a) for a in aliases_norm), default=1))
        score = 1.0 - (best / max_len)
        if score >= threshold:
            candidates.append((score, s, 'fuzzy'))

    candidates.sort(key=lambda x: -x[0])
    matches = [
        {'id': s['id'], 'name': s['name'], 'score': round(score, 2), 'reason': reason}
        for score, s, reason in candidates[:top_k]
    ]
    return {'matches': matches, 'query_normalised': q}


STATION_MATCHER_SCHEMA = {
    'type': 'object',
    'properties': {
        'query': {'type': 'string', 'description': 'user-typed station name; e.g. "bern", "Aare Bern", "Zürich"'},
        'top_k': {'type': 'integer', 'minimum': 1, 'maximum': 10, 'default': 3},
        'threshold': {'type': 'number', 'minimum': 0, 'maximum': 1, 'default': 0.6},
    },
    'required': ['query'],
}

"""recommend_model — new tool for the model-agent persona.

Given a dataset's characteristics, picks 2-3 candidate models from the
liulian-api `/models` catalog. Day-1 heuristic only; Day-3 swaps for
a small registry of benchmark scores per (model, dataset-feature).
"""

from __future__ import annotations

import os
from typing import Any

import httpx


_HEURISTICS: list[dict[str, Any]] = [
    # (predicate, recommended models in order, rationale)
    {
        'when': {'seasonality': 'strong', 'horizon_hours_lte': 168},
        'models': ['timesnet', 'patchtst', 'autoformer'],
        'rationale': 'Strong seasonality + short horizon: patch-based and decomposition models excel.',
    },
    {
        'when': {'seasonality': 'weak', 'has_covariates': True},
        'models': ['itransformer', 'patchtst', 'chronos-2'],
        'rationale': 'Weak seasonality with covariates: cross-variable attention models (iTransformer) or zero-shot (Chronos-2).',
    },
    {
        'when': {'low_data': True},
        'models': ['chronos-2', 'chronos-bolt', 'dlinear'],
        'rationale': 'Low-data regime: zero-shot foundation models (Chronos) or strong inductive bias (DLinear).',
    },
    {
        'when': {'spatial_topology': True},
        'models': ['swiss_transformer', 'swiss_lstm', 'patchtst'],
        'rationale': 'Spatial topology relevant: domain-aware models leveraging cross-station structure.',
    },
    {
        'when': {'default': True},
        'models': ['patchtst', 'itransformer', 'chronos-bolt'],
        'rationale': 'Sensible default: PatchTST is a strong baseline; iTransformer and Chronos-Bolt cover other regimes.',
    },
]


def _predicate_match(predicate: dict[str, Any], features: dict[str, Any]) -> bool:
    for k, v in predicate.items():
        if k == 'default':
            return True
        if k == 'horizon_hours_lte':
            if features.get('horizon_hours', 0) > v:
                return False
        elif features.get(k) != v:
            return False
    return True


async def recommend_model(input_data: dict[str, Any], client: Any = None) -> dict[str, Any]:
    """
    Recommend 2-3 candidate models given dataset features.

    Input shape:
      dataset_id: str            # for context, not used yet
      horizon_hours: int = 24
      seasonality: str = 'strong' | 'weak' | 'unknown'
      has_covariates: bool = False
      low_data: bool = False     # < 1k points
      spatial_topology: bool = False
      api_base: str | None

    Output:
      recommendations: [{model_id, family, rationale, source}, ...]
      heuristic_matched: str
    """
    features = {
        'horizon_hours': int(input_data.get('horizon_hours', 24)),
        'seasonality': input_data.get('seasonality', 'unknown'),
        'has_covariates': bool(input_data.get('has_covariates', False)),
        'low_data': bool(input_data.get('low_data', False)),
        'spatial_topology': bool(input_data.get('spatial_topology', False)),
    }

    base = input_data.get('api_base') or os.getenv('LIULIAN_API_URL', 'http://localhost:8000')
    async with httpx.AsyncClient(base_url=base, timeout=10.0) as http:
        try:
            r = await http.get('/models')
            r.raise_for_status()
            catalog = {m['id']: m for m in r.json()}
        except Exception:
            catalog = {}

    chosen: list[str] = []
    rationale = ''
    matched_name = 'default'
    for h in _HEURISTICS:
        if _predicate_match(h['when'], features):
            chosen = h['models']
            rationale = h['rationale']
            matched_name = ' AND '.join(f'{k}={v}' for k, v in h['when'].items())
            break

    recs = []
    for m_id in chosen:
        if m_id in catalog:
            recs.append({
                'model_id': m_id,
                'name': catalog[m_id]['name'],
                'family': catalog[m_id]['family'],
                'source': catalog[m_id]['source'],
                'capabilities': catalog[m_id]['capabilities'],
                'rationale': rationale,
            })
        else:
            recs.append({'model_id': m_id, 'rationale': rationale, '_note': 'catalog unavailable'})

    return {
        'recommendations': recs,
        'heuristic_matched': matched_name,
        'features_used': features,
    }


RECOMMEND_MODEL_SCHEMA = {
    'type': 'object',
    'properties': {
        'dataset_id': {'type': 'string'},
        'horizon_hours': {'type': 'integer', 'minimum': 1, 'default': 24},
        'seasonality': {'type': 'string', 'enum': ['strong', 'weak', 'unknown']},
        'has_covariates': {'type': 'boolean'},
        'low_data': {'type': 'boolean'},
        'spatial_topology': {'type': 'boolean'},
    },
    'required': ['dataset_id'],
}

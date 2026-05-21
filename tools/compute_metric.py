"""compute_metric — replace liulian's calculator for the forecasting domain.

Common forecast-evaluation metrics computed against /forecasts data
fetched from liulian-api. The LLM never sees raw signal arrays, only
the metric value + summary.
"""

from __future__ import annotations

import math
import os
from typing import Any

import httpx


def _mae(obs: list[float], pred: list[float]) -> float:
    return sum(abs(o - p) for o, p in zip(obs, pred)) / max(len(obs), 1)


def _rmse(obs: list[float], pred: list[float]) -> float:
    return math.sqrt(sum((o - p) ** 2 for o, p in zip(obs, pred)) / max(len(obs), 1))


def _coverage(obs: list[float], q05: list[float], q95: list[float]) -> float:
    if not obs:
        return 0.0
    covered = sum(1 for o, lo, hi in zip(obs, q05, q95) if lo <= o <= hi)
    return covered / len(obs)


def _crps_proxy(obs: list[float], mean: list[float], q05: list[float], q95: list[float]) -> float:
    """Lazy CRPS approximation; production swaps for scipy.stats."""
    interval_width = sum(hi - lo for hi, lo in zip(q95, q05)) / max(len(obs), 1)
    return _mae(obs, mean) + 0.1 * interval_width


async def compute_metric(input_data: dict[str, Any], client: Any = None) -> dict[str, Any]:
    """
    Compute a forecast-evaluation metric for a given forecast ID.

    Input shape:
      forecast_id: str           # required
      metric: str                # one of: 'mae', 'rmse', 'crps', 'coverage_90'
      api_base: str | None

    Output:
      forecast_id, metric, value, n_points_compared, units, station_id, model_id
    """
    fid = input_data.get('forecast_id')
    metric = input_data.get('metric', 'mae').lower()
    base = input_data.get('api_base') or os.getenv('LIULIAN_API_URL', 'http://localhost:8000')

    if not fid:
        return {'error': 'forecast_id required'}
    if metric not in {'mae', 'rmse', 'crps', 'coverage_90'}:
        return {'error': f'unknown metric: {metric}; choose mae|rmse|crps|coverage_90'}

    async with httpx.AsyncClient(base_url=base, timeout=10.0) as http:
        r = await http.get(f'/forecasts/{fid}')
        if r.status_code == 404:
            return {'error': f'forecast {fid} not found'}
        r.raise_for_status()
        f = r.json()

    # Only compute over the timesteps where observation exists
    pairs = [
        (o, m, lo, hi)
        for o, m, lo, hi in zip(f['observed'], f['mean'], f['q05'], f['q95'])
        if o is not None
    ]
    if not pairs:
        return {'error': 'no observations to compare against'}

    obs = [p[0] for p in pairs]
    mean = [p[1] for p in pairs]
    q05_arr = [p[2] for p in pairs]
    q95_arr = [p[3] for p in pairs]

    value: float
    if metric == 'mae':
        value = _mae(obs, mean)
    elif metric == 'rmse':
        value = _rmse(obs, mean)
    elif metric == 'coverage_90':
        value = _coverage(obs, q05_arr, q95_arr)
    else:  # crps
        value = _crps_proxy(obs, mean, q05_arr, q95_arr)

    return {
        'forecast_id': fid,
        'metric': metric,
        'value': round(value, 3),
        'n_points_compared': len(obs),
        'units': f['units'],
        'station_id': f['station_id'],
        'model_id': f['model_id'],
    }


COMPUTE_METRIC_SCHEMA = {
    'type': 'object',
    'properties': {
        'forecast_id': {'type': 'string', 'description': 'UUID from /forecasts'},
        'metric': {
            'type': 'string',
            'enum': ['mae', 'rmse', 'crps', 'coverage_90'],
            'description': 'mae = mean absolute error; rmse = root mean square error; crps = continuous ranked probability score; coverage_90 = fraction of observations inside Q05-Q95',
        },
    },
    'required': ['forecast_id', 'metric'],
}

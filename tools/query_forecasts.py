"""query_forecasts — replace neobanker's db_reader for the forecasting domain.

Calls liulian-api `/forecasts` with filter pushdown. Returns a compact
summary the LLM can reason about, not the raw quantile arrays (per
PLATFORM_BLUEPRINT §9.5 safety: signals never sent to cloud LLMs).
"""

from __future__ import annotations

import statistics
from typing import Any

import httpx


async def query_forecasts(input_data: dict[str, Any], client: Any = None) -> dict[str, Any]:
    """
    Query the LIULIAN forecast catalog.

    Input shape:
      action: 'list' | 'get' | 'summary'
      station_id: str | None         # filter to one station
      model_id: str | None           # filter to one model
      forecast_id: str | None        # required for action=get
      api_base: str | None           # override default base URL

    Output (action='list'): { 'forecasts': [{'id', 'station_id', 'model_id', 'forecast_at'}, ...], 'count': int }
    Output (action='summary'): { 'mean_at_h24': float, 'q05_at_h24': float, 'q95_at_h24': float,
                                 'observed_recent_mean': float, 'units': 'm³/s' }
    """
    import os

    action = input_data.get('action', 'list')
    base = input_data.get('api_base') or os.getenv('LIULIAN_API_URL', 'http://localhost:8000')

    async with httpx.AsyncClient(base_url=base, timeout=10.0) as http:
        if action == 'list':
            params = {k: v for k, v in {
                'station_id': input_data.get('station_id'),
                'model_id': input_data.get('model_id'),
                'page_size': 50,
            }.items() if v is not None}
            r = await http.get('/forecasts', params=params)
            r.raise_for_status()
            body = r.json()
            return {
                'forecasts': [
                    {
                        'id': f['id'],
                        'station_id': f['station_id'],
                        'model_id': f['model_id'],
                        'forecast_at': f['forecast_at'],
                        'horizon_hours': f['horizon_hours'],
                    }
                    for f in body['items']
                ],
                'count': body['total'],
            }

        if action == 'get':
            fid = input_data.get('forecast_id')
            if not fid:
                return {'error': 'forecast_id required for action=get'}
            r = await http.get(f'/forecasts/{fid}')
            if r.status_code == 404:
                return {'error': f'forecast {fid} not found'}
            r.raise_for_status()
            f = r.json()
            return {'forecast': f}

        if action == 'summary':
            # Combine list + get, return compressed view
            params = {k: v for k, v in {
                'station_id': input_data.get('station_id'),
                'model_id': input_data.get('model_id'),
                'page_size': 1,
            }.items() if v is not None}
            r = await http.get('/forecasts', params=params)
            r.raise_for_status()
            items = r.json()['items']
            if not items:
                return {'error': 'no forecasts found for filter'}
            f = items[0]
            # Compress: just the 24h-ahead values + recent-observed mean
            idx_24h = min(24, len(f['mean']) - 1)
            observed_present = [v for v in f['observed'] if v is not None]
            return {
                'station_id': f['station_id'],
                'model_id': f['model_id'],
                'horizon_hours': f['horizon_hours'],
                'mean_at_h24': round(f['mean'][idx_24h], 2),
                'q05_at_h24': round(f['q05'][idx_24h], 2),
                'q95_at_h24': round(f['q95'][idx_24h], 2),
                'observed_recent_mean': round(statistics.mean(observed_present), 2) if observed_present else None,
                'units': f['units'],
            }

        return {'error': f'unknown action: {action}'}


QUERY_FORECASTS_SCHEMA = {
    'type': 'object',
    'properties': {
        'action': {'type': 'string', 'enum': ['list', 'get', 'summary'], 'default': 'list'},
        'station_id': {'type': 'string', 'description': 'filter to one station (e.g. "aare-bern")'},
        'model_id': {'type': 'string', 'description': 'filter to one model (e.g. "patchtst")'},
        'forecast_id': {'type': 'string', 'description': 'required for action=get'},
    },
    'required': ['action'],
}

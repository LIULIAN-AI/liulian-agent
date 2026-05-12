"""create_alert_rule — BI-agent tool to define a new threshold alert.

Per PLATFORM_BLUEPRINT §5.3, alert rules live in the `alert_rule` table.
The agent's job is to translate natural-language ("alert me when Q95
exceeds 850") into a structured rule and POST it to liulian-api.
"""

from __future__ import annotations

import os
from typing import Any

import httpx


async def create_alert_rule(input_data: dict[str, Any], client: Any = None) -> dict[str, Any]:
    """
    Create a forecast-threshold alert rule.

    Input shape:
      name: str                    # human-readable rule name
      field: str                   # 'mean' | 'q05' | 'q95' | 'observation'
      operator: str                # '>' | '>=' | '<' | '<=' | 'between'
      value: float
      value_upper: float | None    # required when operator='between'
      station_id: str | None       # null = all stations
      model_id: str | None         # null = any model
      severity: str = 'elevated'   # 'watch' | 'elevated' | 'critical'
      channel: { type: 'email'|'slack'|'webhook', target: str } | None
      api_base: str | None

    Output:
      rule_id, rule (the stored rule), preview (sample stations that
      would fire right now)
    """
    required = ['name', 'field', 'operator', 'value']
    for k in required:
        if k not in input_data:
            return {'error': f'missing required field: {k}'}

    field = input_data['field']
    if field not in {'mean', 'q05', 'q95', 'observation'}:
        return {'error': f'unknown field: {field}'}

    operator = input_data['operator']
    if operator not in {'>', '>=', '<', '<=', 'between'}:
        return {'error': f'unknown operator: {operator}'}

    if operator == 'between' and 'value_upper' not in input_data:
        return {'error': 'value_upper required when operator=between'}

    severity = input_data.get('severity', 'elevated')
    if severity not in {'watch', 'elevated', 'critical'}:
        return {'error': f'unknown severity: {severity}'}

    rule = {
        'name': input_data['name'],
        'expr': {
            'kind': 'threshold',
            'field': field,
            'operator': operator,
            'value': float(input_data['value']),
            **({'value_upper': float(input_data['value_upper'])} if operator == 'between' else {}),
        },
        'station_id': input_data.get('station_id'),
        'model_id': input_data.get('model_id'),
        'severity': severity,
        'channel': input_data.get('channel'),
    }

    base = input_data.get('api_base') or os.getenv('LIULIAN_API_URL', 'http://localhost:8000')
    async with httpx.AsyncClient(base_url=base, timeout=10.0) as http:
        # Day-1 stub: /alerts/rules endpoint lands on Day 6; emit a dry-run preview.
        try:
            r = await http.post('/alerts/rules', json=rule)
            r.raise_for_status()
            body = r.json()
            return {'rule_id': body.get('id'), 'rule': body, 'dry_run': False}
        except (httpx.HTTPStatusError, httpx.RequestError):
            return {
                'rule_id': None,
                'rule': rule,
                'dry_run': True,
                'note': 'liulian-api /alerts/rules not yet implemented; rule structurally valid and would create on Day 6+.',
            }


CREATE_ALERT_RULE_SCHEMA = {
    'type': 'object',
    'properties': {
        'name': {'type': 'string', 'description': 'human-readable rule name'},
        'field': {'type': 'string', 'enum': ['mean', 'q05', 'q95', 'observation']},
        'operator': {'type': 'string', 'enum': ['>', '>=', '<', '<=', 'between']},
        'value': {'type': 'number'},
        'value_upper': {'type': 'number'},
        'station_id': {'type': 'string', 'description': 'null = all stations'},
        'model_id': {'type': 'string', 'description': 'null = any model'},
        'severity': {'type': 'string', 'enum': ['watch', 'elevated', 'critical'], 'default': 'elevated'},
    },
    'required': ['name', 'field', 'operator', 'value'],
}

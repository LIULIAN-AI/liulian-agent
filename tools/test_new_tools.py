"""Smoke tests for the LIULIAN-domain agent tools."""

from __future__ import annotations

import asyncio

import pytest

from tools.station_matcher import match_stations
from tools.recommend_model import recommend_model
from tools.create_alert_rule import create_alert_rule


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def test_station_matcher_exact() -> None:
    out = _run(match_stations({'query': 'bern'}))
    assert any(m['id'] == 'aare-bern' for m in out['matches'])
    assert out['matches'][0]['score'] >= 0.85


def test_station_matcher_fuzzy_umlaut() -> None:
    # "Zürich" → "zurich" → matches limmat-zurich via alias
    out = _run(match_stations({'query': 'Zürich'}))
    assert any(m['id'] == 'limmat-zurich' for m in out['matches'])


def test_station_matcher_typo() -> None:
    out = _run(match_stations({'query': 'lucern', 'threshold': 0.5}))
    ids = [m['id'] for m in out['matches']]
    assert 'reuss-luzern' in ids


def test_recommend_model_default() -> None:
    out = _run(recommend_model({'dataset_id': 'swiss-river-1990'}))
    assert len(out['recommendations']) >= 2
    assert out['heuristic_matched']


def test_recommend_model_low_data() -> None:
    out = _run(recommend_model({'dataset_id': 'tiny', 'low_data': True}))
    rec_ids = [r['model_id'] for r in out['recommendations']]
    assert 'chronos-2' in rec_ids or 'chronos-bolt' in rec_ids


def test_recommend_model_spatial() -> None:
    out = _run(recommend_model({'dataset_id': 'swiss-river-1990', 'spatial_topology': True}))
    rec_ids = [r['model_id'] for r in out['recommendations']]
    assert any(m.startswith('swiss_') for m in rec_ids)


def test_create_alert_rule_valid() -> None:
    out = _run(create_alert_rule({
        'name': 'Bern Q95 elevated',
        'field': 'q95',
        'operator': '>',
        'value': 850,
        'station_id': 'aare-bern',
        'severity': 'elevated',
    }))
    # API endpoint not live; dry_run expected
    assert out['dry_run'] is True
    assert out['rule']['expr']['operator'] == '>'
    assert out['rule']['expr']['value'] == 850.0
    assert out['rule']['severity'] == 'elevated'


def test_create_alert_rule_missing_field() -> None:
    out = _run(create_alert_rule({'name': 'x', 'field': 'q95', 'operator': '>'}))
    assert 'error' in out


def test_create_alert_rule_between_needs_upper() -> None:
    out = _run(create_alert_rule({
        'name': 'x', 'field': 'mean', 'operator': 'between', 'value': 100,
    }))
    assert 'error' in out and 'value_upper' in out['error']

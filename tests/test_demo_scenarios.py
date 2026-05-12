from __future__ import annotations

from pathlib import Path

import pytest

from agent.demo_scenarios import (
    DemoScenarioMatcher,
    load_bank_data,
    load_scenarios,
    run_demo_pipeline,
)


FIXTURES = Path(__file__).parent.parent / "fixtures"
SCENARIOS_FIXTURE = FIXTURES / "demo_scenarios.json"
BANK_DATA_FIXTURE = FIXTURES / "demo_bank_data.json"


def test_load_scenarios_fixture():
    scenarios = load_scenarios(SCENARIOS_FIXTURE)
    assert len(scenarios.scenarios) >= 4
    assert scenarios.fallback.id == "fallback"


def test_load_bank_data_fixture():
    bank_data = load_bank_data(BANK_DATA_FIXTURE)
    assert bank_data.alias_to_sort_id["hsbc"] == "HSBC"
    assert bank_data.alias_to_sort_id["hsbc hong kong"] == "HSBC"
    assert bank_data.alias_to_sort_id["standard chartered hong kong"] == "SCB"


def test_match_services_uses_sort_id_context():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match(
        "What services does this bank offer?",
        context={"sort_id": "HSBC"},
    )
    assert scenario.id == "hsbc-services"


def test_match_about_supports_nested_sort_id_context():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match(
        "Tell me about this bank",
        context={"data": {"sortId": "hsbc"}},
    )
    assert scenario.id == "hsbc-about"


def test_match_about_supports_bank_name_context_from_fixture():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match(
        "Tell me about this bank",
        context={"data": {"bank_name": "HSBC Hong Kong"}},
    )
    assert scenario.id == "hsbc-about"


def test_match_compare_without_context():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match("Compare HSBC and Standard Chartered", context=None)
    assert scenario.id == "compare-hsbc-scb"


def test_context_specific_prompt_falls_back_without_sort_id():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match("Tell me about this bank", context=None)
    assert scenario.id == "fallback"


@pytest.mark.asyncio
async def test_run_demo_pipeline_streams_scripted_events():
    matcher = DemoScenarioMatcher.from_file(SCENARIOS_FIXTURE, bank_data_path=BANK_DATA_FIXTURE)
    scenario = matcher.match(
        "What services does this bank offer?",
        context={"sort_id": "HSBC"},
    )

    events = []
    async for event in run_demo_pipeline(scenario, delay_ms=0):
        events.append(event)

    assert len(events) == len(scenario.pipeline)
    assert events[-1]["type"] == "done"
    event_types = [event["type"] for event in events]
    assert "trace" in event_types
    assert "chunk" in event_types
    assert "references" in event_types
    assert "suggestions" in event_types

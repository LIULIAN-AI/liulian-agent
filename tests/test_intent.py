import json
import pytest

from agent.intent import classify_intent
from agent.state import AgentState
from llm.providers.mock import MockProvider


@pytest.fixture
def mock_provider():
    return MockProvider()


def _make_state(query: str, context: dict | None = None) -> AgentState:
    return AgentState(
        conversation_id="test",
        user_query=query,
        context=context,
        messages=[{"role": "user", "content": query}],
    )


async def test_classify_data_lookup(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["market_cap"]}),
    )
    state = _make_state("What is ZA Bank's market cap?")
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "data_lookup"
    assert "ZA Bank" in result["entities"]


async def test_classify_comparison(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {"intent": "comparison", "entities": ["ZA Bank", "Mox Bank"], "metrics": ["ROE"]}
        ),
    )
    state = _make_state("Compare ZA Bank and Mox Bank on ROE")
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "comparison"
    assert len(result["entities"]) == 2


async def test_classify_conversation(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "conversation", "entities": [], "metrics": []}),
    )
    state = _make_state("Hello, what can you do?")
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "conversation"


async def test_classify_with_context(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["ceo"]}),
    )
    state = _make_state(
        "Who is the CEO?",
        context={"component": "about", "data": {"bank_name": "ZA Bank"}},
    )
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "data_lookup"


async def test_classify_malformed_json(mock_provider):
    mock_provider.set_response("classify", "not valid json {{{")
    state = _make_state("test query")
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "conversation"
    assert result["customer_segment"] is None


async def test_classify_detects_retail_segment(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {
                "intent": "data_lookup",
                "entities": ["ZA Bank"],
                "metrics": ["products"],
                "customer_segment": "retail",
            }
        ),
    )
    state = _make_state("What retail products does ZA Bank offer?")
    result = await classify_intent(state, mock_provider)
    assert result["customer_segment"] == "retail"


async def test_classify_detects_corporate_segment(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {
                "intent": "data_lookup",
                "entities": ["Livi Bank"],
                "metrics": ["loans"],
                "customer_segment": "corporate",
            }
        ),
    )
    state = _make_state("List Livi Bank's SME loans")
    result = await classify_intent(state, mock_provider)
    assert result["customer_segment"] == "corporate"


async def test_classify_normalizes_invalid_segment_to_none(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {
                "intent": "data_lookup",
                "entities": [],
                "metrics": [],
                "customer_segment": "wealth",
            }
        ),
    )
    state = _make_state("anything")
    result = await classify_intent(state, mock_provider)
    assert result["customer_segment"] is None


async def test_classify_defaults_missing_segment_to_none(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "data_lookup", "entities": [], "metrics": []}),
    )
    state = _make_state("anything")
    result = await classify_intent(state, mock_provider)
    assert result["customer_segment"] is None


async def test_classify_account_opening_cross_border(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {
                "intent": "account_opening",
                "entities": [],
                "metrics": [],
                "customer_segment": "retail",
                "account_opening": {
                    "entity_type": "personal",
                    "registration_region": "JP",
                    "target_open_region": "HK",
                    "special_needs": ["remittance"],
                },
            }
        ),
    )
    state = _make_state(
        "I'm a Japanese resident and want to open an HK bank account for remittance"
    )
    result = await classify_intent(state, mock_provider)
    assert result["intent"] == "account_opening"
    assert result["account_opening"]["entity_type"] == "personal"
    assert result["account_opening"]["target_open_region"] == "HK"
    assert result["account_opening"]["registration_region"] == "JP"
    assert "remittance" in result["account_opening"]["special_needs"]


async def test_classify_account_opening_normalizes_invalid_entity_type(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps(
            {
                "intent": "account_opening",
                "entities": [],
                "metrics": [],
                "account_opening": {
                    "entity_type": "individual",
                    "registration_region": "",
                    "target_open_region": "HK",
                    "special_needs": "",
                },
            }
        ),
    )
    state = _make_state("Open an account in HK")
    result = await classify_intent(state, mock_provider)
    assert result["account_opening"]["entity_type"] is None
    assert result["account_opening"]["registration_region"] is None
    assert result["account_opening"]["special_needs"] == []


async def test_classify_non_account_opening_has_null_account_opening(mock_provider):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "data_lookup", "entities": [], "metrics": []}),
    )
    state = _make_state("What is ZA Bank's market cap?")
    result = await classify_intent(state, mock_provider)
    assert result["account_opening"] is None

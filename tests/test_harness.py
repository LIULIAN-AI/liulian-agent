import pytest

from llm.harness import call_llm, LLMResponse, LLMError
from llm.providers.mock import MockProvider


@pytest.fixture
def mock_provider():
    provider = MockProvider()
    provider.set_response("default", "Hello from mock")
    return provider


async def test_call_llm_with_mock(mock_provider):
    response = await call_llm(
        messages=[{"role": "user", "content": "hi"}],
        provider=mock_provider,
    )
    assert isinstance(response, LLMResponse)
    assert response.content == "Hello from mock"
    assert response.model == "mock"
    assert response.usage.prompt_tokens >= 0
    assert response.latency_ms >= 0


async def test_call_llm_json_mode(mock_provider):
    mock_provider.set_response("default", '{"intent": "data_lookup"}')
    response = await call_llm(
        messages=[{"role": "user", "content": "test"}],
        provider=mock_provider,
        json_mode=True,
    )
    assert '"intent"' in response.content


async def test_call_llm_pattern_matching(mock_provider):
    mock_provider.set_response("classify", '{"intent": "comparison"}')
    response = await call_llm(
        messages=[{"role": "system", "content": "You classify user queries"}],
        provider=mock_provider,
    )
    assert "comparison" in response.content


async def test_call_llm_error_on_no_match():
    provider = MockProvider()  # no responses set
    with pytest.raises(LLMError, match="No mock response"):
        await call_llm(
            messages=[{"role": "user", "content": "test"}],
            provider=provider,
        )


async def test_call_llm_sanitizes_surrogate_characters_before_provider_call():
    class SanitizationAwareProvider:
        def __init__(self) -> None:
            self.seen_messages = None

        async def complete(self, messages, **kwargs):
            self.seen_messages = messages
            for message in messages:
                text = message.get("content", "")
                for ch in text:
                    if 0xD800 <= ord(ch) <= 0xDFFF:
                        raise RuntimeError("unsanitized surrogate")

            from dataclasses import dataclass

            @dataclass
            class _Usage:
                prompt_tokens: int = 1
                completion_tokens: int = 1

            return {"content": "ok", "model": "mock", "usage": _Usage(), "latency_ms": 1}

    provider = SanitizationAwareProvider()

    response = await call_llm(
        messages=[{"role": "user", "content": "\udce4bad"}],
        provider=provider,
    )

    assert response.content == "ok"
    assert provider.seen_messages is not None


async def test_call_llm_error_includes_provider_name_for_diagnostics():
    class ExplodingProvider:
        async def complete(self, messages, **kwargs):
            raise RuntimeError("boom")

    with pytest.raises(LLMError, match="provider=ExplodingProvider"):
        await call_llm(
            messages=[{"role": "user", "content": "test"}],
            provider=ExplodingProvider(),
        )

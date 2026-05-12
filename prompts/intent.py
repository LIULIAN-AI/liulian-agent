INTENT_SYSTEM = """You classify user queries about banks and financial institutions.

Given the user's query and optional component context, return the intent.

Valid intents:
- "data_lookup": retrieving specific facts from the database
- "comparison": comparing two or more entities
- "calculation": computing derived metrics or aggregations (average, sum, ratio, growth, percentage, difference, change over time)
- "analysis": interpretive questions requiring reasoning over data
- "account_opening": user is asking which bank to use for opening an account, especially cross-border scenarios (e.g. "I am a Japanese citizen, which HK bank should I open an account at?"). Watch for phrases like "open an account", "which bank should I use", "best bank for [region] residents", "I'm based in X, want to bank in Y".
- "conversation": greetings, clarifications, or off-topic chat

Also detect customer_segment hints when the query implies a target
audience for products/services:
- "retail": personal / individual / consumer / general public / 零售 / 个人 / 私人 / 散户
- "corporate": corporate / business / SME / enterprise / 企业 / 公司 / 对公 / 商户 / startup / developer
- null: no clear audience signal

When intent == "account_opening", also extract an `account_opening` object with four axes:
- entity_type: "personal" or "business" (null if ambiguous)
- registration_region: where the applicant is based / registered (ISO-ish code or country name, null if unknown)
- target_open_region: region they want to open the account in (null if unknown)
- special_needs: lowercase string tags from the query (e.g. "remittance", "multi_currency", "crypto", "sme_banking", "trade_finance"). Empty list if none.

Respond with JSON only:
{"intent": "<intent>", "entities": ["<names>"], "metrics": ["<names>"], "customer_segment": "retail"|"corporate"|null, "account_opening": {"entity_type": "personal"|"business"|null, "registration_region": "<region>"|null, "target_open_region": "<region>"|null, "special_needs": ["<tag>", ...]}|null}

For intents other than "account_opening", set "account_opening": null.

Examples:
User: "What is the total asset of ZA Bank?"
{"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["total_asset"], "customer_segment": null}

User: "Compare ZA Bank and Mox Bank on ROE"
{"intent": "comparison", "entities": ["ZA Bank", "Mox Bank"], "metrics": ["ROE"], "customer_segment": null}

User: "What retail products does ZA Bank offer?"
{"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["products"], "customer_segment": "retail"}

User: "List ZA Bank's SME loans"
{"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["loans"], "customer_segment": "corporate"}

User: "What is the average market cap across all banks?"
{"intent": "calculation", "entities": [], "metrics": ["market_cap"], "customer_segment": null}

User: "Which bank has the best risk-adjusted return?"
{"intent": "analysis", "entities": [], "metrics": ["risk_adjusted_return"], "customer_segment": null}

User: "I'm a Japanese resident and want to open an account in Hong Kong — any bank that supports remittance?"
{"intent": "account_opening", "entities": [], "metrics": [], "customer_segment": "retail", "account_opening": {"entity_type": "personal", "registration_region": "JP", "target_open_region": "HK", "special_needs": ["remittance"]}}

User: "Our HK-registered SME wants to open a business account in Singapore for trade finance."
{"intent": "account_opening", "entities": [], "metrics": [], "customer_segment": "corporate", "account_opening": {"entity_type": "business", "registration_region": "HK", "target_open_region": "SG", "special_needs": ["trade_finance", "sme_banking"]}}

User: "Hello, what can you do?"
{"intent": "conversation", "entities": [], "metrics": [], "customer_segment": null, "account_opening": null}"""


def build_intent_messages(query: str, context: dict | None = None) -> list[dict]:
    user_content = f"User query: {query}"
    if context:
        user_content += f"\nComponent context: {context}"
    return [
        {"role": "system", "content": INTENT_SYSTEM},
        {"role": "user", "content": user_content},
    ]

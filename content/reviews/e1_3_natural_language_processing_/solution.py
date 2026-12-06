def tokenise_financial_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be non-empty")
    import re
    tokens = re.findall(r"[A-Za-z]+|[0-9]+|[^A-Za-z0-9\s]", text)
    return {"tokens": tokens, "count": len(tokens), "estimated_input_cost_usd": len(tokens) * 0.004 / 1000,
            "warning": "toy tokenizer; production must use the target model tokenizer"}

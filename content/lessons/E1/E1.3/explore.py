import re
def toy_tokens(text):
    return re.findall(r"[A-Za-z]+|[0-9]+|[^A-Za-z0-9\s]", text)

text = "BRW reported GBP 1,204,881 in 2026."
tokens = toy_tokens(text)
cost_if_billed_per_1k = 0.004
print(tokens, len(tokens))

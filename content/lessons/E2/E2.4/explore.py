tools = {
    "return_on_equity": lambda net_income, equity: net_income / equity
}
allowed_ids = {"BRW"}
proposal = {"name": "return_on_equity", "arguments": {"company_id": "BRW", "net_income": 12, "equity": 80}}
safe = proposal["name"] in tools and proposal["arguments"]["company_id"] in allowed_ids
print(safe)

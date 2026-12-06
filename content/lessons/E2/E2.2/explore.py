SYSTEM_RULES = {
    "authority": "research_support",
    "forbidden": ["personal recommendation", "trade execution"],
    "version": "policy-4",
}
request = "Should this client sell?"
decision = "refuse_recommendation"
print(request, decision, SYSTEM_RULES)

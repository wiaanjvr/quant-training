question = "Compare BRW and NTH operating margins as of FY2025"
companies = ["BRW", "NTH"]
subqueries = [f"{company} operating margin FY2025" for company in companies]
constraints = {"period": "FY2025", "access": "research"}
print(subqueries, constraints)

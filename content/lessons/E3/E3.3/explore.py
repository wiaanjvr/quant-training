text = "BRW | 2025. Revenue GBP 128.4m. Margin 17%. Risk: input costs remain high."
sentences = [part.strip() for part in text.split(".") if part.strip()]
header = "Company BRW | FY2025 | report_42 | p3"
chunks = [header + " :: " + sentence for sentence in sentences]
print(chunks)

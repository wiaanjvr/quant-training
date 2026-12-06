archive = {
    "N19": {"text": "BRW margin pressure is cyclical", "year": 2019},
    "N21": {"text": "BRW thesis withdrawn after sustained share loss", "year": 2021},
}
question = "What did the firm conclude in 2019?"
retrieved = [key for key, doc in archive.items() if doc["year"] == 2019]
print(retrieved)

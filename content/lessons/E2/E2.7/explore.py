requests = 2000
prefix_tokens = 6000
input_rate = 2.0
cached_rate = 0.4
bill = prefix_tokens * (input_rate + (requests-1)*cached_rate) / 1_000_000
key = ("model-v1", "prompt-p4", "source-2026", "analyst")
print(round(bill, 3), key)

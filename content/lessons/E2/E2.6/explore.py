documents = 2000
input_tokens = 2400
output_tokens = 300
input_usd_million = 2.0
output_usd_million = 6.0
cost_each = input_tokens*input_usd_million/1_000_000 + output_tokens*output_usd_million/1_000_000
print(cost_each, cost_each * documents)

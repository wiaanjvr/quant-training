# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

start_value = 1_000_000     # underscores are only digit separators: this is one million
annual_rate = 0.08          # 8% a year, written as a decimal
years = 10

end_value = start_value * (1 + annual_rate) ** years

print("Value after", years, "years:", round(end_value, 2))
print("Growth multiple:", round(end_value / start_value, 3))
print("Types:", type(start_value), type(annual_rate), type(end_value))

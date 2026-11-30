# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

raw_ticker = "  hlx.l "
company = "HELIX industrial plc"
market_value = 1250000.5
period_return = 0.0742

clean = raw_ticker.strip().upper()

# repr() shows a string exactly as Python holds it, quotes and hidden characters included
print("Raw:   ", repr(raw_ticker), "length", len(raw_ticker))
print("Clean: ", repr(clean), "length", len(clean))
print("Symbol:", clean[:3], "  last character:", clean[-1])
print("Name:  ", company.title())
print(f"Value:  {market_value:,.2f}")
print(f"Return: {period_return:+.2%}")

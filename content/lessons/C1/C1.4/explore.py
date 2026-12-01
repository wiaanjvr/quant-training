from datetime import date

start = date.fromisoformat("2026-12-03")
end = date.fromisoformat("2027-04-29")
days = (end - start).days
principal = 8_000_000.00  # USD, the Okafor Family Trust's property money

# Camille's three quotes, USD, ACT/360.
bill_discount = 0.0328  # Treasury bill, discount basis
deposit_rate = 0.0330   # Thornbury Bank time deposit, yield basis
cp_discount = 0.0336    # Aldermoor Systems commercial paper, discount basis

tau = days / 360
deposit_at_maturity = principal * (1 + deposit_rate * tau)
print(f"{days} days, year fraction {tau:.6f}")
print(f"deposit pays USD {deposit_at_maturity:,.2f} on {end}, USD {deposit_at_maturity - principal:,.2f} of interest")

bill_price = 100 * (1 - bill_discount * tau)
print(f"the bill costs {bill_price:.4f} per 100 of face value")

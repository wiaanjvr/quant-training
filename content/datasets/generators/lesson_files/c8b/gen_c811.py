"""C8.11: the thirty variations of the founder strategy (c8_definitions.md section 14), monthly long-short returns,
dated by the month earned. Writes out/founder_variations.csv."""
import c8bref as ref

table = ref.variation_returns(ref.panel())
table.index.name = "date"
table.round(10).to_csv(ref.HERE / "out" / "founder_variations.csv", date_format="%Y-%m-%d")
print(table.shape, table.index[0].date(), table.index[-1].date())

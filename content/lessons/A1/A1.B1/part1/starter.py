# Screener v0, part 1: parse the custodian's export.
# Write parse_line and parse_universe to Tobias's specification.

# Provided scaffolding. Reading files is taught in lesson A1.7; until then this line
# gives you the export as a list of text lines, exactly as the custodian sent it.
lines = open("universe.csv").read().splitlines()

print(len(lines), "lines in the export")
print(lines[0])
print(lines[1])

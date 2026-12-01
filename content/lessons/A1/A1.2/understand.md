# Strings and report formatting

This morning's research note told the partners that Helix Industrial is worth `1250000.5` and returned
`0.0742`. Both numbers were right and neither could be read at a glance. The same note silently dropped a
holding, because its ticker arrived as `"  hlx.l "` and did not match `"HLX.L"` in the price file. Text is
where data meets people and where one system meets another. Both joins fail quietly.

## Text is a sequence of characters

```python
ticker = "HLX.L"
len(ticker)     # 5
ticker[0]       # 'H'     positions start at 0
ticker[-1]      # 'L'     negative positions count back from the end
ticker[:3]      # 'HLX'   a slice: from the start up to, but not including, position 3
ticker[4:]      # 'L'     from position 4 to the end
```

A slice never fails for running past the end: `ticker[:26]` is simply the whole string. That makes slicing
the safe way to cut text down to a column width.

## Strings never change

A string is **immutable**. Every method returns a *new* string and leaves the original alone:

```python
raw = "  hlx.l "
raw.strip().upper()           # 'HLX.L'     a new string; methods chain left to right
raw                           # '  hlx.l '  unchanged
clean = raw.strip().upper()   # keep the result by giving it a name
```

Calling a method and ignoring what it returns does nothing at all. It is the most common string mistake
there is.

## The methods you will use every day

| Method | Example | Result |
|---|---|---|
| `strip()` | `"  hlx.l \n".strip()` | `'hlx.l'` (spaces, tabs and newlines all go) |
| `upper()`, `lower()`, `title()` | `"HELIX industrial".title()` | `'Helix Industrial'` |
| `replace(old, new)` | `"1,250,000.50".replace(",", "")` | `'1250000.50'` |
| `startswith()`, `endswith()` | `"HLX.L".endswith(".L")` | `True` |
| `find(text)` | `"HLX.L".find(".")` | `3` (and `-1` when absent) |
| `partition(sep)` | `"HLX.L".partition(".")` | `('HLX', '.', 'L')` |
| `split(sep)` | `"HLX.L".split(".")` | `['HLX', 'L']` |
| `join(pieces)` | `"-".join(["HLX", "L"])` | `'HLX-L'` |

`partition` and `split` hand back several pieces at once. Collections are the subject of lesson A1.3; for
now, take one piece by its position: `"HLX.L".partition(".")[0]` is `'HLX'`. The two differ when the
separator is missing. `partition` always gives three pieces, so `"KST".partition(".")[2]` is `''`. `split`
gives however many pieces it found, so `"KST".split(".")[1]` is an `IndexError`.

`strip` can also be told which characters to remove from the two ends: `"7.42%".strip("%")` is `'7.42'`.

Two operators build text. `+` joins strings and `*` repeats one: `"-" * 60` is a ruled line, and
`"*" * 4 + "2268"` is `'****2268'`.

## f-strings: numbers as people read them

An f-string evaluates whatever sits inside `{}`. After a colon you can add a **format spec** that says how
the value should look:

```python
value = 1250000.5
change = 0.0742
f"{value:,.2f}"      # '1,250,000.50'
f"{change:.2%}"      # '7.42%'    the % type multiplies by 100 for you
f"{change:+.2%}"     # '+7.42%'   + shows the sign on gains as well as losses
f"{'HLX':<8}|"       # 'HLX     |'         left-aligned in 8 characters
f"{value:>16,.2f}"   # '    1,250,000.50'  right-aligned in 16
```

| Part of the spec | Meaning |
|---|---|
| `<` or `>` | align left or right within the width |
| `+` | always show the sign |
| a number, such as `16` | the minimum width, padded with spaces |
| `,` | thousands separators |
| `.2f` | fixed-point, two decimals |
| `.2%` | percentage, two decimals |

The parts always come in that order, so a right-aligned, signed percentage in nine characters is `>+9.2%`.

Right-align numbers so that the decimal points stack; left-align names. A column of figures that does not
line up cannot be scanned for the one that is wrong.

## Text is not a number

`"1250000.5"` and `1250000.5` are different kinds of value. `float()` and `int()` convert **clean** numeric
text: digits, an optional sign, a decimal point (for `float()` only: `int("12.5")` is an error), and
whitespace around the outside. Nothing else.

```python
float(" 1250000.50 ")   # 1250000.5
float("1,250,000.50")   # ValueError
float("7.42%")          # ValueError
```

Remove the presentation first (`replace`, `strip`), then convert.

## Formatting is presentation, not data

`f"{0.07416:.2%}"` is `'7.42%'`. The 6 has gone. If that text is ever read back into a calculation, the firm
is computing with a number it rounded for somebody's convenience, which is exactly how Dev lost his cent in
lesson A1.1. The rule has no exceptions:

**Calculate with numbers. Format at the last moment, for a person. Never calculate with what you formatted.**

When text really is the only source, as with a custodian's statement, parse it once, at the boundary, into a
proper number in the firm's units (a decimal return, not a percentage) and work with that number from then
on.

One caution a professional would add: `title()` is a blunt tool. It capitalises after every character that
is not a letter, so `"helix's"` becomes `"Helix'S"`. It is good enough for a morning note. A client's name on
a statement deserves a maintained list, not a guess.

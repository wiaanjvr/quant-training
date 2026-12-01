# Generators for lesson-specific files

These are the scripts lesson authors used to build the purpose-made data that lives under a lesson's or a
challenge's `files/` folder (for example C1.1's Pellow Instruments prices, C2.3's Linnet Software statements,
B4's fund database, CAP02's as-filed delivery). They are kept for provenance: anyone who needs to change one of
those files can see exactly how it was made, with which seed.

Each folder is named after the author's working folder (`c1_1`, `c2a`, `b4a`, ...), which matches the lesson
or half-module it built. The scripts were written to run from their authors' scratch folders, so paths inside
them may need adjusting; the shared datasets' generators (`build_market.py`, `build_finance.py`,
`build_screening.py`, one level up) are the ones the tests pin and the ones to run as they are.

`c2a/ref.py` is the module C2 definitions sheet (ratio definitions shared by C2.1 to C2.9, C2.P1, C2.B1 and
CAP02).

-- Tarn Steel (TRS) was suspended from Monday 21 September to Friday 9 October 2026, pending its results:
-- no trades, so no closes. Its last close before the month end is the one on Friday 18 September.
DELETE FROM prices WHERE ticker = 'TRS' AND date BETWEEN '2026-09-21' AND '2026-10-09';

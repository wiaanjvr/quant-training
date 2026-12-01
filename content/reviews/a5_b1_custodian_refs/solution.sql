-- Each fee line belongs to the account its reference named on the day it was booked. VH-0007 named ACC0012
-- until March and ACC0041 from June, so a join on the reference alone would give ACC0012 ACC0041's fee.
SELECT r.account_id,
       ROUND(SUM(f.amount), 2) AS custody_fees
FROM custody_fees AS f
JOIN custodian_refs AS r
  ON r.custodian_ref = f.custodian_ref
 AND r.valid_from <= f.booked_on
 AND (r.valid_to IS NULL OR f.booked_on < r.valid_to)
GROUP BY r.account_id
ORDER BY r.account_id;

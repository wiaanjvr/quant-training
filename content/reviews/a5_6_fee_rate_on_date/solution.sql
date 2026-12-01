SELECT segment, account_type, rate_bps
FROM fee_schedule
WHERE valid_from <= '2027-01-01'
  AND (valid_to IS NULL OR '2027-01-01' < valid_to)
ORDER BY segment, account_type;

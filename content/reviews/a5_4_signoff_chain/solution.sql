-- Climb from Dev until someone's limit covers the trade. The stop sits in the step: a row whose limit is
-- already enough is included, but nothing is reached from it.
WITH RECURSIVE chain(level, person_id, name, escalates_to, approval_limit_usd) AS (
    SELECT 0, person_id, name, escalates_to, approval_limit_usd
    FROM approvers
    WHERE person_id = 'DR'
    UNION ALL
    SELECT c.level + 1, a.person_id, a.name, a.escalates_to, a.approval_limit_usd
    FROM chain AS c
    JOIN approvers AS a ON a.person_id = c.escalates_to
    WHERE c.approval_limit_usd < 5000000
)
SELECT level, name, approval_limit_usd
FROM chain
ORDER BY level;

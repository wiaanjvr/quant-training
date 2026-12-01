-- Explore: change the query, run it, read the Result tab. Nothing here is graded.
-- The family register sits beside the firm's tables: entities, ownership (percent) and entity_accounts.
-- This query looks one level below the Okafor household. The structure goes further.

SELECT o.owner_id, o.owned_id, e.name, e.kind, o.percent
FROM ownership AS o
JOIN entities AS e ON e.entity_id = o.owned_id
WHERE o.owner_id = 'OKF';

-- The Okafor look-through: the household's effective share of every account it reaches.
-- This query goes one level down from the household. The structure goes further.

SELECT o.owner_id, o.owned_id, e.name, e.kind, o.percent
FROM ownership AS o
JOIN entities AS e ON e.entity_id = o.owned_id
WHERE o.owner_id = 'OKF';

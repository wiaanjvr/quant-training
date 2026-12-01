-- Assessment: every household, in its own currency.
-- Write the query Camille's specification describes. The line below only lists the households.

SELECT entity_id, name, base_currency FROM entities WHERE kind = 'household';

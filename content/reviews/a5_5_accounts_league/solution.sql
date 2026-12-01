SELECT c.adviser,
       c.name AS client,
       COUNT(a.account_id) AS accounts,
       RANK() OVER (PARTITION BY c.adviser ORDER BY COUNT(a.account_id) DESC) AS place
FROM clients AS c
JOIN accounts AS a ON a.client_id = c.client_id
GROUP BY c.client_id, c.name, c.adviser
ORDER BY c.adviser, place, client;

SELECT DISTINCT adviser
FROM clients
WHERE segment = 'UHNW' AND risk_profile = 'growth'
ORDER BY adviser;

WITH annual AS (
    SELECT state,
           MAX(CASE WHEN date='2025-01-01' AND sector='p0' THEN value END) AS gdp,
           MAX(CASE WHEN date='2024-01-01' AND sector='p0' THEN value END) AS prior,
           MAX(CASE WHEN date='2025-01-01' AND sector='p1' THEN value END) AS agriculture,
           MAX(CASE WHEN date='2025-01-01' AND sector='p2' THEN value END) AS mining,
           MAX(CASE WHEN date='2025-01-01' AND sector='p3' THEN value END) AS manufacturing,
           MAX(CASE WHEN date='2025-01-01' AND sector='p4' THEN value END) AS construction,
           MAX(CASE WHEN date='2025-01-01' AND sector='p5' THEN value END) AS services
    FROM gdp
    WHERE series='abs' AND date IN ('2024-01-01','2025-01-01')
    GROUP BY state
)
SELECT annual.state, gdp/1000.0 AS gold, population/1000.0 AS people,
       100*(gdp/prior-1) AS growth, 1000*gdp/population AS output,
       agriculture, mining, manufacturing, construction, services
FROM annual JOIN population USING (state)
ORDER BY annual.state;

-- Kazakhstan job market, enbek.kz, December 2023
-- SQLite. Tables: vacancies (one row per vacancy), official_wages (one row per region)
-- SQLite has no MEDIAN(), so medians are built with ROW_NUMBER() and COUNT() OVER().

-- name: categories
-- Which categories have the most vacancies, and what do they pay?
WITH ranked AS (
    SELECT category, openings, salary_mid,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY salary_mid) AS rn,
           COUNT(*)     OVER (PARTITION BY category)                     AS n
    FROM vacancies
    WHERE category IS NOT NULL
)
SELECT category,
       MAX(n)                                                        AS vacancies,
       ROUND(100.0 * MAX(n) / SUM(MAX(n)) OVER (), 1)                AS share_pct,
       SUM(openings)                                                 AS openings,
       ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2)
                      THEN salary_mid END))                          AS median_salary
FROM ranked
GROUP BY category
ORDER BY vacancies DESC;

-- name: regions
-- How do advertised salaries compare with official average wages?
SELECT v.region,
       COUNT(*)                                              AS vacancies,
       ROUND(AVG(v.salary_mid))                              AS avg_advertised,
       w.avg_wage_kzt                                        AS official_avg,
       ROUND(100.0 * AVG(v.salary_mid) / w.avg_wage_kzt)     AS advertised_pct_of_official,
       RANK() OVER (ORDER BY AVG(v.salary_mid) DESC)         AS rank_advertised,
       RANK() OVER (ORDER BY w.avg_wage_kzt DESC)            AS rank_official
FROM vacancies v
JOIN official_wages w ON w.region = v.region
GROUP BY v.region, w.avg_wage_kzt
ORDER BY advertised_pct_of_official;

-- name: experience_by_category
-- Does experience pay once we compare jobs inside the same category?
WITH grouped AS (
    SELECT category, salary_mid,
           CASE WHEN experience_years = 0  THEN 'none'
                WHEN experience_years >= 3 THEN 'three_plus' END AS exp_group
    FROM vacancies
    WHERE category IS NOT NULL
      AND (experience_years = 0 OR experience_years >= 3)
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY category, exp_group ORDER BY salary_mid) AS rn,
           COUNT(*)     OVER (PARTITION BY category, exp_group)                     AS n
    FROM grouped
),
medians AS (
    SELECT category, exp_group, MAX(n) AS n, AVG(salary_mid) AS median_salary
    FROM ranked
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY category, exp_group
)
SELECT a.category,
       a.n                                                         AS n_no_experience,
       b.n                                                         AS n_three_plus,
       ROUND(a.median_salary)                                      AS median_no_experience,
       ROUND(b.median_salary)                                      AS median_three_plus,
       ROUND(100.0 * (b.median_salary / a.median_salary - 1))      AS premium_pct
FROM medians a
JOIN medians b ON b.category = a.category AND b.exp_group = 'three_plus'
WHERE a.exp_group = 'none' AND a.n >= 30 AND b.n >= 30
ORDER BY premium_pct DESC;

-- name: titles_max_vs_median
-- Why "highest salary per job title" is a misleading ranking.
WITH ranked AS (
    SELECT title, salary_mid,
           ROW_NUMBER() OVER (PARTITION BY title ORDER BY salary_mid) AS rn,
           COUNT(*)     OVER (PARTITION BY title)                     AS n
    FROM vacancies
)
SELECT title,
       MAX(n)          AS vacancies,
       MAX(salary_mid) AS max_salary,
       ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN salary_mid END)) AS median_salary
FROM ranked
GROUP BY title
ORDER BY max_salary DESC
LIMIT 10;

-- name: top_titles_by_median
-- Best paid job titles: medians, at least 30 vacancies from at least 10 employers.
-- The employer rule matters: one publisher posted 45 of the 55 PR manager jobs.
WITH eligible AS (
    SELECT title
    FROM vacancies
    GROUP BY title
    HAVING COUNT(*) >= 30 AND COUNT(DISTINCT company) >= 10
),
ranked AS (
    SELECT v.title, v.salary_mid,
           ROW_NUMBER() OVER (PARTITION BY v.title ORDER BY v.salary_mid) AS rn,
           COUNT(*)     OVER (PARTITION BY v.title)                       AS n
    FROM vacancies v
    JOIN eligible e ON e.title = v.title
)
SELECT title,
       MAX(n)          AS vacancies,
       ROUND(AVG(salary_mid)) AS median_salary
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
GROUP BY title
ORDER BY median_salary DESC
LIMIT 10;

-- name: entry_level
-- Where can people start with no experience?
SELECT category,
       COUNT(*)                                                                  AS vacancies,
       ROUND(100.0 * AVG(CASE WHEN experience_years = 0 THEN 1 ELSE 0 END), 1)   AS no_experience_pct,
       ROUND(100.0 * AVG(CASE WHEN salary_min = 70000 THEN 1 ELSE 0 END), 1)     AS from_minimum_wage_pct
FROM vacancies
WHERE category IS NOT NULL AND experience_years IS NOT NULL
GROUP BY category
HAVING COUNT(*) >= 100
ORDER BY no_experience_pct DESC;

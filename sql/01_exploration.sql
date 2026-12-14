-- 01_exploration.sql
-- Khám phá cấu trúc, kiểm tra tính toàn vẹn dữ liệu thô và phân bố doanh thu ban đầu
-- Tác giả: Bùi Nhất Phong (bnphongdata)

-- 1. Kiểm tra quy mô, khóa chính, trùng lặp và giá trị bất thường
WITH raw_data AS (
    SELECT
        CAST(user_id AS BIGINT) AS user_id,
        CAST(revenue AS DOUBLE) AS revenue,
        LOWER(TRIM(CAST(testgroup AS VARCHAR))) AS testgroup
    FROM read_csv('ab_test.csv', delim = ';', header = true, auto_detect = true)
),
cross_group AS (
    SELECT user_id
    FROM raw_data
    GROUP BY user_id
    HAVING COUNT(DISTINCT testgroup) > 1
)
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT user_id) AS unique_users,
    MIN(user_id) AS min_user_id,
    MAX(user_id) AS max_user_id,
    SUM(CASE WHEN user_id IS NULL OR revenue IS NULL OR testgroup IS NULL THEN 1 ELSE 0 END) AS null_rows,
    SUM(CASE WHEN revenue < 0 THEN 1 ELSE 0 END) AS negative_revenue_rows,
    (SELECT COUNT(*) FROM cross_group) AS cross_group_users,
    SUM(revenue) AS total_revenue
FROM raw_data;

-- 2. Phân bố người dùng và phân vị chi tiêu người trả phí theo từng nhóm
WITH raw_data AS (
    SELECT
        CAST(user_id AS BIGINT) AS user_id,
        CAST(revenue AS DOUBLE) AS revenue,
        LOWER(TRIM(CAST(testgroup AS VARCHAR))) AS testgroup
    FROM read_csv('ab_test.csv', delim = ';', header = true, auto_detect = true)
)
SELECT
    testgroup,
    COUNT(*) AS users,
    SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) AS payers,
    ROUND(100.0 * SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS conversion_rate_pct,
    SUM(revenue) AS total_revenue,
    MIN(CASE WHEN revenue > 0 THEN revenue END) AS min_payer_rev,
    QUANTILE_CONT(CASE WHEN revenue > 0 THEN revenue END, 0.25) AS p25_payer,
    QUANTILE_CONT(CASE WHEN revenue > 0 THEN revenue END, 0.50) AS median_payer,
    QUANTILE_CONT(CASE WHEN revenue > 0 THEN revenue END, 0.75) AS p75_payer,
    QUANTILE_CONT(CASE WHEN revenue > 0 THEN revenue END, 0.90) AS p90_payer,
    QUANTILE_CONT(CASE WHEN revenue > 0 THEN revenue END, 0.99) AS p99_payer,
    MAX(revenue) AS max_payer_rev
FROM raw_data
GROUP BY testgroup
ORDER BY testgroup;

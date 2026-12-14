-- 02_cleaning.sql
-- Chuẩn hóa kiểu dữ liệu, gắn cờ phân khúc chi tiêu và phân vị ID (không xóa bản ghi gốc)
-- Tác giả: Bùi Nhất Phong (bnphongdata)

CREATE OR REPLACE TABLE ab_test_clean AS
WITH typed AS (
    SELECT
        CAST(user_id AS BIGINT) AS user_id,
        CAST(revenue AS BIGINT) AS revenue,
        LOWER(TRIM(CAST(testgroup AS VARCHAR))) AS testgroup
    FROM read_csv('ab_test.csv', delim = ';', header = true, auto_detect = true)
)
SELECT
    user_id,
    revenue,
    testgroup,
    CASE WHEN revenue > 0 THEN 1 ELSE 0 END AS is_payer,
    -- Ngưỡng 1.000 tách rạch ròi 2 cụm chi tiêu rời rạc ở nhóm A (200-400 và 37.293-37.433)
    CASE WHEN testgroup = 'a' AND revenue > 1000 THEN 1 ELSE 0 END AS is_whale,
    CASE WHEN testgroup = 'a' AND revenue > 1000 THEN 0 ELSE revenue END AS revenue_excl_whale,
    CASE
        WHEN revenue = 0 THEN testgroup || '_non_payer'
        WHEN testgroup = 'a' AND revenue > 1000 THEN 'a_whale'
        WHEN testgroup = 'a' THEN 'a_standard_payer'
        ELSE 'b_payer'
    END AS payer_segment,
    NTILE(10) OVER (ORDER BY user_id) AS uid_decile
FROM typed;

-- Đối chiếu tổng kiểm soát sau làm sạch (phải khớp 404.770 dòng và 10.557.792 doanh thu)
SELECT
    COUNT(*) AS clean_rows,
    COUNT(DISTINCT user_id) AS unique_users,
    SUM(revenue) AS total_revenue_clean,
    SUM(is_payer) AS total_payers,
    SUM(is_whale) AS total_whales
FROM ab_test_clean;

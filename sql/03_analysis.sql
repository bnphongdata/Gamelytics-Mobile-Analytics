-- 03_analysis.sql
-- Tổng hợp KPI chính, phân khúc chi tiêu, phân tích độ nhạy loại VIP và cân bằng phân vị ID
-- Tác giả: Bùi Nhất Phong (bnphongdata)

-- 1. So sánh KPI tổng thể giữa Nhóm A và Nhóm B
SELECT
    testgroup,
    COUNT(*) AS users,
    SUM(is_payer) AS payers,
    100.0 * SUM(is_payer) / COUNT(*) AS conversion_rate_pct,
    SUM(revenue) AS total_revenue,
    1.0 * SUM(revenue) / COUNT(*) AS arpu,
    1.0 * SUM(revenue) / SUM(is_payer) AS arppu,
    QUANTILE_CONT(CASE WHEN is_payer = 1 THEN revenue END, 0.50) AS median_arppu,
    QUANTILE_CONT(CASE WHEN is_payer = 1 THEN revenue END, 0.75)
        - QUANTILE_CONT(CASE WHEN is_payer = 1 THEN revenue END, 0.25) AS iqr_arppu
FROM ab_test_clean
GROUP BY testgroup
ORDER BY testgroup;

-- 2. Cơ cấu doanh thu theo từng phân khúc người trả phí
SELECT
    testgroup,
    payer_segment,
    COUNT(*) AS users,
    SUM(revenue) AS total_revenue,
    100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (PARTITION BY testgroup) AS rev_share_within_group_pct,
    MIN(revenue) AS min_rev,
    QUANTILE_CONT(revenue, 0.50) AS median_rev,
    AVG(revenue) AS mean_rev,
    MAX(revenue) AS max_rev
FROM ab_test_clean
WHERE is_payer = 1
GROUP BY testgroup, payer_segment
ORDER BY testgroup, payer_segment;

-- 3. Phân tích độ nhạy khi loại 123 tài khoản VIP (37.293-37.433) ở Nhóm A
SELECT
    testgroup,
    SUM(CASE WHEN is_whale = 0 THEN 1 ELSE 0 END) AS users_excl_whales,
    SUM(CASE WHEN is_payer = 1 AND is_whale = 0 THEN 1 ELSE 0 END) AS payers_excl_whales,
    100.0 * SUM(CASE WHEN is_payer = 1 AND is_whale = 0 THEN 1 ELSE 0 END)
        / SUM(CASE WHEN is_whale = 0 THEN 1 ELSE 0 END) AS cr_excl_whales_pct,
    SUM(revenue_excl_whale) AS rev_excl_whales,
    1.0 * SUM(revenue_excl_whale) / SUM(CASE WHEN is_whale = 0 THEN 1 ELSE 0 END) AS arpu_excl_whales,
    1.0 * SUM(revenue_excl_whale) / SUM(CASE WHEN is_payer = 1 AND is_whale = 0 THEN 1 ELSE 0 END) AS arppu_excl_whales
FROM ab_test_clean
GROUP BY testgroup
ORDER BY testgroup;

-- 4. Kiểm tra cân bằng lưu lượng và phân bố VIP qua 10 phân vị user_id
SELECT
    uid_decile,
    MIN(user_id) AS uid_min,
    MAX(user_id) AS uid_max,
    SUM(CASE WHEN testgroup = 'a' THEN 1 ELSE 0 END) AS n_a,
    SUM(CASE WHEN testgroup = 'b' THEN 1 ELSE 0 END) AS n_b,
    100.0 * SUM(CASE WHEN testgroup = 'b' THEN 1 ELSE 0 END) / COUNT(*) AS share_b_pct,
    SUM(is_whale) AS a_whales,
    SUM(CASE WHEN testgroup = 'a' AND is_payer = 1 AND is_whale = 0 THEN 1 ELSE 0 END) AS a_std_payers,
    SUM(CASE WHEN testgroup = 'b' AND is_payer = 1 THEN 1 ELSE 0 END) AS b_payers,
    SUM(CASE WHEN testgroup = 'a' THEN revenue ELSE 0 END) AS rev_a,
    SUM(CASE WHEN testgroup = 'b' THEN revenue ELSE 0 END) AS rev_b
FROM ab_test_clean
GROUP BY uid_decile
ORDER BY uid_decile;

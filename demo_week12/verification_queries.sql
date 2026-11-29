-- ============================================================================
-- FORMULA 1 BI — BỘ TRUY VẤN SQL ĐỐI SOÁT TRỰC TIẾP CHO DEMO TUẦN 12 (01/12/2026)
-- Mở sẵn file này trong SSMS / Azure Data Studio trước khi lên demo!
-- Cách dùng: Bôi đen từng khối [Q1]..[Q8] và bấm F5 để đối chiếu trước mặt cô.
-- ============================================================================
USE F1_BI;
GO

-- ----------------------------------------------------------------------------
-- [Q1] KIỂM TRA SỐ DÒNG TỔNG THỂ STAGING & DATA WAREHOUSE
-- Dùng trước & sau khi bấm Run@once Incremental (0 -> 27.238 -> 27.568)
-- ----------------------------------------------------------------------------
SELECT '1. stg.results'        AS TableName, COUNT(*) AS RowCnt FROM stg.results
UNION ALL
SELECT '2. dw.FactRaceResult',               COUNT(*)           FROM dw.FactRaceResult
UNION ALL
SELECT '3. dw.DimRace',                      COUNT(*)           FROM dw.DimRace
UNION ALL
SELECT '4. dw.DimDriver',                    COUNT(*)           FROM dw.DimDriver
UNION ALL
SELECT '5. dw.DimConstructor',               COUNT(*)           FROM dw.DimConstructor
UNION ALL
SELECT '6. dw.DimCircuit',                   COUNT(*)           FROM dw.DimCircuit
UNION ALL
SELECT '7. dw.DimStatus',                    COUNT(*)           FROM dw.DimStatus;
GO

-- ----------------------------------------------------------------------------
-- [Q2] KIỂM TRA PHÂN BỐ NĂM MỚI NHẤT TRONG DW (CHỨNG MINH THÊM MÙA 2026)
-- Trước Batch 2: dừng ở 2025 (479 dòng). Sau Batch 2: có thêm 2026 (330 dòng)!
-- ----------------------------------------------------------------------------
SELECT TOP 5
    r.season_year,
    COUNT(DISTINCT f.race_sk) AS races_count,
    COUNT(*)                  AS entries_count,
    SUM(f.points)             AS total_points
FROM dw.FactRaceResult f
JOIN dw.DimRace r ON f.race_sk = r.race_sk
GROUP BY r.season_year
ORDER BY r.season_year DESC;
GO

-- ----------------------------------------------------------------------------
-- [Q3] NHẬT KÝ CHẠY ETL & BẰNG CHỨNG ATOMIC ROLLBACK (ctl.etl_run_log)
-- Dùng ngay sau test case dữ liệu đúng và test case dữ liệu sai
-- ----------------------------------------------------------------------------
SELECT TOP 10
    started_at_utc,
    target_table,
    load_mode,
    batch_key,
    run_status,
    rows_read,
    rows_written,
    rows_rejected,
    error_message
FROM ctl.etl_run_log
ORDER BY started_at_utc DESC;
GO

-- ----------------------------------------------------------------------------
-- [Q4] KIỂM CHỨNG UNKNOWN MEMBER (SK = -1) KHI DEMO ORPHAN FK (driverId=999999)
-- Chứng minh Fact KHÔNG mất dòng khi Dim chưa kịp có driver mới!
-- ----------------------------------------------------------------------------
SELECT
    f.source_result_id,
    f.driver_sk,
    d.full_name,
    f.points
FROM dw.FactRaceResult f
JOIN dw.DimDriver d ON f.driver_sk = d.driver_sk
WHERE f.driver_sk = -1;
GO

-- ----------------------------------------------------------------------------
-- [Q5] SOI 3 BẢN GHI VI PHẠM KHI THÊM RULE `points > 26` (ABU DHABI GP 2014)
-- Dùng để giải thích cho cô vì sao thêm rule `points > 26` bị FAIL 3 dòng thật!
-- ----------------------------------------------------------------------------
SELECT
    f.source_result_id,
    r.season_year,
    r.race_name,
    d.full_name,
    f.finish_position,
    f.points
FROM dw.FactRaceResult f
JOIN dw.DimRace   r ON f.race_sk   = r.race_sk
JOIN dw.DimDriver d ON f.driver_sk = d.driver_sk
WHERE f.points > 26
ORDER BY f.points DESC;
GO

-- ----------------------------------------------------------------------------
-- [Q6] ĐỐI CHIẾU KPI TRƯỚC & SAU KHI ĐỔI ĐỊNH NGHĨA `is_podium` (TOP 3 -> TOP 5)
-- - Baseline gốc (Top 3):         is_podium_count = 3.513
-- - Sau dbt build thường:         VẪN LÀ 3.513 (bẫy incremental!)
-- - Sau dbt build --full-refresh: NHẢY LÊN 5.857 (đã backfill toàn bộ lịch sử!)
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                AS total_entries,
    SUM(CASE WHEN is_podium = 1 THEN 1 ELSE 0 END)          AS is_podium_flag_count,
    SUM(CASE WHEN finish_position BETWEEN 1 AND 3 THEN 1 ELSE 0 END) AS actual_top3,
    SUM(CASE WHEN finish_position BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS actual_top5
FROM dw.FactRaceResult;
GO

-- ----------------------------------------------------------------------------
-- [Q7] ĐỐI SOÁT ĐÚNG 6 KPI CARDS TRANG 1 POWER BI + CHỈ SỐ TRANG 2 & 3
-- Thứ tự 6 cột đầu khớp 1-1 từ trái sang phải với 6 KPI Cards Trang 1 Overview:
--   1) Tổng chặng Grand Prix : 1.164
--   2) Tổng số tay đua       : 865   (tay đua có xuất hiện trong FactRaceResult)
--   3) Tổng số đội đua       : 213   (đội đua có xuất hiện trong FactRaceResult)
--   4) Tổng lượt tham gia    : 27.568
--   5) Tổng điểm số lịch sử  : 57.126,05
--   6) Tỷ lệ hoàn thành      : 59,83% (hiển thị 59.8% trên Power BI Card)
-- Kèm thêm đối soát Trang 2 & 3: Wins=1.167 | Podiums=3.513 | BQ4 n=16.434
-- ----------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT race_sk)                                                           AS tong_chang_gp,
    COUNT(DISTINCT driver_sk)                                                         AS tong_so_tay_dua,
    COUNT(DISTINCT constructor_sk)                                                    AS tong_so_doi_dua,
    COUNT(*)                                                                          AS tong_luot_tham_gia,
    SUM(points)                                                                       AS tong_diem_lich_su,
    CAST(
        SUM(CASE WHEN finish_position IS NOT NULL THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)
    )                                                                                 AS ty_le_hoan_thanh_pct,
    -- Bổ sung đối soát Trang 2 & Trang 3
    SUM(CASE WHEN position_order = 1 THEN 1 ELSE 0 END)                               AS total_wins,
    SUM(CASE WHEN finish_position BETWEEN 1 AND 3 THEN 1 ELSE 0 END)                  AS total_podiums,
    SUM(CASE WHEN finish_position IS NOT NULL THEN 1 ELSE 0 END)                      AS classified_entries,
    SUM(CASE WHEN finish_position IS NULL THEN 1 ELSE 0 END)                          AS non_classified_entries,
    SUM(CASE WHEN grid_position > 0 AND finish_position IS NOT NULL THEN 1 ELSE 0 END) AS bq4_sample_n
FROM dw.FactRaceResult;
GO

-- ----------------------------------------------------------------------------
-- [Q8] ĐỐI SOÁT 5 KPI CARDS TRANG 4 POWER BI (ETL MONITORING VIEW)
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                  AS total_runs,
    SUM(is_success)                                           AS success_runs,
    SUM(is_failed)                                            AS failed_runs,
    CAST(SUM(is_success) * 100.0 / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS success_rate_pct,
    CAST(AVG(duration_sec) AS DECIMAL(10,2))                  AS avg_duration_sec,
    SUM(rows_written)                                         AS total_rows_written,
    SUM(rows_rejected)                                        AS total_rows_rejected
FROM ctl.vw_etl_run_monitoring;
GO

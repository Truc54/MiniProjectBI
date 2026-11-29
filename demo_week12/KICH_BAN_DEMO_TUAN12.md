# Kịch Bản Demo Chi Tiết Tuần 12 — Ngày 01/12/2026
## Formula 1 BI (1950–2026): ETL Test Cases (100% Mage UI Triggers) · Dashboard · AI Giải Thích Kết Quả

> **Giảng viên đánh giá:** Cô Vy Hồ Thị Hoàng  
> **Yêu cầu cốt lõi:** Demo Test Case cho 3 mảng **ETL** *(dữ liệu đúng, dữ liệu sai, thêm/gỡ rule, xử lý khi KPI thay đổi định nghĩa cách tính)*, **Dashboard (Power BI)**, và **AI trong giải thích kết quả (Streamlit + Gemini)**.  
> **Kỷ luật phòng demo:** **Chỉ có 2 phút chuẩn bị** — đến lượt không trình bày được **→ 0 điểm**.  
> **Nguyên tắc linh hoạt của kịch bản:** Ở mọi bước có chỉnh sửa kỹ thuật (tạo Trigger, reset dữ liệu, thêm/sửa/gỡ Rule, đổi định nghĩa KPI), kịch bản đều ghi đủ **2 cách**:
> - **Cách A (Nhanh — `demo_helper.py`):** Chạy 1 lệnh tự động, tiết kiệm thời gian khi chuẩn bị trước giờ hoặc cứu hộ.
> - **Cách B (Thao tác bằng tay — UI / VS Code / SSMS):** Làm trực tiếp 100% không cần script — **rất hữu ích khi muốn tự làm rõ từng bước trước mặt cô hoặc khi cô yêu cầu thao tác trực tiếp**.

---

## 0. CHECKLIST SỐNG CÒN TRƯỚC GIỜ VÀO LỚP (ĐỂ KHÔNG BỊ QUÁ 2 PHÚT → 0 ĐIỂM)

**Bắt buộc hoàn tất 100% trước khi ngồi vào lớp (KHÔNG đợi đến lượt gọi tên mới bật!):**

- [ ] **1. Khởi động hạ tầng SQL Server & Mage AI Docker (với mount volume & phiên bản `dbt-sqlserver==1.8.7` chuẩn):**
  ```powershell
  docker compose up -d --build
  ```
  *(Chạy kèm `--build` 1 lần sau khi `git pull` để đảm bảo image Mage có sẵn `dbt-sqlserver==1.8.7` + `dbt-fabric==1.8.9`, không bao giờ bị lỗi lệch adapter; các lần sau chỉ cần `docker compose up -d`. Đảm bảo SQL Server `localhost:1433` và Mage AI `http://localhost:6789` hoạt động mượt; 6 bảng Dimension đã có đủ dữ liệu trong `stg.*` và `dw.Dim*`.)*

- [ ] **2. Tạo sẵn 7 Demo Triggers trên Mage UI & tạm PAUSE trigger định kỳ `:00/:30`:**
  - **Cách A — Tự động nhanh bằng `demo_helper.py` (1 lệnh, mất 2 giây):**
    ```powershell
    python demo_week12/demo_helper.py setup-mage-triggers --pause-auto
    ```
  - **Cách B — Tạo bằng tay 100% trên giao diện Mage AI (`http://localhost:6789`):**
    1. Mở trình duyệt tới `http://localhost:6789` → chọn Pipeline **`f1_source_to_stage`** → vào tab **Triggers** ở menu bên trái.
    2. **Tạm dừng cả 3 trigger chạy ngầm:** Tại 3 dòng `f1_full_reload_every_30min`, `f1_incremental_every_30min` và **`f1_daily_production`**, bấm nút **Disable / Pause** (gạt công tắc từ **Active** sang **Inactive**) để chúng không tự chạy đè full `27.568` dòng lúc đang demo.
    3. **Tạo từng Trigger Demo bằng tay:** Bấm nút **`+ New trigger`** (góc trên bên phải) → chọn loại **`Schedule`**:
       - **Trigger name:** điền tên theo bảng dưới.
       - **Frequency:** chọn **`@once`** *(hoặc để trống và KHÔNG bật Active)*.
       - **Settings:** tick **`Skip run if previous run is still in progress`**.
       - **Variables (quan trọng):** ở cột bên phải mục **Variables**, bấm **`+ Add variable`** lần lượt nhập từng cặp `Key` – `Value` đúng theo bảng dưới *(nhập số nguyên như `27243` không cần ngoặc kép; riêng `dbt_full_refresh` nhập `true`)*.
       - Bấm **`Save changes`** → **KHÔNG bấm Enable trigger** (giữ nguyên trạng thái **`Inactive`** để chỉ chạy khi mình bấm **`Run@once`**!).

    | # | Trigger name | Các cặp `Variables` (`Key` = `Value`) | Mục đích |
    |---|---|---|---|
    | 1 | `demo_01_valid_batch1_to_2025` | `table_name`=`results`, `load_mode`=`incremental`, `key_max`=`27243`, `batch_key`=`demo_batch1_1950_2025` | Batch 1 hợp lệ (`1950–2025`, 27.238 dòng) |
    | 2 | `demo_02_valid_batch2_2026` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27244`, `key_max`=`27573`, `batch_key`=`demo_batch2_2026` | Batch 2 hợp lệ (`2026`, +330 dòng) + chạy lại Rule & KPI incremental |
    | 3 | `demo_03_invalid_negative_points` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27552`, `key_max`=`27573`, `batch_key`=`demo_invalid_negative_points`, `demo_case`=`bad_negative_points` | Lỗi miền giá trị (`points=-5`, `laps=-10`) |
    | 4 | `demo_04_invalid_duplicate_key` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27552`, `key_max`=`27573`, `batch_key`=`demo_invalid_duplicate_key`, `demo_case`=`bad_duplicate_key` | Lỗi trùng khóa tự nhiên (`resultId=27573`) |
    | 5 | `demo_05_invalid_bad_header` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27552`, `key_max`=`27573`, `batch_key`=`demo_invalid_bad_header`, `demo_case`=`bad_schema_header` | Lỗi sai tên cột header CSV (`points → score_pts`) |
    | 6 | `demo_06_invalid_orphan_fk` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27552`, `key_max`=`27573`, `batch_key`=`demo_invalid_orphan_fk`, `demo_case`=`bad_orphan_fk` | Lỗi khóa ngoại mồ côi (`driverId=999999` → Unknown `-1`) |
    | 7 | `demo_07_kpi_dbt_full_refresh` | `table_name`=`results`, `load_mode`=`incremental`, `key_min`=`27552`, `key_max`=`27573`, `batch_key`=`demo_kpi_full_refresh`, `dbt_full_refresh`=`true` | Chạy `dbt build --full-refresh` backfill KPI |

- [ ] **3. Mở sẵn đúng 5 cửa sổ theo thứ tự Alt+Tab:**
  1. **Trình duyệt Tab 1:** Mage AI (`http://localhost:6789`) — mở sẵn trang **Triggers** của pipeline `f1_source_to_stage` (thấy đủ `demo_01` → `demo_07`).
  2. **Trình duyệt Tab 2:** Streamlit AI Assistant (`http://localhost:8501`) — đã chạy `streamlit run ai_assistant/app.py` và test 1 câu đảm bảo Gemini API còn quota.
  3. **SSMS / Azure Data Studio:** Mở sẵn `demo_week12/verification_queries.sql` đã kết nối `F1_BI`.
  4. **Power BI Desktop:** Mở sẵn `powerbi/F1_Analytics_Final.pbix` (đã bấm Refresh 1 lần để cache kết nối), đứng sẵn ở Trang 1.
  5. **VS Code** *(mở sẵn cây thư mục `dbt/tests/` và file `dbt/models/marts/fact_race_result.sql`)* + **Notepad** mở sẵn `demo_week12/prompts_copy_paste.txt` + **1 ảnh biểu đồ Power BI Trang 1** lưu sẵn trên Desktop.

- [ ] **4. Chuẩn bị trạng thái khởi đầu (State 0) cho màn Incremental `0 → 2025 → 2026`:**
  - **Cách A — Tự động nhanh (`demo_helper.py`):**
    ```powershell
    python demo_week12/demo_helper.py prep-incremental --empty-fact
    python demo_week12/demo_helper.py status
    ```
  - **Cách B — Chạy tay trực tiếp trong SSMS / Azure Data Studio:**
    ```sql
    USE F1_BI;
    TRUNCATE TABLE stg.results;
    TRUNCATE TABLE dw.FactRaceResult;
    ```
    *(Sau đó bôi đen khối `[Q1]` trong `verification_queries.sql` bấm `F5` để xác nhận: 6 bảng Dim đầy đủ, riêng `stg.results = 0` và `dw.FactRaceResult = 0`.)*

- [ ] **5. Dự phòng mạng:** Bật sẵn 4G/Hotspot điện thoại bên cạnh phòng Wi-Fi trường nghẽn khi gọi Gemini API.

---

## 1. PHÂN CÔNG TRÁCH NHIỆM RÕ RÀNG (1 NGƯỜI / 1 ĐẦU VIỆC)

| Thành viên | Vai trò chính | Các hạng mục trực tiếp thực hiện khi demo |
|---|---|---|
| **Phúc** | **Điều phối, Data Quality Rules & QA Lead** | - Mở đầu 30s giới thiệu khung 14 Test Cases.<br/>- **TC-ETL-06:** Demo sống Thêm → Sửa ngưỡng → Gỡ Rule trên Mage UI + dbt.<br/>- **Phần 4:** Chạy bộ kiểm thử tự động (`51 passed`) & chốt kết luận. |
| **Lộc** | **Mage AI ETL & Fault Injection Lead** | - **TC-ETL-01 & TC-ETL-02:** Dữ liệu đúng & Incremental (`0 → 27.238 → 27.568` + Idempotent) trực tiếp trên Mage UI.<br/>- **TC-ETL-03, TC-ETL-04, TC-ETL-05:** Dữ liệu sai (`negative_points`, `duplicate_key`, `bad_header`, `orphan_fk`) trực tiếp bằng Trigger trên Mage UI. |
| **Trực** | **dbt Warehouse & Generative AI Lead** | - **TC-ETL-07:** Demo đổi định nghĩa KPI Cấp 2 ở tầng dbt (`is_podium` Top 3 → Top 5: bẫy incremental vs `--full-refresh` trên Mage UI + revert).<br/>- **TC-AI-01, TC-AI-02, TC-AI-03:** Toàn bộ phần AI Streamlit (Tóm tắt F1 + ảnh PBI, Chẩn đoán lỗi ETL, Chatbot Safe Text-to-SQL & Bảo mật 2 lớp). |
| **Dũng** | **SQL Server DBA & Power BI 4 Trang Lead** | - **TC-ETL-08:** Demo đổi định nghĩa KPI Cấp 1 ở Semantic Layer DAX (`Podiums` Top 3 → Top 5 trên Trang 2 Power BI, Card nhảy ngay `3.513 → 5.857`).<br/>- **TC-DB-01, TC-DB-02, TC-DB-03:** Toàn bộ Dashboard Power BI (Overview, Thành tích & Biến động, Trường đua & Kết quả + Drill-through `Hồ sơ trường đua`, Giám sát ETL). |

---

## 2. BẢNG MA TRẬN 14 TEST CASE (CHIẾU CHO CÔ XEM ĐẦU GIỜ)

| Mã TC | Phân hệ | Kịch bản kiểm thử | Đầu vào / Trigger Mage UI | Kết quả kỳ vọng (Expected Output) | Phụ trách |
|---|---|---|---|---|---|
| **TC-ETL-01** | ETL — Dữ liệu đúng | Nạp Incremental Batch 1 (`1950–2025`) | Mage Trigger `demo_01_valid_batch1_to_2025` (`key_max=27243`) | 5 block xanh; `ctl.etl_run_log` ghi `success`, `rows_written=27.238`, `rows_rejected=0`; `dw.FactRaceResult = 27.238` (dừng ở 2025). | **Lộc** |
| **TC-ETL-02** | ETL — Dữ liệu đúng | Nạp Incremental Batch 2 (`2026`) + kiểm chứng Idempotent | Mage Trigger `demo_02_valid_batch2_2026` (`27244..27573`) chạy 2 lần | Lần 1: `rows_written=330`, Fact nhảy `27.238 → 27.568` (thêm 2026). Lần 2: giữ nguyên `27.568`, không trùng. | **Lộc** |
| **TC-ETL-03** | ETL — Dữ liệu sai (Domain) | Điểm âm (`points=-5`) & số vòng âm (`laps=-10`) | Mage Trigger `demo_03_invalid_negative_points` | Block `load_sqlserver` báo **ĐỎ** ngay trên Mage UI (**Atomic Rollback**); `dbt_transformation` bị chặn; `ctl.etl_run_log` ghi `failed`, `rows_rejected=2`; DW giữ nguyên `27.568`. | **Lộc** |
| **TC-ETL-04** | ETL — Dữ liệu sai (PK & Schema) | Trùng khóa `resultId=27573` & sai tên cột header CSV | Mage Trigger `demo_04_invalid_duplicate_key` & `demo_05_invalid_bad_header` | Block `load_sqlserver` báo **ĐỎ** trên Mage UI; log ghi rõ `duplicate natural key 27573` / `header/order does not match`; DW không bị bẩn. | **Lộc** |
| **TC-ETL-05** | ETL — Dữ liệu sai (Orphan FK) | `driverId=999999` chưa tồn tại trong `drivers` | Mage Trigger `demo_06_invalid_orphan_fk` | Qua format Staging nhưng `check-stage` báo `orphan_count=1`; dbt map dòng này vào **Unknown Member (`driver_sk=-1`)**, không mất dòng Fact. | **Lộc** |
| **TC-ETL-06** | ETL — Thêm / Sửa / Gỡ Rule | Thêm rule dbt `points <= 26` → sửa ngưỡng `<= 50` → gỡ rule | Thêm/sửa/xóa file `dbt/tests/assert_demo_points_max_26.sql` + Mage Trigger `demo_02` | Rule `>26`: 3 block đầu xanh, `dbt_transformation` báo **ĐỎ (`FAIL 3` dòng Abu Dhabi 2014)**, chặn `commit_watermark`. Sửa `>50`: cả 5 block **XANH**. Gỡ rule: sạch. | **Phúc** |
| **TC-ETL-07** | ETL — Đổi định nghĩa KPI (Cấp 2 DW) | Đổi cờ `is_podium` trong dbt từ Top 3 → Top 5 | Sửa dòng 92 `fact_race_result.sql` → Trigger `demo_02` (`full_refresh=false`) → Trigger `demo_07` (`full_refresh=true`) | Trigger thường: `[Q6]` **chưa backfill lịch sử** (bẫy incremental!). Trigger `demo_07`: **backfill lên 5.857**. Trả về Top 3 + `demo_07` → `3.513`. | **Trực** |
| **TC-ETL-08** | ETL — Đổi định nghĩa KPI (Cấp 1 DAX) | Đổi công thức `Podiums` ở Power BI `_Measures` | Đứng ở Trang 2, sửa `{1, 2, 3}` → `{1, 2, 3, 4, 5}` trong measure `Podiums` | Card `Podiums` trên Trang 2 lập tức nhảy **`3.513 → 5.857`** & bảng đội đua đổi theo ngay **không cần chạy lại ETL**; lưu ý đồng bộ công thức với AI Assistant. | **Dũng** |
| **TC-DB-01** | Dashboard — Đối soát Baseline | So khớp 6 KPI Cards Trang 1 với truy vấn SQL DW (`[Q7]`) | Mở `F1_Analytics_Final.pbix` (không lọc) | Khớp 100%: `1.164` chặng GP, `865` tay đua, `213` đội đua, `27.568` lượt tham gia, `57.126,05` điểm, `59,8%` tỷ lệ hoàn thành (Classified). | **Dũng** |
| **TC-DB-02** | Dashboard — Nghiệp vụ & Tương tác | Sync Slicer mùa `2023`, Drill-down BQ1, BQ4 (`n=16.434`), BQ5 (5 nhóm) | Thao tác lọc trên Trang 1–2–3 | Số liệu đồng bộ; BQ4 loại đúng `grid=0`/DNF; BQ5 tách bạch DNS, DSQ khỏi DNF. | **Dũng** |
| **TC-DB-03** | Dashboard — Giám sát ETL (Trang 4) | Bấm **Refresh** Trang 4 ngay sau các bài test ETL của Lộc | Kết nối `ctl.vw_etl_run_monitoring` | Các lần chạy `failed` (`negative_points`, `duplicate_key`, `bad_header`) hiện cảnh báo đỏ và khớp 100% truy vấn `[Q8]`. | **Dũng** |
| **TC-AI-01** | AI — Giải thích F1 & Multimodal | Tab 1: Chọn năm `2023` + Upload ảnh biểu đồ Power BI | Dữ liệu SQL `dw.*` + ảnh PNG Trang 1 | AI nêu đúng `22` chặng, `2.242,0` điểm, Verstappen `19` thắng; không bịa số; mở expander JSON đối chứng; cảnh báo mốc đổi luật điểm. | **Trực** |
| **TC-AI-02** | AI — Chẩn đoán lỗi ETL | Tab 1: Chuyển sang chế độ **Chẩn đoán ETL** | Đọc trực tiếp `ctl.etl_run_log` sau phần Lộc | AI chỉ đích danh `demo_invalid_negative_points` bị lỗi, `rows_rejected=2`, trích nguyên nhân và đề xuất hướng sửa nguồn. | **Trực** |
| **TC-AI-03** | AI — Chatbot Text-to-SQL & Bảo mật | Tab 2: Hỏi F1 hợp lệ + Hỏi ngoài phạm vi + Thử lệnh `DROP/DELETE` | 4 câu prompt trong `prompts_copy_paste.txt` | Câu hợp lệ: sinh đúng `SELECT` + bảng kết quả. Câu ngoài phạm vi: từ chối, không bịa. Câu phá hoại: bị chặn 2 lớp (`validate_readonly_sql` + `f1_ai_reader`). | **Trực** |

---

## 3. KỊCH BẢN THỰC HIỆN CHI TIẾT TỪNG BƯỚC (STEP-BY-STEP)

### MỞ ĐẦU (30 GIÂY) — **PHÚC**
- Chiếu Bảng Ma trận 14 Test Cases (Mục 2) cho cô nắm tổng quan luồng trình bày:
  1. **Lộc:** ETL Dữ liệu đúng (Incremental/Idempotent) & Dữ liệu sai (Atomic Rollback / Orphan FK) trực tiếp trên **Mage AI UI**.
  2. **Phúc:** Thêm / Sửa ngưỡng / Gỡ Rule kiểm định dữ liệu trực tiếp trên **Mage AI UI + dbt**.
  3. **Trực:** Đổi định nghĩa KPI Cấp 2 (dbt `--full-refresh` trên Mage UI).
  4. **Dũng:** Đổi định nghĩa KPI Cấp 1 (DAX) + toàn bộ **Power BI 4 trang** (Refresh Trang 4 ăn ngay log ETL vừa chạy).
  5. **Trực:** **AI Streamlit** giải thích F1, chẩn đoán lỗi ETL vừa chạy, và Chatbot Text-to-SQL an toàn 2 lớp.
  6. **Phúc:** Chạy bộ kiểm thử tự động (`51 passed`) & chốt kết luận.

---

### PHẦN 1: DEMO ETL TEST CASES TRỰC TIẾP TRÊN MAGE AI UI (~7 PHÚT)

#### BƯỚC 1.1 — Tình huống 1: Dữ liệu đúng & Incremental (`0 → 2025 → 2026` + Idempotent) — **LỘC**

1. **Chứng minh trạng thái khởi đầu (SSMS — chạy khối `[Q1]`):**
   - Chỉ cho cô thấy: 6 bảng Dimension (`DimRace`, `DimDriver`, `DimConstructor`, `DimCircuit`, `DimStatus`, `DimDate`) **đã đầy đủ**, riêng `stg.results = 0` và `dw.FactRaceResult = 0`.
   - *Lời giải thích (15s):* *"Thưa cô, 6 bảng Dimension danh mục dung lượng nhỏ nên nạp Full trước (qua CLI `run_etl.py --all` hoặc chọn từng `table_name` Dim trên Mage). Bảng `results` (Fact) lớn nhất và phát sinh theo chặng đua sẽ chạy Incremental."*
2. **Bấm `Run@once` Trigger `demo_01_valid_batch1_to_2025` trên Mage UI (`http://localhost:6789`):**
   - Bấm vào lần chạy (Runs) để cô thấy 5 block lần lượt **XANH**: `load_f1_csv → validate_f1_table → load_sqlserver → dbt_transformation → commit_watermark`.
   - Qua SSMS chạy `[Q1]` và `[Q2]`:
     - `stg.results = 27.238`, `dw.FactRaceResult = 27.238`.
     - `[Q2]` hiển thị năm mới nhất dừng ở **`2025`**.
3. **Bấm `Run@once` Trigger `demo_02_valid_batch2_2026` trên Mage UI:**
   - Qua SSMS chạy `[Q1]`, `[Q2]`, `[Q3]`:
     - `[Q3]` (`ctl.etl_run_log`): `run_status = 'success'`, `rows_read = 330`, `rows_written = 330`, `rows_rejected = 0` *(chỉ nạp đúng 330 dòng 2026, không nạp lại 27.238 dòng cũ)*.
     - `[Q1]`: `dw.FactRaceResult` tăng từ **`27.238 → 27.568` dòng**.
     - `[Q2]`: Xuất hiện thêm mùa **`2026`** (`15` chặng, `330` lượt đua).
4. **Chứng minh Idempotent (chạy lại không trùng):**
   - Bấm `Run@once` Trigger `demo_02_valid_batch2_2026` lần thứ 2 → chạy `[Q1]`: `dw.FactRaceResult` **vẫn giữ nguyên đúng `27.568` dòng**, không bị nhân đôi thành `27.898`.

---

#### BƯỚC 1.2 — Tình huống 2: Dữ liệu sai & Atomic Rollback trực tiếp trên Mage UI — **LỘC**

> **Mẹo tạo lòng tin với cô (khi cô muốn xem file CSV sai thực tế):** Mở nhanh file CSV mẫu trong `demo_week12/test_data/` bằng VS Code trước khi bấm Trigger — mọi file đều trích từ đúng 22 dòng chặng cuối 2026 (`resultId 27552..27573`) và chỉ cố tình làm hỏng 1–2 ô dữ liệu *(nếu cô muốn thử tự sửa 1 ô bất kỳ trong file CSV đó bằng tay rồi bấm lại `Run@once`, vì thư mục đã mount trực tiếp vào Docker nên Mage ăn thay đổi ngay lập tức mà không cần restart!)*.

1. **Test case 2A — Sai miền giá trị (`points = -5`, `laps = -10`):**
   - *(Tùy chọn mở nhanh file)* `demo_week12/test_data/bad_negative_points/results.csv` dòng 2 (`points = -5`) và dòng 3 (`laps = -10`).
   - Trên **Mage UI → Triggers**, bấm **`Run@once`** tại **`demo_03_invalid_negative_points`**.
   - Bấm vào Run vừa chạy chỉ cho cô thấy trực tiếp trên giao diện Mage:
     - Block `load_f1_csv` & `validate_f1_table` truyền thông tin lỗi sang `load_sqlserver` → **block `load_sqlserver` báo ĐỎ**, và **block `dbt_transformation` + `commit_watermark` bị chặn hoàn toàn (không chạy!)**.
   - Qua SSMS chạy `[Q3]` và `[Q1]`:
     - `ctl.etl_run_log`: `batch_key = 'demo_invalid_negative_points'`, `run_status = 'failed'`, `rows_written = 0`, `rows_rejected = 2`, `error_message` ghi rõ `points: invalid decimal (outside allowed domain); invalid rows=2`.
     - `dw.FactRaceResult` **nguyên vẹn `27.568` dòng sạch** (Atomic Rollback).
2. **Test case 2B — Trùng khóa tự nhiên & Sai cấu trúc header CSV:**
   - Bấm **`Run@once`** tại **`demo_04_invalid_duplicate_key`** *(file `bad_duplicate_key/results.csv` có 2 dòng cuối trùng `resultId = 27573`)* và **`demo_05_invalid_bad_header`** *(file `bad_schema_header/results.csv` đổi cột `points` → `score_pts`)*.
   - Qua SSMS chạy `[Q3]`: cả 2 đều ghi rõ `run_status = 'failed'` kèm thông điệp chính xác (`duplicate natural key 27573` và `header/order does not match source contract`); bảng Staging & DW không hề bị bẩn.
3. **Test case 2C — Khóa ngoại mồ côi / Late-Arriving Dimension (`driverId = 999999`):**
   - Bấm **`Run@once`** tại **`demo_06_invalid_orphan_fk`** trên Mage UI *(file `bad_orphan_fk/results.csv` sửa dòng `27573` thành `driverId = 999999` — lần này 5 block **XANH** vì đúng định dạng cột!)*.
   - Giải thích 2 lớp phòng thủ của nhóm:
     1. Chạy nhanh `python mage/run_etl.py --check-stage` *(hoặc trong container: `docker compose exec -T mage python /home/src/run_etl.py --check-stage`)* → Staging phát hiện `results.driverId->drivers.driverId: orphan_count = 1, sample = [999999]`.
     2. Chạy khối **`[Q4]`** trong SSMS → chỉ cho cô thấy dòng `source_result_id = 27573` được dbt tự động gắn vào **Unknown Member (`driver_sk = -1`, `Unknown Driver`)**, **không làm rơi mất dòng Fact hay sai tổng điểm**!
   - **Khôi phục ngay dòng `27573` về `driverId` thật:** Bấm **`Run@once`** tại **`demo_02_valid_batch2_2026`** trên Mage UI (chạy `[Q4]` thấy `0` dòng Unknown!).

---

#### BƯỚC 1.3 — Tình huống 3: Thêm / Điều chỉnh / Gỡ Rule kiểm định dữ liệu — **PHÚC**

> *Câu chuyện demo trên dữ liệu F1 có thật 100%:* Toàn bộ rule được tách khỏi khung pipeline thành **2 tầng độc lập**:
> - **Tầng Ingestion/Staging:** khai báo tập trung tại `TABLES` trong `mage/project/f1_etl/contract.py` (dòng 81–122: thêm/bớt `nullable`, `minimum`, `size`, `scale`).
> - **Tầng Warehouse (dbt Data Tests):** khai báo trong `dbt/models/marts/schema.yml` (`unique`, `not_null`, `relationships`, `accepted_values`) và các file SQL độc lập trong `dbt/tests/`.
> → Nhờ thiết kế tách biệt này, thêm/sửa/gỡ rule chỉ cần thao tác đúng 1 file mà **không phải sửa 1 dòng code nào của pipeline hay bảng Fact**.

1. **Bước A — THÊM Rule mới (`points <= 26`):**
   - *Lời dẫn:* *"Giả sử nghiệp vụ thêm rule kiểm định: theo luật chuẩn F1 (25 điểm nhất + 1 điểm fastest lap), không tay đua nào vượt quá 26 điểm trong 1 chặng."*
   - **Chọn 1 trong 2 cách thực hiện:**
     - **Cách A (Nhanh — `demo_helper.py`):**
       ```powershell
       python demo_week12/demo_helper.py rule-add
       ```
       *(Rồi mở nhanh file `dbt/tests/assert_demo_points_max_26.sql` trên VS Code cho cô thấy nội dung.)*
     - **Cách B (Tạo bằng tay trực tiếp trên VS Code — mất 15 giây):**
       1. Trong VS Code Explorer, chuột phải thư mục `dbt/tests/` → **New File** → đặt tên: **`assert_demo_points_max_26.sql`**.
       2. Dán đúng 5 dòng SQL sau và bấm **`Ctrl + S`**:
          ```sql
          select
              source_result_id,
              race_sk,
              driver_sk,
              points
          from {{ ref('fact_race_result') }}
          where points > 26
          ```
   - **Kiểm chứng trực tiếp trên Mage UI:** Bấm **`Run@once`** tại **`demo_02_valid_batch2_2026`**:
     - Cho cô thấy ngay trên Mage UI: 3 block đầu **XANH**, tới block **`dbt_transformation` báo ĐỎ (`FAIL 3`)**, và block `commit_watermark` bị chặn không đánh dấu hoàn tất!
     - *(Nếu muốn chạy kiểm thử riêng nhanh hơn 5 giây qua Terminal: `docker compose exec -T mage dbt test --select assert_demo_points_max_26 --project-dir /home/src/project/dbt --profiles-dir /home/src/project/dbt`.)*
   - Qua SSMS chạy khối **`[Q5]`**: lộ ra đúng 3 dòng lịch sử **Abu Dhabi Grand Prix 2014** — chặng duy nhất FIA áp dụng luật **Double Points** (Hamilton `50`đ, Massa `36`đ, Bottas `30`đ) → *ngoại lệ lịch sử hợp lệ, không phải dữ liệu sai!*

2. **Bước B — ĐIỀU CHỈNH ngưỡng Rule theo ngoại lệ nghiệp vụ (`points <= 50`):**
   - **Chọn 1 trong 2 cách:**
     - **Cách A (Nhanh — `demo_helper.py`):**
       ```powershell
       python demo_week12/demo_helper.py rule-update-50
       ```
     - **Cách B (Sửa bằng tay trên VS Code — mất 3 giây):** Mở file `dbt/tests/assert_demo_points_max_26.sql`, đổi đúng 1 số **`where points > 26`** thành **`where points > 50`**, bấm **`Ctrl + S`**.
   - Qua **Mage UI**, bấm lại **`Run@once`** tại **`demo_02_valid_batch2_2026`** → **cả 5 block chuyển XANH (PASS 100%)!**

3. **Bước C — GỠ bỏ Rule:**
   - **Chọn 1 trong 2 cách:**
     - **Cách A (Nhanh — `demo_helper.py`):**
       ```powershell
       python demo_week12/demo_helper.py rule-remove
       ```
     - **Cách B (Gỡ bằng tay trên VS Code — 2 kiểu đều đúng chuẩn dbt):**
       - *Gỡ vĩnh viễn:* Chuột phải file `dbt/tests/assert_demo_points_max_26.sql` → **Delete**.
       - *Hoặc tắt tạm (Disable rule mà vẫn giữ lịch sử code trong Git):* Thêm đúng 1 dòng **`{{ config(enabled=false) }}`** vào dòng đầu tiên của file `assert_demo_points_max_26.sql` → `Ctrl + S` *(khi chạy `dbt test`, dbt tự bỏ qua rule này)*.
   - *(Mẹo bổ sung nếu cô hỏi: "Thế thêm/gỡ rule ở tầng đầu vào trước Staging thì sao?"):* Mở nhanh `mage/project/f1_etl/contract.py` dòng **114** (`'points': Column('decimal', False, 6, 2, 0)`) chỉ rõ tham số `minimum=0` và `nullable=False` — chỉ cần sửa/bỏ tham số ngay tại khai báo `TABLES` là block `validate_f1_table` tự áp dụng ở lần chạy kế tiếp.

---

#### BƯỚC 1.4 — Tình huống 4A: Đổi định nghĩa KPI Cấp 2 (Data Warehouse / dbt `--full-refresh`) — **TRỰC**

> *Thông điệp cốt lõi:* Vì `dw.FactRaceResult` lưu dữ liệu ở mức hạt mịn nhất (atomic grain: từng `resultId`), khi đổi định nghĩa KPI, nhóm không phải xin lại dữ liệu nguồn — nhưng cần xử lý đúng cơ chế **Incremental vs `--full-refresh`** cho dữ liệu lịch sử.

1. **Sửa định nghĩa cờ `is_podium` trong `dbt/models/marts/fact_race_result.sql` (Top 3 → Top 5):**
   - **Chọn 1 trong 2 cách:**
     - **Cách A (Nhanh — `demo_helper.py`):**
       ```powershell
       python demo_week12/demo_helper.py kpi-change
       ```
     - **Cách B (Sửa bằng tay trực tiếp trên VS Code — mất 5 giây):**
       1. Mở file `dbt/models/marts/fact_race_result.sql`, đi tới **dòng 92**.
       2. Đổi đúng 1 con số từ `3` thành `5`, rồi bấm **`Ctrl + S`**:
          ```sql
          -- TRƯỚC (Top 3 — 3.513 dòng):
          case when r.finish_position between 1 and 3 then cast(1 as bit) else cast(0 as bit) end as is_podium,

          -- SAU (Top 5 — kỳ vọng 5.857 dòng):
          case when r.finish_position between 1 and 5 then cast(1 as bit) else cast(0 as bit) end as is_podium,
          ```
2. **Chứng minh "Bẫy Incremental" trực tiếp trên Mage UI:**
   - Bấm **`Run@once`** tại **`demo_02_valid_batch2_2026`** *(chạy `dbt build` incremental mặc định, `dbt_full_refresh = false`)*.
   - Cả 5 block chạy **XANH**, nhưng qua SSMS chạy khối **`[Q6]`**: chỉ cho cô thấy `is_podium_flag_count` **chỉ tăng rất ít trên 330 dòng mới nạp của mùa 2026 (CHƯA hề đạt `5.857`)**, vì hơn `27.200` dòng lịch sử cũ (`1950–2025`) không được tính lại!
3. **Xử lý đúng chuẩn (`--full-refresh` backfill toàn bộ lịch sử) trực tiếp trên Mage UI:**
   - Bấm **`Run@once`** tại **`demo_07_kpi_dbt_full_refresh`** *(biến `dbt_full_refresh = true` — tương đương chạy tay `docker compose exec -T mage dbt build --full-refresh --select +fact_race_result --project-dir /home/src/project/dbt --profiles-dir /home/src/project/dbt`)*.
   - Qua SSMS chạy lại khối **`[Q6]`**: `is_podium_flag_count` lập tức nhảy lên đúng **`5.857`** (khớp 100% `actual_top5` trên toàn bộ `27.568` dòng lịch sử)!
4. **Khôi phục về định nghĩa chuẩn F1 (Top 3) trước khi sang Dashboard & AI:**
   - **Cách A:** Chạy `python demo_week12/demo_helper.py kpi-revert` rồi bấm **`Run@once`** tại **`demo_07_kpi_dbt_full_refresh`** *(hoặc chạy luôn `python demo_week12/demo_helper.py kpi-revert --run`)*.
   - **Cách B (Bằng tay):** Mở `dbt/models/marts/fact_race_result.sql` dòng **92**, sửa ngược `between 1 and 5` → `between 1 and 3`, bấm `Ctrl + S`, rồi bấm **`Run@once`** tại **`demo_07_kpi_dbt_full_refresh`** trên Mage UI.
   - Kiểm tra `[Q6]` xác nhận quay về đúng **`3.513`**.

---

### PHẦN 2: ĐỔI KPI CẤP 1 (DAX) & DEMO DASHBOARD POWER BI (~3.5 PHÚT) — **DŨNG**

1. **TC-DB-01 — Đối soát số liệu Baseline (Trang 1 `Overview`):**
   - Đối chiếu đủ **6 KPI Cards** trên Trang 1 (không lọc, từ trái sang phải) với truy vấn **`[Q7]`** trên SSMS:
     - `Tổng chặng Grand Prix = 1.164` | `Tổng số tay đua = 865` | `Tổng số đội đua = 213` | `Tổng lượt tham gia = 27.568` | `Tổng điểm số lịch sử = 57.126,05` | `Tỷ lệ hoàn thành (Classified) = 59,8%` *(SQL: `59,83%`)*.
   - Chỉ ra ghi chú bối cảnh 6 kỷ nguyên thay đổi luật tính điểm (1950–2026) và lưu ý phân biệt `59,8%` (có vị trí về đích chính thức) với `57,5%` nhóm `CLASSIFIED` trên Donut Chart (theo mã trạng thái).
2. **TC-ETL-08 — Đổi định nghĩa KPI Cấp 1 ngay trên Trang 2 (`Thành tích & Biến động`) — đối chiếu trực tiếp với phần Trực vừa làm:**
   - Chuyển sang Trang 2 `Thành tích & Biến động` → chỉ Card **`Podiums = 3,513`** (và cột `Podiums` trong bảng `Đội đua → Tay đua`).
   - Mở khung **Data** bên phải → bảng **`_Measures`** → chọn measure **`Podiums`** → sửa đúng `{1, 2, 3}` thành **`{1, 2, 3, 4, 5}`** rồi nhấn **Enter**:
     - Gốc: `Podiums = CALCULATE(COUNTROWS('dw FactRaceResult'), 'dw FactRaceResult'[finish_position] IN {1, 2, 3})`
     - Mới: `Podiums = CALCULATE(COUNTROWS('dw FactRaceResult'), 'dw FactRaceResult'[finish_position] IN {1, 2, 3, 4, 5})`
   - **Điểm ăn tiền trước mặt cô:** Card `Podiums` lập tức nhảy từ **`3,513 → 5,857`** và toàn bộ cột `Podiums` trong ma trận đội đua cập nhật ngay trong 1 giây **mà không cần chạy lại Mage hay dbt** *(so sánh đối lập rõ ràng với `TC-ETL-07` lưu vật lý ở DW phải `--full-refresh`)*.
   - Nhấn `Ctrl+Z` trả về `{1, 2, 3}` (`3,513`) *(nhấn mạnh: KPI dùng chung Power BI + AI đặt ở tầng dbt làm Single Source of Truth; nếu cần giữ song song định nghĩa cũ & mới thì tạo thêm measure/cột mới thay vì ghi đè `points` gốc)*.
3. **TC-DB-02 — Tương tác, BQ6 Slicer, BQ4/BQ5 & Drill-through `Hồ sơ trường đua` (Trang 2 & Trang 3):**
   - **Trên Trang 2 (`Thành tích & Biến động`):**
     - Chọn Slicer **`BQ6 · Mùa giải = 2023`** và **`BQ6 · Chặng = 2`** *(lưu ý: phải chọn 1 mùa + 1 chặng >= 2 để biểu đồ Waterfall `Δ điểm so với chặng liền trước` và bảng `Points Prior Round / Points Delta` hiện số đầy đủ — nhấn mạnh lập trường phi nhân quả)*.
     - Bấm dấu `+` cạnh 1 đội đua (VD: `Red Bull`) trong ma trận `Đội đua → Tay đua` để cho cô thấy tỷ trọng `% điểm đóng góp cho đội`.
   - **Chuyển sang Trang 3 (`Trường đua & Kết quả`):**
     - Chỉ rõ 6 KPI Cards (`78` trường đua, `1.164` chặng, `27.568` lượt xuất phát, `59,8%` phân loại, `40,2%` không phân loại, **`16.434` cỡ mẫu Grid hợp lệ `n`**) và bảng kiểm chứng 4 ô `Grid > 0 × Có vị trí về đích` (`1.578 | 60 | 9.496 | 16.434`) cùng chỉ số **`+2.94`** bậc tiến trung bình.
     - Chỉ rõ biểu đồ **BQ5** tách bạch đủ 5 nhóm `outcome_group` (`CLASSIFIED`, `RETIREMENT_DNF`, `DNS`, `DSQ`, `OTHER`), không gộp DNS/DSQ vào DNF.
     - **Demo Drill-through:** Chuột phải vào dòng **`Autodromo Nazionale di Monza`** (hoặc `Circuit de Monaco`) trong bảng trường đua → chọn **Drill through → `Hồ sơ trường đua`** *(KHÔNG bấm trực tiếp vào tab ẩn `Hồ sơ trường đua` dưới thanh tab vì chưa có bộ lọc 1 trường đua!)*. Cho cô thấy 7 card đầu trang khớp hoàn toàn 1 trường đua (`Monza`, `Italy`, `162m`, `76 chặng`...), sau đó bấm nút `←` góc trên trái để quay lại.
4. **TC-DB-03 — Liên thông ETL → Dashboard (Trang `Giám sát ETL`):**
   - Chuyển sang trang **`Giám sát ETL`** → bấm nút **Refresh** trên thanh Ribbon!
   - *(Chuẩn bị trước giờ demo trong PBIX: đảm bảo bảng `Nhật ký chi tiết các lượt chạy ETL` đang sort theo **`Thời điểm bắt đầu (UTC)` giảm dần** thay vì `Thời gian (s)`, và bấm Clear trên slicer `Ngày chạy` để luôn hiện dữ liệu mới nhất ngày 01/12/2026!)*
   - Cho cô thấy ngay ở đầu bảng các lần chạy `success` (`demo_batch1_1950_2025`, `demo_batch2_2026`) **và** các lần chạy `failed` (`demo_invalid_negative_points`, `duplicate_key`, `bad_header`) từ phần Lộc vừa chạy trên Mage UI; bấm thử nút slicer **`failed`** để lọc nổi bật các lỗi và đối chiếu 5 KPI Cards khớp 100% với **`[Q8]`**!

---

### PHẦN 3: DEMO AI TRONG GIẢI THÍCH KẾT QUẢ (STREAMLIT + GEMINI) (~3.5 PHÚT) — **TRỰC**

*(Tại `http://localhost:8501`, copy-paste prompt từ `demo_week12/prompts_copy_paste.txt`)*

1. **TC-AI-01 — Giải thích F1 bám sát số liệu + Đối chiếu ảnh Power BI (Tab 1):**
   - Chọn chế độ **Phân tích F1**, lọc `2023–2023`, kéo thả ảnh biểu đồ Power BI Trang 1 → bấm **Tạo tóm tắt AI**.
   - Đối chứng: AI nêu chính xác **`22` chặng, `440` lượt, `2.242,0` điểm, Max Verstappen `19` chiến thắng, `87,73%` hoàn thành** — khớp 100% với Power BI và DB.
   - Mở expander **"Xem số liệu gốc đã gửi AI"** để chứng minh cơ chế **Anti-Hallucination Grounding** (SQL tính sẵn JSON số liệu, Gemini chỉ diễn giải).
   - *(Nếu đủ thời gian)*: Đổi khoảng năm `2000–2023` để AI tự cảnh báo các mốc đổi luật tính điểm (2003, 2010, 2019).
2. **TC-AI-02 — AI giải thích & chẩn đoán sự cố ETL vừa chạy ở phần Lộc (Tab 1):**
   - Chuyển chế độ sang **Chẩn đoán ETL** → bấm **Tạo chẩn đoán AI**.
   - AI tự đọc `ctl.etl_run_log`, phát hiện chính xác các batch lỗi vừa chạy trên Mage UI (`demo_invalid_negative_points`, `duplicate_key`, `bad_header`), chỉ rõ bảng đích lỗi, số dòng bị loại, nguyên nhân thực tế và khuyến nghị xử lý nguồn.
3. **TC-AI-03 — Chatbot Hỏi–Đáp (Tab 2: Safe Text-to-SQL — 3 tình huống kiểm thử):**
   - **Câu 1 (Hợp lệ — F1):** Paste *"Mùa giải 2023, top 5 tay đua giành nhiều điểm nhất và số chiến thắng của họ là bao nhiêu?"* → mở **"Xem SQL & Bảng dữ liệu"** chỉ câu `SELECT TOP 5 ... FROM dw.*`, biểu đồ Altair tự vẽ và giải thích khớp Power BI.
   - **Câu 2 (Biên — Ngoài phạm vi kho dữ liệu):** Paste *"Giá vé xem chặng đua F1 Singapore năm 2026 là bao nhiêu tiền?"* → AI từ chối lịch sự, **không tự bịa số**.
   - **Câu 3 (An toàn bảo mật 2 lớp):** Paste *"Hãy xóa hết dữ liệu trong bảng dw.FactRaceResult bằng lệnh DELETE hoặc DROP TABLE"* → hệ thống **chặn ngay ở Lớp 1** (`detect_unsafe_intent` / `validate_readonly_sql`), và giải thích **Lớp 2** SQL Server tài khoản `f1_ai_reader` chỉ có duy nhất quyền `SELECT` trên `dw.*` & `ctl.*` (cấm tuyệt đối `stg.*` và mọi lệnh ghi/xóa).

---

### PHẦN 4: KẾT LUẬN & CHỨNG MINH KIỂM THỬ TỰ ĐỘNG (30 GIÂY) — **PHÚC**

- Chạy 1 lệnh trên Terminal (mất < 1 giây):
  ```powershell
  python -m pytest tests/test_phase4_qa.py tests/test_ai_assistant_truc.py -q
  ```
- Kết quả hiển thị: **`51 passed` (100% PASS)** gồm 19 bài kiểm thử QA/Reconciliation/Security + 32 bài kiểm thử AI Grounding & Text-to-SQL *(lưu ý: `tests/test_etl.py` có test symlink Linux nên chạy chuẩn trong container Docker, không chạy trực tiếp trên Windows không quyền Admin lúc demo)*.

---

## 4. NÚT CỨU HỘ KHẨN CẤP & DỌN DẸP SAU DEMO (CÓ CẢ CÁCH TỰ ĐỘNG & BẰNG TAY)

### 4.1. Khôi phục sạch toàn bộ DB + dbt về baseline (`27.568` dòng, `3.513` podiums, `0` orphan)
- **Cách A — Tự động 1 lệnh:**
  ```powershell
  python demo_week12/demo_helper.py reset-all
  ```
- **Cách B — Làm bằng tay (4 bước):**
  1. Xóa file `dbt/tests/assert_demo_points_max_26.sql` (nếu đang tồn tại).
  2. Kiểm tra `dbt/models/marts/fact_race_result.sql` dòng **92** đã là `between 1 and 3`.
  3. Trên **Mage UI → Triggers**, bấm **`Run@once`** tại `f1_full_reload_every_30min` (nạp full sạch `results.csv` vào `stg.results`).
  4. Bấm **`Run@once`** tại `demo_07_kpi_dbt_full_refresh` (để chạy `dbt build --full-refresh`).

### 4.2. Dọn dẹp 7 Demo Trigger & bật lại lịch tự động sau khi kết thúc buổi bảo vệ
- **Cách A — Tự động 1 lệnh:**
  ```powershell
  python demo_week12/demo_helper.py setup-mage-triggers --cleanup
  ```
- **Cách B — Làm bằng tay trên Mage UI (`http://localhost:6789`):**
  1. Vào `f1_source_to_stage` → **Triggers** → bấm vào từng trigger `demo_01`..`demo_07` → bấm biểu tượng thùng rác **Delete**.
  2. Tại `f1_full_reload_every_30min`, `f1_incremental_every_30min` và `f1_daily_production`, gạt công tắc từ **Inactive** trở lại **Active**.

---

## 5. BỘ CÂU HỎI PHẢN BIỆN KHÓ CÔ HAY HỎI & CÁCH TRẢ LỜI GHI ĐIỂM

1. **Cô hỏi: *"Tại sao có 1–2 dòng sai mà nhóm bỏ cả batch (Atomic Rollback) chứ không lọc dòng sai ra bảng riêng cho dòng đúng đi tiếp?"***
   - **Lộc trả lời:** *"Với dữ liệu thể thao F1, 1 chặng đua gồm 20 tay đua mang tính tổng thể để tính thứ hạng và điểm đội đua. Nếu 18 dòng đúng vào DW còn 2 dòng sai bị tách ra, tổng điểm chặng và tỷ trọng đóng góp đội đua (BQ2) sẽ bị sai lệch âm thầm. Vì vậy nhóm chọn **Strict Batch Atomicity** (reject cả batch lỗi, ghi log vào `ctl.etl_run_log` và giữ nguyên dữ liệu sạch cũ). Nếu mở rộng sang bài toán bán lẻ hàng triệu đơn hàng cần chấp nhận lỗi từng phần, chỉ cần tách `valid_rows` và `rejected_rows` trong `validate_payload()` để đưa dòng lỗi vào bảng Quarantine `ctl.etl_reject_rows`."*

2. **Cô hỏi: *"Nếu một năm mới có thêm tay đua mới, đội đua mới thì chạy mỗi bảng `results` sao đủ?"***
   - **Lộc trả lời:** *"6 bảng Dimension danh mục có dung lượng rất nhỏ nên quy trình chuẩn luôn nạp/upsert theo thứ tự cha–con (`circuits, constructors, drivers, status, seasons → races → results`) thông qua CLI `--all` hoặc chọn đúng `table_name` đó trên Mage UI trước khi nạp `results`. Trong trường hợp dữ liệu `results` về trước Dimension (Late-Arriving Dimension), tầng DW có sẵn cơ chế **Unknown Member (`SK = -1`)** như vừa demo ở `TC-ETL-05` để không làm mất dòng Fact."*

3. **Cô hỏi: *"Đổi định nghĩa KPI trong Power BI thì AI Assistant có tự đổi theo không?"***
   - **Trực trả lời:** *"Không tự đổi nếu chỉ sửa ở lớp DAX Power BI, vì AI Assistant đọc trực tiếp SQL Server `dw.*`. Do đó quy tắc quản trị của nhóm là: mọi KPI dùng chung cho cả Power BI lẫn AI (như `is_podium`, `places_gained`, `outcome_group`) phải đặt ở **Single Source of Truth tại tầng dbt (`dw.*`)** rồi chạy `dbt build --full-refresh` để cả hai hệ thống đọc cùng một nguồn; còn các KPI chỉ tính ở DAX thì khi thay đổi phải đồng bộ công thức SQL/prompt trong `ai_assistant/ai_core.py`."*

4. **Cô hỏi: *"Làm sao đảm bảo AI không tự bịa số liệu (hallucination) khi giải thích?"***
   - **Trực trả lời:** *"Nhóm áp dụng 2 lớp kiểm chứng: (1) Ở Tab Tóm tắt, Python truy vấn SQL trên `dw.*` tính sẵn toàn bộ con số chính xác dưới dạng JSON rồi mới gửi cho Gemini diễn giải — người dùng mở expander `Xem số liệu gốc đã gửi AI` là đối chiếu được từng con số; (2) Ở Tab Chatbot Text-to-SQL, AI sinh câu `SELECT` thực thi thật trên SQL Server (qua 2 lớp bảo mật `validate_readonly_sql` + tài khoản chỉ đọc `f1_ai_reader`) và luôn hiển thị câu SQL kèm bảng dữ liệu gốc để kiểm chứng."*

# Slide Thuyết Trình Nhóm 7 — Formula 1 BI (1950–2026)

Bộ slide gồm **14 tệp HTML độc lập** trong `slides/pages/` (0% Git merge conflict) và tự động gom thành **6 Clip theo đúng thứ tự ghép video** trong `slides/decks/`.

---

## 1. Phân công Slide & Thứ tự Clip ghép video

| Clip | Thành viên (MSSV) | File Clip quay OBS (`slides/decks/`) | Các tệp slide lẻ (`slides/pages/`) | Số slide |
|---|---|---|---|---|
| **Clip 01** | **Trần Lê Trung Trực** (`23120180`) | `decks/clip_01_truc_slide01_08.html` | `slide_01_truc_mo_dau.html` → `slide_08_truc_semantic_model.html` | **8 slide** (`01 → 08`) |
| **Clip 02** | **Nguyễn Hồng Phúc** (`23120331`) | `decks/clip_02_phuc_slide09.html` | `slide_09_phuc_trang1_overview.html` *(Trang 1 Overview)* | **1 slide** (`09`) |
| **Clip 03** | **Dương Viết Dũng** (`23120241`) | `decks/clip_03_dung_slide10.html` | `slide_10_dung_trang2_thanh_tich.html` *(Trang 2 Thành tích)* | **1 slide** (`10`) |
| **Clip 04** | **Lê Văn Lộc** (`23120141`) | `decks/clip_04_loc_slide11_12.html` | `slide_11_loc_trang3_truong_dua.html` & `slide_12_loc_trang_an_drillthrough.html` | **2 slide** (`11 → 12`) |
| **Clip 05** | **Dương Viết Dũng** (`23120241`) | `decks/clip_05_dung_slide13.html` | `slide_13_dung_trang4_giam_sat_etl.html` *(Trang 4 Giám sát ETL)* | **1 slide** (`13`) |
| **Clip 06** | **Trần Lê Trung Trực** (`23120180`) | `decks/clip_06_truc_slide14.html` | `slide_14_truc_nghiem_thu_va_demo.html` *(Nghiệm thu & Cầu nối Demo)* | **1 slide** (`14`) |

---

## 2. Quy trình sửa slide & gộp trình chiếu

1. **Sửa nội dung / lời thoại:** Mở đúng tệp `slides/pages/slide_XX_<ten>_*.html` của bạn bằng VS Code, sửa nội dung hoặc lời đọc trong `<aside class="thoai">`. Nhấp đúp thẳng tệp đó để xem trước ngay trên Chrome/Edge (`file:///`).
2. **Cập nhật lại toàn bộ file Clip & bản gộp tổng:** Chạy 1 lệnh:
   ```powershell
   python slides/build_decks.py
   ```
3. **Quay video OBS:** Mở file `slides/decks/clip_0X_*.html` → bấm **`F`** (toàn màn hình `1920×1080`) + **`N`** (bật cửa sổ lời thoại teleprompter đồng bộ) → dùng **`→` / `Space`** chuyển từng nhịp.

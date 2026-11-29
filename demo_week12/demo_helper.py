"""Week 12 Demo Helper (01/12/2026) — Formula 1 BI End-to-End Test Case Runner.

Chức năng chính:
  - Tạo bộ CSV kiểm thử lỗi độc lập trong demo_week12/test_data/ (KHÔNG sửa dataset/ gốc).
  - Kiểm tra nhanh trạng thái DB (stg.*, dw.*, ctl.etl_run_log, rule, KPI).
  - Chuẩn bị trạng thái cho demo Incremental trên Mage UI (0 -> 2025 -> 2026).
  - Chạy kịch bản dữ liệu sai (negative_points, duplicate_key, bad_header, null_required, orphan_fk).
  - Demo sống Thêm / Sửa ngưỡng / Gỡ Rule kiểm thử ở tầng dbt.
  - Demo sống Thay đổi định nghĩa KPI ở tầng dbt (minh họa bẫy incremental vs --full-refresh) & khôi phục.
  - Nút cứu hộ `reset-all` khôi phục toàn bộ hệ thống về baseline chuẩn (27.568 dòng, 3.513 podiums).

Cách chạy (từ thư mục gốc dự án):
  python demo_week12/demo_helper.py status
  python demo_week12/demo_helper.py generate-data
  python demo_week12/demo_helper.py prep-incremental --empty-fact
  python demo_week12/demo_helper.py run-invalid negative_points
  python demo_week12/demo_helper.py rule-add --run-test
  python demo_week12/demo_helper.py rule-update-50 --run-test
  python demo_week12/demo_helper.py rule-remove
  python demo_week12/demo_helper.py kpi-change --incremental
  python demo_week12/demo_helper.py kpi-change --full-refresh
  python demo_week12/demo_helper.py kpi-revert --run
  python demo_week12/demo_helper.py reset-all
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = Path(__file__).resolve().parent
TEST_DATA_DIR = DEMO_DIR / "test_data"
DATASET_DIR = ROOT / "dataset"
DBT_DIR = ROOT / "dbt"
FACT_MODEL_PATH = DBT_DIR / "models" / "marts" / "fact_race_result.sql"
DEMO_RULE_PATH = DBT_DIR / "tests" / "assert_demo_points_max_26.sql"

# Mốc chia mùa giải trong dataset/results.csv (đã kiểm chứng):
#   <= 2025: 27.238 dòng (resultId <= 27243)
#   == 2026:    330 dòng (resultId 27244 .. 27573)
#   Chặng cuối 2026 (R15 AZE): 22 dòng (resultId 27552 .. 27573)
KEY_MAX_2025 = 27243
KEY_MIN_2026 = 27244
KEY_MIN_LAST_RACE = 27552
KEY_MAX_2026 = 27573

ORIGINAL_PODIUM_LINE = (
    "    case when r.finish_position between 1 and 3 "
    "then cast(1 as bit) else cast(0 as bit) end as is_podium,"
)
CHANGED_PODIUM_LINE = (
    "    case when r.finish_position between 1 and 5 "
    "then cast(1 as bit) else cast(0 as bit) end as is_podium, -- [DEMO_KPI_TOP5]"
)

RULE_MAX_26_SQL = """-- [DEMO WEEK 12 - RULE MOI]
-- Gia dinh nghiep vu them rule: Theo luat F1 chuan (25 + 1 fastest lap),
-- khong co ket qua chang dua nao vuot qua 26 diem.
-- Chay test nay se bat dung 3 dong lich su Abu Dhabi 2014 (Double Points: 50, 36, 30 diem).
select
    source_result_id,
    race_sk,
    driver_sk,
    points
from {{ ref('fact_race_result') }}
where points > 26
"""

RULE_MAX_50_SQL = """-- [DEMO WEEK 12 - RULE DA DIEU CHINH NGUONG]
-- Sau khi phat hien 3 dong hop le tai Abu Dhabi 2014 (luat Double Points -> max 50 diem),
-- nghiep vu cap nhat nguong rule thanh points > 50 -> dbt test PASS 100%.
select
    source_result_id,
    race_sk,
    driver_sk,
    points
from {{ ref('fact_race_result') }}
where points > 50
"""


def _load_host_env() -> dict[str, str]:
    """Load .env and rewrite host.docker.internal -> localhost when running on host."""
    load_dotenv(ROOT / ".env", override=False)
    env = os.environ.copy()
    host = (env.get("MSSQL_HOST") or "").strip()
    if host.lower() == "host.docker.internal" and not Path("/.dockerenv").exists():
        env["MSSQL_HOST"] = "localhost"
    return env


def _create_sqlserver_engine():
    env = _load_host_env()
    required = ("MSSQL_HOST", "MSSQL_PORT", "MSSQL_DATABASE", "MSSQL_USERNAME", "MSSQL_PASSWORD", "MSSQL_ODBC_DRIVER")
    missing = [k for k in required if not env.get(k)]
    if missing:
        raise RuntimeError(f"Thieu bien moi truong trong .env: {', '.join(missing)}")
    url = URL.create(
        "mssql+pyodbc",
        username=env["MSSQL_USERNAME"],
        password=env["MSSQL_PASSWORD"],
        host=env["MSSQL_HOST"],
        port=int(env["MSSQL_PORT"]),
        database=env["MSSQL_DATABASE"],
        query={
            "driver": env["MSSQL_ODBC_DRIVER"],
            "Encrypt": env.get("MSSQL_ENCRYPT", "yes"),
            "TrustServerCertificate": env.get("MSSQL_TRUST_CERTIFICATE", "no"),
        },
    )
    return create_engine(url, future=True, pool_pre_ping=True, connect_args={"timeout": 10})


def _run_dbt(dbt_args: list[str]) -> int:
    """Run dbt using local binary if available, else inside running Docker `mage` container."""
    local_dbt = shutil.which("dbt")
    env = _load_host_env()
    if local_dbt:
        cmd = [
            local_dbt,
            *dbt_args,
            "--project-dir",
            str(DBT_DIR),
            "--profiles-dir",
            str(DBT_DIR),
        ]
        print(f"\n[RUN LOCAL DBT] {' '.join(cmd)}")
        proc = subprocess.run(cmd, env=env)
        return proc.returncode

    docker_bin = shutil.which("docker")
    if not docker_bin:
        print("[ERROR] Khong tim thay `dbt` cuc bo lan `docker`. Hay cai dbt hoac bat Docker Desktop.")
        return 1

    cmd = [
        docker_bin,
        "compose",
        "exec",
        "-T",
        "mage",
        "dbt",
        *dbt_args,
        "--project-dir",
        "/home/src/project/dbt",
        "--profiles-dir",
        "/home/src/project/dbt",
    ]
    print(f"\n[RUN DOCKER MAGE DBT] {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


def _read_sample_last_race_rows() -> tuple[list[str], list[list[str]]]:
    """Read header + 22 rows of the last 2026 race (resultId 27552..27573) from dataset/results.csv."""
    src = DATASET_DIR / "results.csv"
    with src.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx_id = header.index("resultId")
        rows = [r for r in reader if KEY_MIN_LAST_RACE <= int(r[idx_id]) <= KEY_MAX_2026]
    if not rows:
        raise RuntimeError("Khong doc duoc cac dong 27552..27573 tu dataset/results.csv")
    return header, rows


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def cmd_generate_data(_args: argparse.Namespace) -> int:
    """Generate isolated invalid CSV test datasets in demo_week12/test_data/."""
    header, base_rows = _read_sample_last_race_rows()
    idx = {col: i for i, col in enumerate(header)}

    # 1. bad_negative_points: 2 dong vi pham mien gia tri (points = -5, laps = -10)
    rows_neg = [list(r) for r in base_rows]
    rows_neg[0][idx["points"]] = "-5"
    rows_neg[1][idx["laps"]] = "-10"
    _write_csv(TEST_DATA_DIR / "bad_negative_points" / "results.csv", header, rows_neg)

    # 2. bad_duplicate_key: trung khoa tu nhien resultId = 27573
    rows_dup = [list(r) for r in base_rows]
    rows_dup.append(list(rows_dup[-1]))
    _write_csv(TEST_DATA_DIR / "bad_duplicate_key" / "results.csv", header, rows_dup)

    # 3. bad_schema_header: doi ten cot header (points -> score_pts)
    bad_header = ["score_pts" if c == "points" else c for c in header]
    _write_csv(TEST_DATA_DIR / "bad_schema_header" / "results.csv", bad_header, base_rows)

    # 4. bad_null_required: cot NOT NULL (positionOrder) bi gan \N
    rows_null = [list(r) for r in base_rows]
    rows_null[0][idx["positionOrder"]] = r"\N"
    _write_csv(TEST_DATA_DIR / "bad_null_required" / "results.csv", header, rows_null)

    # 5. bad_orphan_fk: 1 dong co driverId = 999999 (khong ton tai trong drivers)
    rows_orphan = [list(r) for r in base_rows]
    rows_orphan[-1][idx["driverId"]] = "999999"
    _write_csv(TEST_DATA_DIR / "bad_orphan_fk" / "results.csv", header, rows_orphan)

    print(f"[OK] Da tao 5 bo du lieu test case tai: {TEST_DATA_DIR}")
    for sub in ("bad_negative_points", "bad_duplicate_key", "bad_schema_header", "bad_null_required", "bad_orphan_fk"):
        print(f"  - {TEST_DATA_DIR / sub / 'results.csv'}")
    return 0


def _current_rule_state() -> str:
    if not DEMO_RULE_PATH.exists():
        return "KHONG CO (Rule mac dinh ban dau)"
    txt = DEMO_RULE_PATH.read_text(encoding="utf-8")
    if "points > 26" in txt:
        return "DA THEM RULE: points > 26 (se FAIL 3 dong Abu Dhabi 2014)"
    if "points > 50" in txt:
        return "DA CAP NHAT RULE: points > 50 (PASS 100%)"
    return "DA THEM RULE (tuy chinh)"


def _current_kpi_state() -> str:
    txt = FACT_MODEL_PATH.read_text(encoding="utf-8")
    if "[DEMO_KPI_TOP5]" in txt or "between 1 and 5" in txt:
        return "KPI MOI (Top 5 Finishes: finish_position between 1 and 5 -> ky vong 5.857 dong)"
    if "between 1 and 3" in txt:
        return "KPI GOC (Top 3 Podiums: finish_position between 1 and 3 -> ky vong 3.513 dong)"
    return "KHONG XAC DINH"


def cmd_status(args: argparse.Namespace) -> int:
    print("=== TRANG THAI CODE & TEST DATA ===")
    print(f"  Demo test data : {'SAN SANG' if (TEST_DATA_DIR / 'bad_negative_points' / 'results.csv').exists() else 'CHUA TAO (chay generate-data)'}")
    print(f"  Trang thai Rule: {_current_rule_state()}")
    print(f"  Trang thai KPI : {_current_kpi_state()}")

    if args.offline:
        return 0

    print("\n=== TRANG THAI SQL SERVER (F1_BI) ===")
    engine = _create_sqlserver_engine()
    try:
        with engine.connect() as conn:
            print("\n[1] So dong Staging (stg.*) & Data Warehouse (dw.*):")
            counts_sql = text("""
                SELECT 'stg.circuits' AS tbl, COUNT(*) AS cnt FROM stg.circuits
                UNION ALL SELECT 'stg.constructors', COUNT(*) FROM stg.constructors
                UNION ALL SELECT 'stg.drivers', COUNT(*) FROM stg.drivers
                UNION ALL SELECT 'stg.status', COUNT(*) FROM stg.status
                UNION ALL SELECT 'stg.seasons', COUNT(*) FROM stg.seasons
                UNION ALL SELECT 'stg.races', COUNT(*) FROM stg.races
                UNION ALL SELECT 'stg.results', COUNT(*) FROM stg.results
                UNION ALL SELECT 'dw.DimCircuit', COUNT(*) FROM dw.DimCircuit
                UNION ALL SELECT 'dw.DimConstructor', COUNT(*) FROM dw.DimConstructor
                UNION ALL SELECT 'dw.DimDriver', COUNT(*) FROM dw.DimDriver
                UNION ALL SELECT 'dw.DimStatus', COUNT(*) FROM dw.DimStatus
                UNION ALL SELECT 'dw.DimRace', COUNT(*) FROM dw.DimRace
                UNION ALL SELECT 'dw.DimDate', COUNT(*) FROM dw.DimDate
                UNION ALL SELECT 'dw.FactRaceResult', COUNT(*) FROM dw.FactRaceResult
            """)
            for row in conn.execute(counts_sql):
                print(f"  {row.tbl:<22}: {row.cnt:>8,}")

            kpi_row = conn.execute(text("""
                SELECT
                    COUNT(*) AS total_entries,
                    SUM(CASE WHEN is_podium = 1 THEN 1 ELSE 0 END) AS podiums_flag,
                    SUM(CASE WHEN driver_sk = -1 THEN 1 ELSE 0 END) AS unknown_driver_rows,
                    MIN(r.season_year) AS min_year,
                    MAX(r.season_year) AS max_year
                FROM dw.FactRaceResult f
                LEFT JOIN dw.DimRace r ON f.race_sk = r.race_sk
            """)).one()
            print("\n[2] Chi so nhanh tren dw.FactRaceResult:")
            print(f"  Total Entries       : {kpi_row.total_entries:,}")
            print(f"  is_podium = 1       : {kpi_row.podiums_flag or 0:,}")
            print(f"  Unknown Driver (-1) : {kpi_row.unknown_driver_rows or 0:,}")
            print(f"  Khoang nam hien co  : {kpi_row.min_year} .. {kpi_row.max_year}")

            print("\n[3] 6 ban ghi gan nhat trong ctl.etl_run_log:")
            logs = conn.execute(text("""
                SELECT TOP 6
                    CONVERT(varchar(19), started_at_utc, 120) AS started_utc,
                    target_table, load_mode, batch_key, run_status,
                    rows_read, rows_written, rows_rejected,
                    LEFT(COALESCE(error_message, ''), 90) AS err_preview
                FROM ctl.etl_run_log
                ORDER BY started_at_utc DESC
            """)).all()
            for lg in logs:
                print(
                    f"  {lg.started_utc} | {str(lg.target_table):<10} | {str(lg.load_mode):<11} | "
                    f"{str(lg.batch_key):<22} | {lg.run_status:<7} | "
                    f"w={lg.rows_written} rej={lg.rows_rejected} | {lg.err_preview}"
                )
    finally:
        engine.dispose()
    return 0


def cmd_prep_incremental(args: argparse.Namespace) -> int:
    """Prepare SQL Server state before live Mage UI incremental demo (keeps 6 Dim tables intact)."""
    engine = _create_sqlserver_engine()
    try:
        with engine.begin() as conn:
            if args.to_2025:
                conn.execute(text("DELETE FROM stg.results WHERE resultId >= :k"), {"k": KEY_MIN_2026})
                conn.execute(text("DELETE FROM dw.FactRaceResult WHERE source_result_id >= :k"), {"k": KEY_MIN_2026})
                print(
                    "[OK] Da xoa 330 dong mua 2026 (resultId >= 27244) khoi stg.results & dw.FactRaceResult.\n"
                    "     -> Hien tai Fact dang dung o het mua 2025 (27.238 dong), 6 bang Dim giu nguyen.\n"
                    "     -> Tren Mage UI, hay bam Run@once Trigger Batch 2026 (key_min=27244, key_max=27573)!"
                )
            else:
                conn.execute(text("TRUNCATE TABLE stg.results"))
                conn.execute(text("TRUNCATE TABLE dw.FactRaceResult"))
                print(
                    "[OK] Da lam trong stg.results & dw.FactRaceResult ve 0 dong (6 bang Dim giu nguyen).\n"
                    "     -> Tren Mage UI:\n"
                    "        1) Bam Run@once Trigger Batch 1 (1950-2025: key_max=27243) -> 27.238 dong.\n"
                    "        2) Bam Run@once Trigger Batch 2 (2026: key_min=27244, key_max=27573) -> 27.568 dong."
                )
    finally:
        engine.dispose()
    return 0


def cmd_run_valid(args: argparse.Namespace) -> int:
    """Run valid load via mage/run_etl.py (same core code as Mage UI)."""
    env = _load_host_env()
    cmd = [sys.executable, str(ROOT / "mage" / "run_etl.py")]
    if args.batch == "batch1_to_2025":
        cmd += [
            "--table", "results", "--mode", "incremental",
            "--key-max", str(KEY_MAX_2025), "--batch-key", "demo_batch1_1950_2025",
        ]
    elif args.batch == "batch2_2026":
        cmd += [
            "--table", "results", "--mode", "incremental",
            "--key-min", str(KEY_MIN_2026), "--key-max", str(KEY_MAX_2026),
            "--batch-key", "demo_batch2_2026",
        ]
    elif args.batch == "full":
        cmd += ["--table", "results", "--mode", "full", "--batch-key", "demo_full_results"]
    elif args.batch == "all":
        cmd += ["--all"]

    if args.dry_run:
        cmd.append("--dry-run")

    print(f"[RUN] {' '.join(cmd)}")
    rc = subprocess.run(cmd, env=env).returncode
    if rc == 0 and not args.dry_run and not args.skip_dbt:
        rc = _run_dbt(["build", "--select", "+fact_race_result"])
    return rc


def cmd_run_invalid(args: argparse.Namespace) -> int:
    """Run an invalid-data test case using isolated demo_week12/test_data/ (never touches dataset/)."""
    folder_map = {
        "negative_points": "bad_negative_points",
        "duplicate_key": "bad_duplicate_key",
        "bad_header": "bad_schema_header",
        "null_required": "bad_null_required",
        "orphan_fk": "bad_orphan_fk",
    }
    data_dir = TEST_DATA_DIR / folder_map[args.case]
    if not (data_dir / "results.csv").exists():
        cmd_generate_data(args)

    env = _load_host_env()
    cmd = [
        sys.executable,
        str(ROOT / "mage" / "run_etl.py"),
        "--table", "results",
        "--mode", "incremental",
        "--key-min", str(KEY_MIN_LAST_RACE),
        "--key-max", str(KEY_MAX_2026),
        "--batch-key", f"demo_invalid_{args.case}",
        "--data-dir", str(data_dir),
    ]
    if args.dry_run:
        cmd.append("--dry-run")

    print(f"\n[DEMO DU LIEU SAI: {args.case}]")
    print(f"  File test: {data_dir / 'results.csv'}")
    print(f"  Lenh     : {' '.join(cmd)}\n", flush=True)
    rc = subprocess.run(cmd, env=env).returncode

    if args.case == "orphan_fk":
        print("\n[LUU Y ORPHAN FK]")
        print("  1) Du lieu qua duoc buoc format Staging nhung `check-stage` se phat hien driverId=999999 mo coi:")
        if not args.dry_run:
            subprocess.run([sys.executable, str(ROOT / "mage" / "run_etl.py"), "--check-stage"], env=env)
            print("\n  2) Khi chay `dbt build`, dw.FactRaceResult map dong nay ve Unknown Member (driver_sk = -1):")
            _run_dbt(["build", "--select", "fact_race_result"])
            print("  -> Sau khi demo xong orphan_fk, nho chay `python demo_week12/demo_helper.py run-valid batch2_2026` de tra lai driverId that!")
        return 0

    if rc != 0:
        print(
            "\n[KET QUA DUNG KY VONG] Pipeline da CHAN thanh cong batch loi (Atomic Rollback)!\n"
            "  - ctl.etl_run_log da ghi run_status='failed', rows_written=0, rows_rejected > 0 va error_message.\n"
            "  - stg.results va dw.FactRaceResult hoan toan KHONG BI BAN (giu nguyen so dong sach)."
        )
        return 0
    print("[CANH BAO] Test case loi nhung pipeline khong bao fail — hay kiem tra lai!")
    return 1


def cmd_rule_add(args: argparse.Namespace) -> int:
    DEMO_RULE_PATH.write_text(RULE_MAX_26_SQL, encoding="utf-8")
    print(f"[OK] Da THEM rule moi tai: {DEMO_RULE_PATH}")
    print("     Noi dung rule: Phat hien moi dong co `points > 26` trong dw.FactRaceResult.")
    if args.run_test:
        rc = _run_dbt(["test", "--select", "assert_demo_points_max_26"])
        if rc != 0:
            print(
                "\n[KET QUA DUNG KY VONG] dbt test FAIL dung 3 ban ghi!\n"
                "  -> Day la 3 dong Abu Dhabi GP 2014 (Double Points: 50, 36, 30 diem).\n"
                "  -> Buoc tiep theo: chay `rule-update-50 --run-test` (sua nguong <= 50) hoac `rule-remove` (go rule)."
            )
            return 0
    return 0


def cmd_rule_update_50(args: argparse.Namespace) -> int:
    DEMO_RULE_PATH.write_text(RULE_MAX_50_SQL, encoding="utf-8")
    print(f"[OK] Da CAP NHAT nguong rule tai: {DEMO_RULE_PATH} (points > 50).")
    if args.run_test:
        return _run_dbt(["test", "--select", "assert_demo_points_max_26"])
    return 0


def cmd_rule_remove(args: argparse.Namespace) -> int:
    if DEMO_RULE_PATH.exists():
        DEMO_RULE_PATH.unlink()
        print(f"[OK] Da GO rule: {DEMO_RULE_PATH}")
    else:
        print("[INFO] Rule demo hien khong ton tai (da duoc go tu truoc).")
    if args.run_test:
        return _run_dbt(["test", "--select", "+fact_race_result"])
    return 0


def cmd_kpi_change(args: argparse.Namespace) -> int:
    text_src = FACT_MODEL_PATH.read_text(encoding="utf-8")
    if CHANGED_PODIUM_LINE in text_src:
        print("[INFO] fact_race_result.sql da o che do KPI MOI (Top 5 Finishes).")
    elif ORIGINAL_PODIUM_LINE in text_src:
        updated = text_src.replace(ORIGINAL_PODIUM_LINE, CHANGED_PODIUM_LINE, 1)
        FACT_MODEL_PATH.write_text(updated, encoding="utf-8")
        print(
            "[OK] Da sua dinh nghia KPI `is_podium` trong dbt/models/marts/fact_race_result.sql:\n"
            "     CU : finish_position between 1 and 3 (3.513 dong)\n"
            "     MOI: finish_position between 1 and 5 (5.857 dong)"
        )
    else:
        print("[ERROR] Khong tim thay dong `is_podium` goc trong fact_race_result.sql!")
        return 1

    if args.incremental:
        print("\n[BUOC 1 - MINH HOA BAY INCREMENTAL] Chay `dbt build --select fact_race_result` (KHONG co --full-refresh)...")
        rc = _run_dbt(["build", "--select", "fact_race_result"])
        print(
            "\n[NHAN XET] Do model dang materialized='incremental', 27.568 dong lich su cu KHONG duoc tinh lai!\n"
            "           Query SQL `SUM(CAST(is_podium AS INT))` van la 3.513 (chua len 5.857).\n"
            "           -> Hay chay tiep: `python demo_week12/demo_helper.py kpi-change --full-refresh`"
        )
        return rc

    if args.full_refresh:
        print("\n[BUOC 2 - XU LY CHUAN] Chay `dbt build --full-refresh --select fact_race_result` de tinh lai toan bo lich su...")
        rc = _run_dbt(["build", "--full-refresh", "--select", "fact_race_result"])
        if rc == 0:
            print(
                "\n[THANH CONG] Da backfill 27.568 dong lich su!\n"
                "             Query SQL `SUM(CAST(is_podium AS INT))` bay gio se nhay tu 3.513 -> 5.857."
            )
        return rc
    return 0


def cmd_kpi_revert(args: argparse.Namespace) -> int:
    text_src = FACT_MODEL_PATH.read_text(encoding="utf-8")
    if CHANGED_PODIUM_LINE in text_src:
        reverted = text_src.replace(CHANGED_PODIUM_LINE, ORIGINAL_PODIUM_LINE, 1)
        FACT_MODEL_PATH.write_text(reverted, encoding="utf-8")
        print("[OK] Da khoi phuc dinh nghia KPI `is_podium` goc (Top 3: between 1 and 3).")
    elif ORIGINAL_PODIUM_LINE in text_src:
        print("[INFO] fact_race_result.sql da o dinh nghia goc (Top 3).")
    else:
        print("[ERROR] Khong tim thay dong `is_podium` trong fact_race_result.sql!")
        return 1

    if args.run:
        return _run_dbt(["build", "--full-refresh", "--select", "fact_race_result"])
    return 0


def cmd_reset_all(_args: argparse.Namespace) -> int:
    """Emergency reset: remove demo rule, revert KPI, reload full clean results, dbt --full-refresh."""
    print("=== BAT DAU KHOI PHUC TOAN BO HE THONG VE BASELINE SACH ===")
    if DEMO_RULE_PATH.exists():
        DEMO_RULE_PATH.unlink()
        print("  [1/4] Da xoa rule demo dbt.")
    else:
        print("  [1/4] Khong co rule demo can xoa.")

    text_src = FACT_MODEL_PATH.read_text(encoding="utf-8")
    if CHANGED_PODIUM_LINE in text_src:
        FACT_MODEL_PATH.write_text(text_src.replace(CHANGED_PODIUM_LINE, ORIGINAL_PODIUM_LINE, 1), encoding="utf-8")
        print("  [2/4] Da khoi phuc KPI is_podium goc (Top 3).")
    else:
        print("  [2/4] KPI is_podium da o trang thai goc.")

    print("  [3/4] Nap lai full sach stg.results tu dataset/results.csv...")
    env = _load_host_env()
    rc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "mage" / "run_etl.py"),
            "--table", "results",
            "--mode", "full",
            "--batch-key", "demo_reset_clean_full",
        ],
        env=env,
    ).returncode
    if rc != 0:
        print("[ERROR] Nap lai stg.results that bai!")
        return rc

    print("  [4/4] Chay dbt build --full-refresh --select +fact_race_result...")
    rc = _run_dbt(["build", "--full-refresh", "--select", "+fact_race_result"])
    if rc == 0:
        print("\n[HOAN TAT] He thong da tro ve 100% baseline sach (27.568 dong, 3.513 podiums, 0 orphan)!")
    return rc


MAGE_PIPELINE = "f1_source_to_stage"
AUTO_SCHEDULE_TRIGGERS = (
    "f1_full_reload_every_30min",
    "f1_incremental_every_30min",
    "f1_daily_production",
)
DEMO_MAGE_TRIGGERS = (
    {
        "name": "demo_01_valid_batch1_to_2025",
        "description": "Week 12 Demo TC-ETL-01: Incremental Batch 1 (1950-2025, 27.238 rows)",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_max": KEY_MAX_2025,
            "batch_key": "demo_batch1_1950_2025",
        },
    },
    {
        "name": "demo_02_valid_batch2_2026",
        "description": "Week 12 Demo TC-ETL-02/06/07: Incremental Batch 2 (Season 2026, +330 rows)",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_2026,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_batch2_2026",
        },
    },
    {
        "name": "demo_03_invalid_negative_points",
        "description": "Week 12 Demo TC-ETL-03: Invalid domain (points=-5, laps=-10 -> Atomic Rollback)",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_LAST_RACE,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_invalid_negative_points",
            "demo_case": "bad_negative_points",
        },
    },
    {
        "name": "demo_04_invalid_duplicate_key",
        "description": "Week 12 Demo TC-ETL-04a: Duplicate natural key resultId=27573 -> Atomic Rollback",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_LAST_RACE,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_invalid_duplicate_key",
            "demo_case": "bad_duplicate_key",
        },
    },
    {
        "name": "demo_05_invalid_bad_header",
        "description": "Week 12 Demo TC-ETL-04b: Schema header drift (points->score_pts) -> Atomic Rollback",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_LAST_RACE,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_invalid_bad_header",
            "demo_case": "bad_schema_header",
        },
    },
    {
        "name": "demo_06_invalid_orphan_fk",
        "description": "Week 12 Demo TC-ETL-05: Orphan FK driverId=999999 -> Unknown Member (driver_sk=-1)",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_LAST_RACE,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_invalid_orphan_fk",
            "demo_case": "bad_orphan_fk",
        },
    },
    {
        "name": "demo_07_kpi_dbt_full_refresh",
        "description": "Week 12 Demo TC-ETL-07: KPI definition change backfill (dbt build --full-refresh)",
        "variables": {
            "table_name": "results",
            "load_mode": "incremental",
            "key_min": KEY_MIN_LAST_RACE,
            "key_max": KEY_MAX_2026,
            "batch_key": "demo_kpi_full_refresh",
            "dbt_full_refresh": True,
        },
    },
)


def _mage_api(base_url: str, method: str, path: str, body: dict | None = None) -> dict:
    url = f"{base_url.rstrip('/')}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = Request(url, data=data, headers=headers, method=method)
    with urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def cmd_setup_mage_triggers(args: argparse.Namespace) -> int:
    """Create/update all 7 Week 12 demo Triggers in Mage AI UI via REST API."""
    base = args.mage_url
    try:
        existing_list = _mage_api(
            base, "GET", f"/api/pipelines/{MAGE_PIPELINE}/pipeline_schedules"
        ).get("pipeline_schedules", [])
    except (URLError, HTTPError) as exc:
        print(f"[ERROR] Khong ket noi duoc Mage AI API tai {base}: {exc}")
        print("        Hay chay `docker compose up -d` va doi Mage len tai http://localhost:6789 roi thu lai.")
        return 1

    by_name = {item["name"]: item for item in existing_list}

    if args.cleanup:
        removed = 0
        for spec in DEMO_MAGE_TRIGGERS:
            found = by_name.get(spec["name"])
            if found:
                _mage_api(base, "DELETE", f"/api/pipeline_schedules/{found['id']}")
                print(f"  [DEL] Da xoa trigger demo: {spec['name']} (id={found['id']})")
                removed += 1
        for auto_name in AUTO_SCHEDULE_TRIGGERS:
            found = by_name.get(auto_name)
            if found and found.get("status") != "active":
                _mage_api(base, "PUT", f"/api/pipeline_schedules/{found['id']}", {"pipeline_schedule": {"status": "active"}})
                print(f"  [ACTIVE] Da bat lai trigger dinh ky: {auto_name}")
        print(f"[OK] Hoan tat don dep ({removed} trigger demo da xoa).")
        return 0

    for spec in DEMO_MAGE_TRIGGERS:
        payload = {
            "pipeline_schedule": {
                "name": spec["name"],
                "description": spec["description"],
                "schedule_type": "time",
                "schedule_interval": "@once",
                "status": "inactive",
                "variables": spec["variables"],
                "settings": {"skip_if_previous_running": True},
            }
        }
        found = by_name.get(spec["name"])
        if found:
            _mage_api(base, "PUT", f"/api/pipeline_schedules/{found['id']}", payload)
            print(f"  [UPDATE] {spec['name']} (id={found['id']})")
        else:
            created = _mage_api(base, "POST", f"/api/pipelines/{MAGE_PIPELINE}/pipeline_schedules", payload)
            new_id = created.get("pipeline_schedule", {}).get("id")
            print(f"  [CREATE] {spec['name']} (id={new_id})")

    if args.pause_auto:
        for auto_name in AUTO_SCHEDULE_TRIGGERS:
            found = by_name.get(auto_name)
            if found:
                _mage_api(base, "PUT", f"/api/pipeline_schedules/{found['id']}", {"pipeline_schedule": {"status": "inactive"}})
                print(f"  [PAUSED] Da tam dung trigger dinh ky: {auto_name} (tranh chay ngam de du lieu khi demo)")

    print(
        f"\n[OK] Da san sang 7 Demo Trigger tren Mage UI: {base}/pipelines/{MAGE_PIPELINE}/triggers\n"
        "     Moi trigger deu de `inactive` — khi demo chi can bam nut `Run@once`!"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Formula 1 BI - Week 12 Demo Helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Xem trang thai DB, rule, KPI va 6 dong log ETL gan nhat")
    p_status.add_argument("--offline", action="store_true", help="Chi kiem tra file local, khong ket noi SQL Server")
    p_status.set_defaults(func=cmd_status)

    p_gen = sub.add_parser("generate-data", help="Tao 5 bo file CSV loi trong demo_week12/test_data/")
    p_gen.set_defaults(func=cmd_generate_data)

    p_mage = sub.add_parser("setup-mage-triggers", help="Tu dong tao 7 Demo Triggers tren Mage AI UI qua REST API")
    p_mage.add_argument("--mage-url", default="http://localhost:6789", help="Dia chi Mage AI (mac dinh http://localhost:6789)")
    p_mage.add_argument("--pause-auto", action="store_true", help="Tam pause trigger dinh ky :00/:30 tranh chay ngam luc demo")
    p_mage.add_argument("--cleanup", action="store_true", help="Xoa 7 trigger demo & bat lai trigger dinh ky sau buoi bao ve")
    p_mage.set_defaults(func=cmd_setup_mage_triggers)

    p_prep = sub.add_parser("prep-incremental", help="Chuan bi trang thai truoc khi demo Incremental tren Mage UI")
    g_prep = p_prep.add_mutually_exclusive_group()
    g_prep.add_argument("--empty-fact", action="store_true", help="Truncate stg.results & dw.FactRaceResult ve 0 dong (mac dinh)")
    g_prep.add_argument("--to-2025", action="store_true", help="Chi xoa 330 dong mua 2026, giu 27.238 dong den het 2025")
    p_prep.set_defaults(func=cmd_prep_incremental)

    p_valid = sub.add_parser("run-valid", help="Chay nap du lieu dung qua CLI (dung chung loi code voi Mage)")
    p_valid.add_argument("batch", choices=("batch1_to_2025", "batch2_2026", "full", "all"))
    p_valid.add_argument("--dry-run", action="store_true")
    p_valid.add_argument("--skip-dbt", action="store_true")
    p_valid.set_defaults(func=cmd_run_valid)

    p_inv = sub.add_parser("run-invalid", help="Chay test case du lieu sai (ghi failed vao ctl.etl_run_log)")
    p_inv.add_argument("case", choices=("negative_points", "duplicate_key", "bad_header", "null_required", "orphan_fk"))
    p_inv.add_argument("--dry-run", action="store_true")
    p_inv.set_defaults(func=cmd_run_invalid)

    p_radd = sub.add_parser("rule-add", help="Them rule moi dbt: points > 26 (bat 3 dong Abu Dhabi 2014)")
    p_radd.add_argument("--run-test", action="store_true", help="Chay luon dbt test sau khi them rule")
    p_radd.set_defaults(func=cmd_rule_add)

    p_rupd = sub.add_parser("rule-update-50", help="Dieu chinh nguong rule thanh points > 50 (PASS 100%)")
    p_rupd.add_argument("--run-test", action="store_true")
    p_rupd.set_defaults(func=cmd_rule_update_50)

    p_rrem = sub.add_parser("rule-remove", help="Go bo rule demo khoi dbt/tests/")
    p_rrem.add_argument("--run-test", action="store_true")
    p_rrem.set_defaults(func=cmd_rule_remove)

    p_kpi = sub.add_parser("kpi-change", help="Doi dinh nghia is_podium (Top 3 -> Top 5) trong fact_race_result.sql")
    g_kpi = p_kpi.add_mutually_exclusive_group()
    g_kpi.add_argument("--incremental", action="store_true", help="Chay dbt build thuong de minh hoa bay khong tinh lai lich su")
    g_kpi.add_argument("--full-refresh", action="store_true", help="Chay dbt build --full-refresh de backfill 27.568 dong")
    p_kpi.set_defaults(func=cmd_kpi_change)

    p_krev = sub.add_parser("kpi-revert", help="Khoi phuc dinh nghia is_podium goc (Top 3)")
    p_krev.add_argument("--run", action="store_true", help="Chay dbt build --full-refresh sau khi khoi phuc")
    p_krev.set_defaults(func=cmd_kpi_revert)

    p_rst = sub.add_parser("reset-all", help="Nut cuu ho: khoi phuc toan bo DB + dbt ve baseline sach")
    p_rst.set_defaults(func=cmd_reset_all)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())

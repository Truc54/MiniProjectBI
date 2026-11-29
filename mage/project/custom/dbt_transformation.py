"""Run dbt build inside the Mage container (replaces buggy YAML dbt block)."""
import shutil
import subprocess
from pathlib import Path

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


def _is_truthy(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or '').strip().lower() in ('1', 'true', 'yes', 'y')


@custom
def transform_custom(data, *args, **kwargs):
    """Run dbt build --select +fact_race_result (with optional --full-refresh via trigger variable)."""
    # Locate dbt project directory
    candidate_dirs = [
        Path('/home/src/project/dbt'),
        Path('/home/src/dbt'),
    ]
    dbt_dir = None
    for d in candidate_dirs:
        if d.exists() and (d / 'dbt_project.yml').exists():
            dbt_dir = d
            break
    if dbt_dir is None:
        raise RuntimeError('dbt project directory not found')

    dbt_bin = shutil.which('dbt') or 'dbt'

    # 1. dbt deps (install packages if any)
    deps = subprocess.run(
        [dbt_bin, 'deps', '--project-dir', str(dbt_dir), '--profiles-dir', str(dbt_dir)],
        capture_output=True, text=True,
    )
    print(deps.stdout)
    if deps.returncode != 0:
        print(deps.stderr)
        raise RuntimeError(f'dbt deps failed (exit {deps.returncode})')

    # 2. dbt build --select +fact_race_result (vừa nạp bảng vừa chạy kiểm thử tự động)
    full_refresh = _is_truthy(kwargs.get('dbt_full_refresh'))
    cmd = [dbt_bin, 'build', '--select', '+fact_race_result']
    if full_refresh:
        cmd.append('--full-refresh')
    cmd.extend(['--project-dir', str(dbt_dir), '--profiles-dir', str(dbt_dir)])

    print(f"[dbt_transformation] Mode: {'FULL-REFRESH' if full_refresh else 'INCREMENTAL'}")
    print(f"[dbt_transformation] Command: {' '.join(cmd)}")

    run = subprocess.run(cmd, capture_output=True, text=True)
    print(run.stdout)
    if run.returncode != 0:
        print(run.stderr)
        raise RuntimeError(f'dbt run failed (exit {run.returncode})')

    return {
        'dbt_status': 'success',
        'full_refresh': full_refresh,
        'stdout': run.stdout,
    }


@test
def test_output(output, *args) -> None:
    assert output is not None, 'dbt returned no output'
    assert output.get('dbt_status') == 'success', 'dbt did not succeed'

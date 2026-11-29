import os
from pathlib import Path

import f1_etl
from f1_etl.source import load_payload

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader

# Strict whitelist of isolated demo fault-injection folders (never accepts arbitrary paths).
ALLOWED_DEMO_CASES = frozenset({
    'bad_negative_points',
    'bad_duplicate_key',
    'bad_schema_header',
    'bad_null_required',
    'bad_orphan_fk',
})


def _resolve_demo_data_dir(demo_case):
    if not demo_case:
        return None
    case = str(demo_case).strip()
    if case not in ALLOWED_DEMO_CASES:
        raise ValueError(f'demo_case must be one of {sorted(ALLOWED_DEMO_CASES)}')
    env_demo = os.environ.get('F1_DEMO_DATA_DIR')
    if env_demo and Path(env_demo).exists():
        base = Path(env_demo).resolve()
    elif Path('/home/src/demo_test_data').exists():
        base = Path('/home/src/demo_test_data').resolve()
    else:
        base = (Path(f1_etl.__file__).resolve().parents[3] / 'demo_week12' / 'test_data').resolve()
    return base / case


@data_loader
def load_f1_csv(*args, **kwargs):
    """Carry source errors to exporter so ctl can audit failed ingestion."""
    demo_case = kwargs.get('demo_case')
    try:
        data_dir = _resolve_demo_data_dir(demo_case)
    except ValueError as exc:
        context = {
            k: str(kwargs[k])[:100]
            for k in ('file_name', 'table_name', 'target_table', 'load_mode', 'batch_key', 'schema_name')
            if kwargs.get(k) is not None
        }
        return dict(
            context=context, rows=[], source_rows=0, rows_read=0,
            rows_rejected=0, error=str(exc), validated=False,
        )
    return load_payload(kwargs, data_dir=data_dir)

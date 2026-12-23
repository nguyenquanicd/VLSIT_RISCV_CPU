"""Resolve license-preserving lint fixes into the generated production filelists."""
from pathlib import Path
import json
from project_layout import loads_legacy

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'lint/config/lint_source_overrides.json'

def rewrite_source_paths(text):
    if not REGISTRY.exists():
        return text
    overrides = loads_legacy(REGISTRY.read_text(encoding='utf-8'))
    for source, target in overrides.items():
        source_path=Path(source)
        target_path=Path(target)
        if not source_path.is_absolute():
            source_path=ROOT/source_path
        if not target_path.is_absolute():
            target_path=ROOT/target_path
        text = text.replace(source_path.as_posix(), target_path.as_posix())
        # Filelists name repository paths as ${VLSIT_RISCV_ROOT}/...; rewrite that form too.
        if source_path.is_relative_to(ROOT) and target_path.is_relative_to(ROOT):
            text = text.replace('${VLSIT_RISCV_ROOT}/' + source_path.relative_to(ROOT).as_posix(),
                                '${VLSIT_RISCV_ROOT}/' + target_path.relative_to(ROOT).as_posix())
    return text

def apply_overrides():
    for name in ('rtl/common/filelists/cva6_flush_path/cva6_modified_cache.Flist',
                 'rtl/common/filelists/cva6_flush_path/hpdcache_modified.Flist',
                 'rtl/non_coherence_cluster/filelists/full_integration/filelist_llc_unique.f'):
        path = ROOT / name
        if not path.exists():
            continue
        original = path.read_text(encoding='utf-8')
        text = rewrite_source_paths(original)
        if text != original:
            path.write_text(text, encoding='utf-8')

if __name__ == '__main__':
    apply_overrides()

from pathlib import Path
def safe_read(base_dir: Path, rel: str) -> str:
    target = (base_dir / rel).resolve()
    if not target.is_relative_to(base_dir.resolve()):
        raise ValueError('Invalid path')
    return target.read_text(encoding='utf-8')

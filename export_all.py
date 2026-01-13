# scripts/export_all.py
import os, shutil
from pathlib import Path

# On importe tes fonctions depuis altlink.py (qui est à la racine du repo)
from altlink import read_utf8_strict, convert_links, find_repo_root

def export_repo(repo_root, out_root):
    repo_root = Path(repo_root).resolve()
    out_root = Path(out_root).resolve()

    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    all_paths = [p for p in repo_root.rglob("*") if ".git" not in p.parts]

    for src in all_paths:
        rel = src.relative_to(repo_root)
        dst = out_root / rel

        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            continue

        if src.suffix.lower() == ".md":
            text = read_utf8_strict(src)                 # UTF-8 strict
            converted = convert_links(text, src, repo_root)  # [[..]] -> markdown
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(converted, encoding="utf-8")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

if __name__ == "__main__":
    repo_root = Path(".").resolve()
    out_root = Path("out")
    export_repo(repo_root, out_root)
    print(f"[ok] export terminé -> {out_root}")

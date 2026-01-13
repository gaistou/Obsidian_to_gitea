import os
from pathlib import Path
import sys

# ---- UTF-8 strict -------------------------------------------------

def read_utf8_strict(path):
    data = Path(path).read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        pos = e.start
        around = data[max(0, pos-12):pos+12]
        hex_bytes = " ".join(f"{b:02X}" for b in around)
        bad = data[pos]
        try:
            cp1252 = bytes([bad]).decode("cp1252")
        except Exception:
            cp1252 = "?"
        sys.stderr.write(
            "ERREUR: fichier non UTF-8 strict.\n"
            f"- Fichier: {path}\n"
            f"- Octet invalide à: {pos} (0x{bad:02X})\n"
            f"- Octets autour: {hex_bytes}\n"
            f"- Indice CP1252: '{cp1252}'\n"
        )
        sys.exit(2)

# ---- Repo / notes -------------------------------------------------

def find_repo_root(start_folder):
    folder = Path(start_folder).resolve()
    for parent in [folder] + list(folder.parents):
        if (parent / ".git").exists():
            return parent
    return folder

def list_notes(repo_root):
    return [p for p in Path(repo_root).rglob("*.md") if ".git" not in p.parts]

def choose_best_match(note_name, all_notes, current_folder):
    if note_name.lower().endswith(".md"):
        note_name = note_name[:-3]
    candidates = [p for p in all_notes if p.stem.lower() == note_name.lower()]
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    def score(path):
        rel = os.path.relpath(path.parent, current_folder)
        depth = 0 if rel == "." else len(rel.split(os.sep))
        return (depth, len(str(path)))
    return sorted(candidates, key=score)[0]

# ---- Parsing / conversion -----------------------------------------

def find_next_link(text, start_index):
    open_pos = text.find("[[", start_index)
    if open_pos == -1:
        return -1, -1
    close_pos = text.find("]]", open_pos + 2)
    if close_pos == -1:
        raise ValueError("Lien [[ non fermé dans le texte")
    return open_pos, close_pos

def parse_link_inside(inside):
    if "|" in inside:
        target, alias = inside.split("|", 1)
        return target.strip(), alias.strip()
    return inside.strip(), None

def resolve_target_to_rel_path(target, all_notes, current_folder):
    match = choose_best_match(target, all_notes, current_folder)
    if match is None:
        return None
    rel_path = Path(os.path.relpath(match, current_folder)).as_posix()
    if not rel_path.lower().endswith(".md"):
        rel_path += ".md"
    return rel_path

def convert_one_link(text, open_pos, close_pos, all_notes, current_folder):
    inside = text[open_pos + 2 : close_pos]
    target, alias = parse_link_inside(inside)
    rel_path = resolve_target_to_rel_path(target, all_notes, current_folder)
    if rel_path is None:
        return text[open_pos:close_pos+2], close_pos + 2
    visible = alias if alias else target
    # ---- ici on produit du Markdown standard ----
    return f"[{visible}]({rel_path.replace(' ', '%20')})", close_pos + 2

def convert_links(text, note_path, repo_root):
    all_notes = list_notes(repo_root)
    current_folder = Path(note_path).parent
    result = []
    i = 0
    while i < len(text):
        open_pos, close_pos = find_next_link(text, i)
        if open_pos == -1:
            result.append(text[i:])
            break
        result.append(text[i:open_pos])
        replacement, next_i = convert_one_link(text, open_pos, close_pos, all_notes, current_folder)
        result.append(replacement)
        i = next_i
    return "".join(result)

# ---- Main ---------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python altlink.py chemin/vers/Note.md")
        sys.exit(1)

    note_file = Path(sys.argv[1]).resolve()
    repo_root = find_repo_root(note_file.parent)

    text = read_utf8_strict(note_file)
    converted = convert_links(text, note_file, repo_root)

    out_file = note_file.with_suffix(".converted.md")
    out_file.write_text(converted, encoding="utf-8")
    print(f"Conversion terminée -> {out_file}")

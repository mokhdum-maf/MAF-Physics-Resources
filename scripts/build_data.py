import os, json, re

IGNORE = {'.git', '.github', 'scripts', 'assets', 'css', 'js'}
BASE_URL = "https://mokhdum-maf.github.io/MAF-Physics-Resources"

def parse_tables(md_text):
    meta_rows = {}
    book_rows = []
    for line in md_text.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('| ---'):
            continue
        cols = [c.strip() for c in line.strip('|').split('|')]
        clean = [re.sub(r'\*\*', '', c) for c in cols]
        if len(clean) >= 4 and clean[0].isdigit():
            m = re.search(r'\[([^\]]+)\]\(([^)]+)\)', cols[3])
            url = m.group(2) if m else ""
            book_rows.append({
                "no": clean[0],
                "title": clean[1],
                "authors": clean[2],
                "pdfUrl": url if (".pdf" in url.lower() or "archive.org" in url.lower()) else "",
                "linkUrl": url
            })
        elif len(clean) == 3 and clean[0].isdigit():
            key = clean[1].replace('&', 'and').lower()
            meta_rows[key] = {"no": clean[0], "name": clean[1], "focus": clean[2]}
    return meta_rows, book_rows

all_books = []

def scan_dir(path):
    combined_md, meta_map = "", {}
    md_files = sorted([f for f in os.listdir(path) if f.endswith('.md') and os.path.isfile(os.path.join(path, f))])
    if 'README.md' in md_files:
        md_files.remove('README.md')
        md_files.insert(0, 'README.md')

    for mf in md_files:
        with open(os.path.join(path, mf), 'r', encoding='utf-8') as f:
            txt = f.read()
        combined_md += f"\n\n{txt}" if combined_md else txt
        m_rows, b_rows = parse_tables(txt)
        meta_map.update(m_rows)
        for b in b_rows:
            b["no"] = f"{len(all_books)+1:02d}"
            b["category"] = path.replace('./', '').replace('\\', ' / ')
            all_books.append(b)

    children = []
    subdirs = [d for d in sorted(os.listdir(path)) if os.path.isdir(os.path.join(path, d)) and d not in IGNORE and not d.startswith('.')]
    for idx, folder in enumerate(subdirs, start=1):
        c_path = os.path.join(path, folder)
        c_data = scan_dir(c_path)
        meta = meta_map.get(folder.replace('&', 'and').lower(), {})
        rel_url = f"{BASE_URL}/{c_path.replace('./', '').replace(' ', '%20')}/"
        children.append({
            "no": meta.get("no", f"{idx:02d}"),
            "name": meta.get("name", folder),
            "focus": meta.get("focus", "Curated notes, books, and resources"),
            "url": rel_url,
            "populated": len(c_data["markdown"].strip()) > 60 or len(c_data["children"]) > 0,
            "markdown": c_data["markdown"],
            "children": c_data["children"]
        })
    return {"markdown": combined_md, "children": children}

root = scan_dir('.')
with open('data.json', 'w', encoding='utf-8') as f:
    json.dump({"categories": root["children"], "books": all_books}, f, indent=2, ensure_ascii=False)

import os, json, re

IGNORE = {'.git', '.github', 'scripts', 'assets', 'css', 'js'}

def parse_tables(md_text):
    subfields = {}
    items = []
    for line in md_text.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('| ---'):
            continue
        cols = [c.strip() for c in line.strip('|').split('|')]
        clean_cols = [re.sub(r'\*\*', '', c) for c in cols]
        
        if len(clean_cols) >= 4 and clean_cols[0].isdigit():
            link_match = re.search(r'\[([^\]]+)\]\(([^)]+)\)', cols[3])
            url = link_match.group(2) if link_match else clean_cols[3]
            label = link_match.group(1) if link_match else "Open"
            items.append({
                "title": clean_cols[1],
                "author": clean_cols[2],
                "label": label,
                "url": url,
                "is_pdf": ".pdf" in url.lower() or "pdf" in label.lower()
            })
        elif len(clean_cols) == 3 and clean_cols[0].isdigit():
            key = clean_cols[1].replace('&', 'and').lower()
            subfields[key] = {"no": clean_cols[0], "name": clean_cols[1], "focus": clean_cols[2]}
            
    return subfields, items

all_books = []
all_courses = []

def scan_folder(current_path):
    combined_md = ""
    table_meta = {}
    
    md_files = sorted([f for f in os.listdir(current_path) if f.endswith('.md') and os.path.isfile(os.path.join(current_path, f))])
    if 'README.md' in md_files:
        md_files.remove('README.md')
        md_files.insert(0, 'README.md')

    for md_file in md_files:
        file_path = os.path.join(current_path, md_file)
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        combined_md += f"\n\n{text}" if combined_md else text
        meta, found_items = parse_tables(text)
        table_meta.update(meta)
        
        cat_label = current_path.replace('./', '').replace('\\', ' / ')
        for item in found_items:
            item["category"] = cat_label
            if 'course' in md_file.lower():
                all_courses.append(item)
            else:
                all_books.append(item)

    children = []
    subdirs = [d for d in sorted(os.listdir(current_path)) 
               if os.path.isdir(os.path.join(current_path, d)) and d not in IGNORE and not d.startswith('.')]

    for idx, folder_name in enumerate(subdirs, start=1):
        child_path = os.path.join(current_path, folder_name)
        child_data = scan_folder(child_path)
        lookup_key = folder_name.replace('&', 'and').lower()
        meta = table_meta.get(lookup_key, {})
        
        lines = [l.strip() for l in child_data["markdown"].splitlines() 
                 if l.strip() and not l.startswith('#') and not l.startswith('|') and not l.startswith('←')]
        fallback_focus = lines[0][:100] if lines else "Curated notes and resources"

        children.append({
            "no": meta.get("no", f"{idx:02d}"),
            "name": meta.get("name", folder_name),
            "focus": meta.get("focus", fallback_focus),
            "path": child_path.replace('./', '').replace('\\', '/'),
            "status": "Active" if (len(child_data["markdown"].strip()) > 60 or len(child_data["children"]) > 0) else "Ready",
            "markdown": child_data["markdown"],
            "children": child_data["children"]
        })

    return {"markdown": combined_md, "children": children}

root_data = scan_folder('.')

output = {
    "stats": {
        "categories": len(root_data["children"]),
        "subfields": sum(len(c["children"]) for c in root_data["children"]),
        "books": len(all_books),
        "courses": len(all_courses),
        "pdfs": sum(1 for b in all_books if b["is_pdf"])
    },
    "categories": root_data["children"],
    "books": all_books,
    "courses": all_courses
}

with open('data.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

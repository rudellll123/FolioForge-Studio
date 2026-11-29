import csv
import hashlib
import re
from pathlib import Path

STOP = set("a an the what which who how how is are does do me tell of for can i about and to in my its it please show give us this that find need assistant answer questions on with has have by or at from as be would will".split())


def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP}


def digest(s):
    return hashlib.sha256(s).hexdigest()


def ingest(root):
    root = Path(root)
    facts, manifest = [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"linked source not supported: {p.name}")
        name = str(p.relative_to(root))
        ext = p.suffix.lower()
        raw = p.read_bytes()
        manifest.append({"path": name, "sha256": digest(raw)})

        def add(loc, subject, field, value, quote):
            if not all(s.strip() for s in (subject, field, value)):
                raise ValueError(f"{name}:{loc}: empty evidence field")
            fid = digest(f"{name}\0{loc}\0{quote}".encode())[:16]
            facts.append(dict(id=fid, source=name, locator=loc,
                              subject=subject.strip(),
                              field=field.strip(), value=value.strip(),
                              quote=quote.strip()))

        if ext == ".csv":
            with p.open(newline="", encoding="utf-8-sig") as stream:
                reader = csv.reader(stream)
                head = next(reader, [])
                if len(head) < 2 or len(head) != len(set(head)):
                    raise ValueError(f"{name}: need distinct CSV headers")
                for n, row in enumerate(reader, 2):
                    if len(row) != len(head):
                        raise ValueError(f"{name}: malformed record {n}")
                    for j, val in enumerate(row[1:], 1):
                        if val.strip():
                            add(f"record {n}, column {head[j]}", row[0],
                                head[j], val, f"{row[0]} | {head[j]}: {val}")
            continue
        if ext == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError as e:
                raise ValueError("PDF support: pip install -r requirements-pdf.txt") from e
            pages = [page.extract_text() or "" for page in PdfReader(p).pages]
            if any(not page.strip() for page in pages):
                raise ValueError(f"{name}: image/empty page; OCR before intake")
        elif ext in {".md", ".txt"}:
            pages = [raw.decode("utf-8-sig")]
        else:
            raise ValueError(f"unsupported input format: {name}")

        subject = p.stem
        table_head = None
        for page, content in enumerate(pages, 1):
            for line, text in enumerate(content.splitlines(), 1):
                text = text.strip()
                if not text:
                    table_head = None
                    continue
                if text.startswith("#"):
                    table_head = None
                    subject = text.strip("# ").strip()
                    continue
                if text.startswith("|") and text.endswith("|") and len(text) > 2:
                    cells = [c.strip() for c in text.strip("|").split("|")]
                    if all(c and set(c) <= set("-: ") for c in cells):
                        continue
                    if table_head is None:
                        table_head = cells
                        continue
                    if len(cells) != len(table_head):
                        raise ValueError(f"{name}: page {page}, line {line}: malformed table row")
                    for j, cell in enumerate(cells[1:], 1):
                        if cell:
                            add(f"page {page}, line {line}, column {table_head[j]}", cells[0],
                                table_head[j], cell, f"{cells[0]} | {table_head[j]}: {cell}")
                    continue
                table_head = None
                loc = f"page {page}, line {line}"
                field, sep, value = text.partition(":")
                if sep and len(field.split()) <= 8 and value.strip():
                    add(loc, subject, field, value, text)
                else:
                    for j, sentence in enumerate(re.split(r"(?<=[.!?])\s+", text), 1):
                        add(f"{loc}.{j}", subject, "statement", sentence, sentence)

    if not facts:
        raise ValueError("no readable evidence")
    return facts, manifest
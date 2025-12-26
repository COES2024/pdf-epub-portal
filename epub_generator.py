import os, zipfile, fitz
from PIL import Image
from datetime import datetime
from openpyxl import load_workbook
import subprocess

def write(path, txt):
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)

def find_epubcheck(folder):
    jar = os.path.join(folder, "epubcheck-5.3.0.jar")
    return jar if os.path.exists(jar) else None

def page_xhtml(title, num, w, h):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>{title}</title></head>
<body><div id="page{num:03d}"></div></body>
</html>'''

def generate_epub(pdf_path, meta, outdir, target_width=1200):
    isbn = str(meta.get("ISBN", "output")).strip()
    title = str(meta.get("Title", "")).strip()

    root = os.path.join(outdir, isbn)
    img_dir = os.path.join(root, "images")
    html_dir = os.path.join(root, "html")
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(html_dir, exist_ok=True)

    doc = fitz.open(pdf_path)
    scale = 300 / 72

    for i in range(doc.page_count):
        p = doc.load_page(i)
        pix = p.get_pixmap(matrix=fitz.Matrix(scale, scale))
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

        aspect = pix.height / pix.width
        h = int(target_width * aspect)
        im = im.resize((target_width, h), Image.LANCZOS)

        img_name = f"page{i+1}.jpg"
        im.save(os.path.join(img_dir, img_name))

        write(
            os.path.join(html_dir, f"page{i+1}.xhtml"),
            page_xhtml(title, i+1, target_width, h)
        )

    epub_path = os.path.join(outdir, f"{isbn}.epub")
    with zipfile.ZipFile(epub_path, "w") as z:
        for folder, _, files in os.walk(root):
            for f in files:
                full = os.path.join(folder, f)
                z.write(full, os.path.relpath(full, root))

def run_batch(excel_file, output_dir, width):
    wb = load_workbook(excel_file)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    headers = rows[0]

    for row in rows[1:]:
        meta = dict(zip(headers, row))
        pdf_path = meta.get("PDF")
        if pdf_path and os.path.exists(pdf_path):
            generate_epub(pdf_path, meta, output_dir, width)

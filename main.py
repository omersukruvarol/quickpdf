import io
import zipfile
from pathlib import Path
from typing import List

import fitz  # PyMuPDF
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from PyPDF2 import PdfMerger, PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = FastAPI(title="QuickPDF API")

STATIC_DIR = Path(__file__).parent / "static"


# ── helpers ─────────────────────────────────────────────────────────────────

def _pdf_response(buf: io.BytesIO, filename: str) -> Response:
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _zip_response(buf: io.BytesIO, filename: str) -> Response:
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── endpoints ────────────────────────────────────────────────────────────────

@app.post("/api/merge")
async def merge_pdfs(files: List[UploadFile] = File(...)):
    if len(files) < 2:
        raise HTTPException(400, "At least 2 PDF files required")

    merger = PdfMerger()
    for f in files:
        data = await f.read()
        merger.append(io.BytesIO(data))

    out = io.BytesIO()
    merger.write(out)
    merger.close()
    return _pdf_response(out, "merged.pdf")


@app.post("/api/split")
async def split_pdf(
    file: UploadFile = File(...),
    ranges: str = Form(...),  # e.g. "1-3,5,7-9"
):
    data = await file.read()
    reader = PdfReader(io.BytesIO(data))
    total = len(reader.pages)

    pages: list[int] = []
    for part in ranges.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a) - 1, min(int(b), total)))
        else:
            n = int(part) - 1
            if 0 <= n < total:
                pages.append(n)

    if not pages:
        raise HTTPException(400, "No valid pages specified")

    writer = PdfWriter()
    for p in pages:
        writer.add_page(reader.pages[p])

    out = io.BytesIO()
    writer.write(out)
    return _pdf_response(out, "split.pdf")


@app.post("/api/compress")
async def compress_pdf(file: UploadFile = File(...)):
    data = await file.read()
    doc = fitz.open(stream=data, filetype="pdf")

    out = io.BytesIO()
    doc.save(
        out,
        garbage=4,
        deflate=True,
        deflate_images=True,
        deflate_fonts=True,
        clean=True,
    )
    doc.close()
    return _pdf_response(out, "compressed.pdf")


@app.post("/api/pdf-to-images")
async def pdf_to_images(
    file: UploadFile = File(...),
    dpi: int = Form(150),
):
    data = await file.read()
    doc = fitz.open(stream=data, filetype="pdf")

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, page in enumerate(doc):
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img_bytes = pix.tobytes("png")
            zf.writestr(f"page_{i + 1:03d}.png", img_bytes)

    doc.close()
    return _zip_response(zip_buf, "pages.zip")


@app.post("/api/images-to-pdf")
async def images_to_pdf(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(400, "No images provided")

    pil_images: list[Image.Image] = []
    for f in files:
        data = await f.read()
        img = Image.open(io.BytesIO(data)).convert("RGB")
        pil_images.append(img)

    out = io.BytesIO()
    pil_images[0].save(
        out,
        format="PDF",
        save_all=True,
        append_images=pil_images[1:],
    )
    return _pdf_response(out, "images.pdf")


@app.post("/api/watermark")
async def add_watermark(
    file: UploadFile = File(...),
    text: str = Form("CONFIDENTIAL"),
    opacity: float = Form(0.3),
    font_size: int = Form(48),
):
    data = await file.read()
    reader = PdfReader(io.BytesIO(data))

    # Build watermark page
    wm_buf = io.BytesIO()
    first_page = reader.pages[0]
    w = float(first_page.mediabox.width)
    h = float(first_page.mediabox.height)

    c = canvas.Canvas(wm_buf, pagesize=(w, h))
    c.setFont("Helvetica-Bold", font_size)
    c.setFillColorRGB(0.5, 0.5, 0.5, alpha=opacity)
    c.saveState()
    c.translate(w / 2, h / 2)
    c.rotate(45)
    c.drawCentredString(0, 0, text)
    c.restoreState()
    c.save()

    wm_buf.seek(0)
    wm_reader = PdfReader(wm_buf)
    wm_page = wm_reader.pages[0]

    writer = PdfWriter()
    for page in reader.pages:
        page.merge_page(wm_page)
        writer.add_page(page)

    out = io.BytesIO()
    writer.write(out)
    return _pdf_response(out, "watermarked.pdf")


@app.post("/api/encrypt")
async def encrypt_pdf(
    file: UploadFile = File(...),
    password: str = Form(...),
):
    data = await file.read()
    reader = PdfReader(io.BytesIO(data))
    writer = PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    writer.encrypt(password)
    out = io.BytesIO()
    writer.write(out)
    return _pdf_response(out, "encrypted.pdf")


@app.post("/api/decrypt")
async def decrypt_pdf(
    file: UploadFile = File(...),
    password: str = Form(...),
):
    data = await file.read()
    reader = PdfReader(io.BytesIO(data))

    if reader.is_encrypted:
        result = reader.decrypt(password)
        if result == 0:
            raise HTTPException(400, "Incorrect password")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    out = io.BytesIO()
    writer.write(out)
    return _pdf_response(out, "decrypted.pdf")


# ── static files & index ─────────────────────────────────────────────────────

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index():
    return FileResponse(str(STATIC_DIR / "index.html"))

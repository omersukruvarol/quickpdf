# QuickPDF

A fast, private PDF toolkit with a beautiful custom frontend and FastAPI backend.
All processing happens locally — your files are never uploaded to any external server.

---

## Features

| Tool | Description |
|---|---|
| 🔗 **Merge PDFs** | Combine multiple PDFs into one file |
| ✂️ **Split PDF** | Extract specific pages or page ranges |
| 🗜️ **Compress PDF** | Reduce file size using PyMuPDF stream compression |
| 🖼️ **PDF to Images** | Export pages as PNG, downloads as ZIP |
| 📑 **Images to PDF** | Combine JPG/PNG images into a single PDF |
| 💧 **Watermark** | Stamp diagonal text watermark on every page |
| 🔐 **Encrypt / Decrypt** | Password-protect or unlock a PDF |

---

## Setup

### 1. Clone / download the project

```bash
git clone <repo-url>
cd quickpdf
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `PyMuPDF` installs as `pymupdf` but is imported as `fitz`.
> On Apple Silicon you may need `pip install --upgrade pymupdf`.

### 4. Run the app

```bash
uvicorn main:app --reload
```

The app will be available at `http://localhost:8000`.

---

## Project Structure

```
quickpdf/
├── main.py          # FastAPI backend & API endpoints
├── static/
│   └── index.html   # Single-page frontend (all CSS/JS inline)
├── requirements.txt # Python dependencies
└── README.md        # This file
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/merge` | Merge multiple PDFs (`files[]`) |
| `POST` | `/api/split` | Split PDF by page ranges (`file`, `ranges`) |
| `POST` | `/api/compress` | Compress a PDF (`file`) |
| `POST` | `/api/pdf-to-images` | Convert pages to PNGs, returns ZIP (`file`, `dpi`) |
| `POST` | `/api/images-to-pdf` | Combine images into PDF (`files[]`) |
| `POST` | `/api/watermark` | Add text watermark (`file`, `text`, `font_size`) |
| `POST` | `/api/encrypt` | Encrypt with password (`file`, `password`) |
| `POST` | `/api/decrypt` | Decrypt with password (`file`, `password`) |

---

## Deployment

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t quickpdf .
docker run -p 8000:8000 quickpdf
```

### Railway / Render / Fly.io

Add a `Procfile`:

```
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `fastapi` | Web framework & API routing |
| `uvicorn` | ASGI server |
| `python-multipart` | Multipart form/file upload parsing |
| `PyPDF2` | PDF reading, writing, merging, splitting, encryption |
| `PyMuPDF` | PDF compression, high-quality page rendering |
| `Pillow` | Image processing for Images→PDF conversion |
| `reportlab` | Watermark page generation |
| `aiofiles` | Async file I/O support |

---

## License

MIT — free to use, modify, and distribute.

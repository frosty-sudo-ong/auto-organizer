
import io
import os
import zipfile
import hashlib
from pathlib import Path
from collections import defaultdict

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Auto Organizer")
app.mount("/static", StaticFiles(directory="static"), name="static")

MAX_SIZE = 100 * 1024 * 1024

CATEGORIES = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt"},
    "Spreadsheets": {".xls", ".xlsx", ".csv"},
    "Presentations": {".ppt", ".pptx"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv"},
    "Audio": {".mp3", ".wav", ".m4a", ".aac"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".cpp", ".json"}
}


def classify(filename):
    ext = Path(filename).suffix.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Other"


@app.get("/", response_class=HTMLResponse)
def home():
    return Path("static/index.html").read_text(encoding="utf-8")


@app.post("/api/organize")
async def organize(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(400, "Please upload files.")

    grouped = defaultdict(list)
    total = 0

    for upload in files:
        name = Path(upload.filename or "file").name
        data = await upload.read()
        total += len(data)

        if total > MAX_SIZE:
            raise HTTPException(413, "Maximum upload size is 100 MB.")

        grouped[classify(name)].append((name, data))

    memory = io.BytesIO()

    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
        for category, items in grouped.items():
            for name, data in items:
                safe_name = name.replace("/", "_").replace("\\", "_")
                archive.writestr(f"{category}/{safe_name}", data)

    memory.seek(0)

    return StreamingResponse(
        memory,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="organized-files.zip"'
        }
    )


@app.post("/api/duplicates")
async def find_duplicates(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(400, "Please upload files.")

    groups = defaultdict(list)
    total = 0

    for index, upload in enumerate(files):
        name = Path(upload.filename or "file").name
        hasher = hashlib.sha256()
        size = 0

        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break

            size += len(chunk)
            total += len(chunk)

            if total > MAX_SIZE:
                raise HTTPException(413, "Maximum upload size is 100 MB.")

            hasher.update(chunk)

        file_hash = hasher.hexdigest()

        groups[(size, file_hash)].append({
            "id": index,
            "name": name,
            "size": size
        })

    duplicates = []

    for (size, file_hash), group in groups.items():
        if len(group) > 1:
            duplicates.append({
                "files": group,
                "count": len(group),
                "saved_bytes": size * (len(group) - 1)
            })

    saved = sum(group["saved_bytes"] for group in duplicates)

    return JSONResponse({
        "groups": duplicates,
        "duplicate_count": sum(g["count"] - 1 for g in duplicates),
        "saved_bytes": saved
    })


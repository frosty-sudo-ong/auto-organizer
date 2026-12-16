import io, os, zipfile
from pathlib import Path
from collections import defaultdict
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Auto Organizer")
app.mount("/static", StaticFiles(directory="static"), name="static")

CATEGORIES = {
    "Images": {".png",".jpg",".jpeg",".gif",".webp",".svg",".bmp"},
    "Documents": {".pdf",".doc",".docx",".txt",".rtf",".odt"},
    "Spreadsheets": {".xls",".xlsx",".csv"},
    "Presentations": {".ppt",".pptx"},
    "Videos": {".mp4",".mov",".avi",".mkv"},
    "Audio": {".mp3",".wav",".m4a",".aac"},
    "Archives": {".zip",".rar",".7z",".tar",".gz"},
    "Code": {".py",".js",".html",".css",".java",".cpp",".json"}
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
        raise HTTPException(400, "Please upload at least one file.")
    grouped = defaultdict(list)
    total = 0
    for upload in files:
        name = Path(upload.filename or "file").name
        data = await upload.read()
        total += len(data)
        if total > 100 * 1024 * 1024:
            raise HTTPException(413, "Maximum total upload size is 100 MB.")
        grouped[classify(name)].append((name, data))
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
        for category, items in grouped.items():
            for name, data in items:
                safe_name = name.replace("/", "_").replace("\\\\", "_")
                archive.writestr(f"{category}/{safe_name}", data)
    memory.seek(0)
    return StreamingResponse(memory, media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="organized-files.zip"'})

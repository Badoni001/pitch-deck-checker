from dataclasses import asdict
import shutil
from fastapi import FastAPI, File, UploadFile
from analyser import analyze_pdf

app = FastAPI()

@app.post("/analyze")
def analyze(file: UploadFile = File(...), tolerance: float = 0.05):
    path = f"/tmp/{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    report = analyze_pdf(path, tolerance=tolerance)
    mentions = {k: [asdict(m) for m in v] for k, v in report["mentions"].items()}
    return {"mentions": mentions, "flags": report["flags"]}
"""
app.py - Versi website dari auto_lrc.

Install:  pip install stable-ts demucs flask
Jalanin:  python app.py   lalu buka http://127.0.0.1:5000
"""
import threading
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_file, send_from_directory

from auto_lrc import generate_lrc

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
UPLOADS.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

JOBS: dict[str, dict] = {}
WORK_LOCK = threading.Lock()  # model berat, proses satu-satu


def run_job(job_id: str, audio: Path, lines: list[str], opts: dict):
    job = JOBS[job_id]

    def log(msg):
        job["log"].append(msg)

    try:
        if WORK_LOCK.locked():
            log("⏳ Nunggu antrian...")
        with WORK_LOCK:
            job["status"] = "running"
            lrc, n = generate_lrc(audio, lines, opts["model"], opts["lang"],
                                  opts["offset"], opts["demucs"], log=log)
        if n != len(lines):
            log(f"⚠️  Jumlah baris beda (lirik {len(lines)}, hasil {n}). Cek manual ya.")
        job["lrc"] = lrc
        job["status"] = "done"
        log("✅ Done!")
    except Exception as e:
        job["status"] = "error"
        log(f"❌ Error: {e}")


@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")


@app.post("/api/jobs")
def create_job():
    f = request.files.get("audio")
    lyrics = request.form.get("lyrics", "")
    lines = [l.strip() for l in lyrics.splitlines() if l.strip()]
    if not f or not f.filename:
        return jsonify(error="File lagu belum dipilih."), 400
    if not lines:
        return jsonify(error="Liriknya masih kosong."), 400
    try:
        offset = float(request.form.get("offset") or 0)
    except ValueError:
        return jsonify(error="Offset harus angka."), 400

    job_id = uuid.uuid4().hex[:12]
    ext = Path(f.filename).suffix.lower() or ".mp3"
    audio = UPLOADS / f"{job_id}{ext}"
    f.save(audio)

    opts = {
        "model": request.form.get("model", "medium"),
        "lang": request.form.get("lang", "en"),
        "offset": offset,
        "demucs": request.form.get("demucs") == "1",
    }
    JOBS[job_id] = {"status": "queued", "log": [], "lrc": None,
                    "name": Path(f.filename).stem}
    threading.Thread(target=run_job, args=(job_id, audio, lines, opts), daemon=True).start()
    return jsonify(id=job_id)


@app.get("/api/jobs/<job_id>")
def job_status(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify(error="Job nggak ada."), 404
    return jsonify(status=job["status"], log=job["log"], lrc=job["lrc"])


@app.get("/api/jobs/<job_id>/download")
def download(job_id):
    job = JOBS.get(job_id)
    if not job or not job["lrc"]:
        return jsonify(error="Belum selesai."), 404
    out = UPLOADS / f"{job_id}.lrc"
    out.write_text(job["lrc"], encoding="utf-8")
    return send_file(out, as_attachment=True, download_name=f"{job['name']}.lrc")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

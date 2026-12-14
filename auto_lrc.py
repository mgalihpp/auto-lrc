"""
auto_lrc.py - Bikin file .lrc otomatis dari file lagu + lirik (txt).

Install dulu:
    pip install stable-ts demucs

Pakai:
    python auto_lrc.py lagu.mp3 lirik.txt
    python auto_lrc.py lagu.mp3 lirik.txt --no-demucs          # skip pisah vokal (lebih cepat)
    python auto_lrc.py lagu.mp3 lirik.txt --model large-v3     # lebih akurat, lebih berat
    python auto_lrc.py lagu.mp3 lirik.txt --offset -0.2        # geser semua timestamp

Output: lagu.lrc (di folder yang sama dengan file lagu)
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def fmt(t: float) -> str:
    t = max(0.0, t)
    m, s = divmod(t, 60)
    return f"[{int(m):02d}:{s:05.2f}]"


def separate_vocals(audio: Path, workdir: Path, log=print) -> Path:
    cmd = [sys.executable, "-m", "demucs", "--two-stems=vocals", "-o", str(workdir), str(audio)]
    try:
        subprocess.run(cmd, check=True)
    except Exception as e:
        log(f"⚠️  Demucs gagal ({e}), lanjut pake audio asli.")
        return audio
    found = list(workdir.rglob("vocals.wav"))
    if not found:
        log("⚠️  File vokal nggak ketemu, lanjut pake audio asli.")
        return audio
    return found[0]


_MODELS = {}


def load_model(name: str):
    import stable_whisper
    if name not in _MODELS:
        _MODELS[name] = stable_whisper.load_model(name)
    return _MODELS[name]


def generate_lrc(audio: Path, lines: list[str], model_name="medium", lang="en",
                 offset=0.0, use_demucs=True, log=print) -> tuple[str, int]:
    """Balikin (isi .lrc, jumlah segmen hasil align)."""
    import importlib.util
    if importlib.util.find_spec("stable_whisper") is None:
        raise RuntimeError("stable-ts belum ke-install (pip install stable-ts)")
    if use_demucs and importlib.util.find_spec("demucs") is None:
        log("⚠️  demucs belum ke-install, lanjut pake audio asli.")
        use_demucs = False
    workdir = Path(tempfile.mkdtemp(prefix="autolrc_"))
    try:
        if use_demucs:
            log("🎤 Misahin vokal pake demucs (sabar ya, agak lama)...")
        src = separate_vocals(audio, workdir, log) if use_demucs else audio
        log(f"🧠 Load model Whisper '{model_name}'...")
        model = load_model(model_name)
        log("⏱️  Nyocokin lirik ke audio...")
        result = model.align(str(src), "\n".join(lines), language=lang, original_split=True)
        segs = [s for s in result.segments if s.text.strip()]
        out = [f"{fmt(s.start + offset)}{s.text.strip()}" for s in segs]
        return "\n".join(out) + "\n", len(segs)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description="Auto generate .lrc dari lagu + lirik")
    p.add_argument("audio", help="file lagu (mp3/wav/flac/m4a)")
    p.add_argument("lyrics", help="file lirik .txt, 1 baris = 1 line")
    p.add_argument("-o", "--output", help="nama file output .lrc")
    p.add_argument("--model", default="medium", help="tiny/base/small/medium/large-v3 (default: medium)")
    p.add_argument("--lang", default="en", help="bahasa lagu (default: en)")
    p.add_argument("--offset", type=float, default=0.0, help="geser timestamp (detik)")
    p.add_argument("--no-demucs", action="store_true", help="skip pemisahan vokal")
    args = p.parse_args()

    audio = Path(args.audio)
    lyrics_path = Path(args.lyrics)
    if not audio.exists():
        sys.exit(f"❌ File lagu nggak ada: {audio}")
    if not lyrics_path.exists():
        sys.exit(f"❌ File lirik nggak ada: {lyrics_path}")

    lines = [l.strip() for l in lyrics_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not lines:
        sys.exit("❌ File liriknya kosong.")

    try:
        import stable_whisper
    except ImportError:
        sys.exit("❌ stable-ts belum ke-install. Jalanin: pip install stable-ts")

    lrc, n = generate_lrc(audio, lines, args.model, args.lang, args.offset, not args.no_demucs)
    if n != len(lines):
        print(f"⚠️  Jumlah baris beda (lirik {len(lines)}, hasil {n}). Cek manual ya.")
    out_path = Path(args.output) if args.output else audio.with_suffix(".lrc")
    out_path.write_text(lrc, encoding="utf-8")
    print(f"✅ Done! -> {out_path}")


if __name__ == "__main__":
    main()

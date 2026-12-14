# Auto LRC

Bikin file `.lrc` (lirik ber-timestamp) otomatis dari file lagu + lirik, pakai [stable-ts](https://github.com/jianfch/stable-ts) (Whisper) dan [demucs](https://github.com/facebookresearch/demucs) untuk memisahkan vokal.

## Install

Butuh Python 3.10+ dan [ffmpeg](https://ffmpeg.org/) di PATH.

```bash
pip install -r requirements.txt
```

## Web

```bash
python app.py
```

Buka http://127.0.0.1:5000, upload lagu, tempel lirik, klik **Sync**.

Model Whisper diunduh sekali saat pertama dipakai (ke `~/.cache/whisper`).

## CLI

```bash
python auto_lrc.py lagu.mp3 lirik.txt
python auto_lrc.py lagu.mp3 lirik.txt --no-demucs        # lebih cepat
python auto_lrc.py lagu.mp3 lirik.txt --model large-v3   # lebih akurat
python auto_lrc.py lagu.mp3 lirik.txt --lang id --offset -0.2
```

Output: `lagu.lrc` di folder yang sama dengan file lagu.

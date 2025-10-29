#!/usr/bin/env python3
"""
Jednoduchý YouTube to Subtitle - pouze pomocí Whisper
"""

import yt_dlp
import whisper
import os
import tempfile
import re

VIDEO_URL = "https://www.youtube.com/watch?v=S6khSUfIIRU"
LANGUAGE = "cs"
OUTPUT_DIR = "."

print("="*60)
print("YouTube Subtitle Generator (Whisper AI)")
print("="*60)
print(f"Video: {VIDEO_URL}")
print(f"Jazyk: {LANGUAGE}")
print("="*60)

# Stáhni pouze audio
print("\n1. Stahuji audio z YouTube...")

ydl_opts = {
    'format': 'bestaudio/best',
    'outtmpl': os.path.join(OUTPUT_DIR, 'temp_audio.%(ext)s'),
    'quiet': True,
    'no_warnings': True,
}

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(VIDEO_URL, download=True)
        video_title = info.get('title', 'video')
        # Vyčisti název
        video_title = re.sub(r'[<>:"/\\|?*]', '', video_title)
        print(f"   Název videa: {video_title}")
except Exception as e:
    print(f"Chyba pri stahovani: {e}")
    exit(1)

# Najdi stažený soubor
audio_file = None
for ext in ['.webm', '.m4a', '.opus', '.mp3', '.ogg']:
    test_file = os.path.join(OUTPUT_DIR, f'temp_audio{ext}')
    if os.path.exists(test_file):
        audio_file = test_file
        break

if not audio_file:
    print("Audio soubor nebyl nalezen!")
    exit(1)

print(f"   Audio stazeno: {audio_file}")

# Načti Whisper model
print("\n2. Nacitam Whisper model (medium)...")
print("   (Prvni spusteni muze trvat dele - stahuje model)")
model = whisper.load_model("medium")

# Proveď transkripci
print("\n3. Rozpoznavam rec (muze to trvat 10-20 minut)...")
result = model.transcribe(audio_file, language=LANGUAGE, verbose=True)

# Uloží SRT
def write_srt(segments, file):
    for i, segment in enumerate(segments):
        start = segment["start"]
        end = segment["end"]
        text = segment["text"].strip()
        
        # Formát času HH:MM:SS,mmm
        def format_time(seconds):
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = seconds % 60
            milliseconds = int((secs % 1) * 1000)
            secs = int(secs)
            return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
        
        file.write(f"{i + 1}\n")
        file.write(f"{format_time(start)} --> {format_time(end)}\n")
        file.write(f"{text}\n\n")

srt_path = os.path.join(OUTPUT_DIR, f"{video_title}.srt")
print(f"\n4. Ukladam SRT titulky: {srt_path}")
with open(srt_path, "w", encoding="utf-8") as f:
    write_srt(result["segments"], f)

# Smaž dočasný audio soubor
print("\n5. Mazani docasneho audio souboru...")
try:
    os.remove(audio_file)
except:
    pass

print("\n" + "="*60)
print("HOTOVO!")
print("="*60)
print(f"SRT soubor: {srt_path}")
print("Titulky jsou pripravene k pouziti!")

#!/usr/bin/env python3
"""
Quick YouTube subtitle download
"""

import os
import sys

# Přidej cestu k modulu
sys.path.insert(0, os.path.dirname(__file__))

from youtube_subtitle_downloader import download_existing_subtitles, download_audio_and_generate_subtitles

# Konfigurace
VIDEO_URL = "https://www.youtube.com/watch?v=S6khSUfIIRU&t=2055s"
LANGUAGE = "cs"  # čeština
OUTPUT_DIR = "."  # aktuální složka

print("=" * 60)
print("🎬 YouTube Subtitle Downloader")
print("=" * 60)
print(f"📹 Video URL: {VIDEO_URL}")
print(f"🌍 Jazyk: {LANGUAGE}")
print(f"📁 Výstup: {OUTPUT_DIR}")
print("=" * 60)
print()

# Zkusíme nejprve stáhnout existující titulky
print("🔄 KROK 1: Pokus o stažení existujících titulků...")
result = download_existing_subtitles(VIDEO_URL, LANGUAGE, OUTPUT_DIR)

if result:
    print("\n" + "=" * 60)
    print("✅ ÚSPĚCH! Titulky staženy!")
    print("=" * 60)
    print(f"📄 SRT soubor: {result['srt']}")
    print(f"📄 VTT soubor: {result['vtt']}")
    print("\n💡 Titulky jsou připravené k použití!")
else:
    print("\n⚠️ Existující titulky nejsou dostupné")
    print("\n🔄 KROK 2: Generování titulků pomocí Whisper AI...")
    print("⏳ UPOZORNĚNÍ: Toto může trvat 10-20 minut!")
    print()
    
    choice = input("Pokračovat s generováním? (y/n) [y]: ").strip().lower()
    if choice == 'n':
        print("❌ Přerušeno uživatelem")
        sys.exit(0)
    
    result = download_audio_and_generate_subtitles(
        VIDEO_URL, 
        LANGUAGE, 
        OUTPUT_DIR, 
        whisper_model='medium'
    )
    
    if result:
        print("\n" + "=" * 60)
        print("✅ ÚSPĚCH! Titulky vygenerovány!")
        print("=" * 60)
        print(f"📄 SRT soubor: {result['srt']}")
        print(f"📄 VTT soubor: {result['vtt']}")
        print("\n💡 Titulky jsou připravené k použití!")
    else:
        print("\n❌ Nepodařilo se vygenerovat titulky")

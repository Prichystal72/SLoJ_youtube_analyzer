#!/usr/bin/env python3
"""
Generátor titulků pro video soubory pomocí Whisper
Alternativní řešení pro případy, kdy FFmpeg není správně nastaven
"""

import whisper
import os
from moviepy.editor import VideoFileClip
import tempfile

def extract_audio_and_transcribe(video_path, language="cs", output_dir="."):
    """
    Extrahuje audio z videa a vytvoří titulky pomocí Whisper
    """
    print(f"Zpracovávám video: {video_path}")
    
    # Zkontroluj, jestli video existuje
    if not os.path.exists(video_path):
        print(f"ERROR: Video soubor neexistuje: {video_path}")
        return None
    
    # Vytvoř dočasný audio soubor
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
        temp_audio_path = temp_audio.name
    
    try:
        print("Extraktuji audio z videa...")
        # Extraktuj audio pomocí moviepy
        video = VideoFileClip(video_path)
        audio = video.audio
        audio.write_audiofile(temp_audio_path, verbose=False, logger=None)
        audio.close()
        video.close()
        print("Audio extrahovano úspěšně!")
        
        # Načti Whisper model
        print("Načítám Whisper model...")
        model = whisper.load_model("medium")
        
        # Proveď transkripci
        print("Rozpoznávám řeč...")
        result = model.transcribe(temp_audio_path, language=language)
        
        # Vytvoř název výstupních souborů
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        srt_path = os.path.join(output_dir, f"{base_name}.srt")
        vtt_path = os.path.join(output_dir, f"{base_name}.vtt")
        
        # Uloží SRT
        print(f"Ukládám SRT titulky: {srt_path}")
        with open(srt_path, "w", encoding="utf-8") as srt_file:
            write_srt(result["segments"], srt_file)
        
        # Uloží VTT
        print(f"Ukládám VTT titulky: {vtt_path}")
        with open(vtt_path, "w", encoding="utf-8") as vtt_file:
            write_vtt(result["segments"], vtt_file)
        
        print("✅ Titulky úspěšně vygenerovány!")
        print(f"📄 SRT soubor: {srt_path}")
        print(f"📄 VTT soubor: {vtt_path}")
        
        return {"srt": srt_path, "vtt": vtt_path}
        
    except Exception as e:
        print(f"ERROR při zpracování: {e}")
        return None
    finally:
        # Smaž dočasný soubor
        if os.path.exists(temp_audio_path):
            os.unlink(temp_audio_path)

def write_srt(segments, file):
    """Zapíše segmenty do SRT formátu"""
    for i, segment in enumerate(segments):
        start_time = format_time_srt(segment["start"])
        end_time = format_time_srt(segment["end"])
        text = segment["text"].strip()
        
        file.write(f"{i + 1}\n")
        file.write(f"{start_time} --> {end_time}\n")
        file.write(f"{text}\n\n")

def write_vtt(segments, file):
    """Zapíše segmenty do VTT formátu"""
    file.write("WEBVTT\n\n")
    for segment in segments:
        start_time = format_time_vtt(segment["start"])
        end_time = format_time_vtt(segment["end"])
        text = segment["text"].strip()
        
        file.write(f"{start_time} --> {end_time}\n")
        file.write(f"{text}\n\n")

def format_time_srt(seconds):
    """Formátuje čas pro SRT formát (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = seconds % 60
    milliseconds = int((seconds % 1) * 1000)
    seconds = int(seconds)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"

def format_time_vtt(seconds):
    """Formátuje čas pro VTT formát (HH:MM:SS.mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = seconds % 60
    milliseconds = int((seconds % 1) * 1000)
    seconds = int(seconds)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"

if __name__ == "__main__":
    # Nastavení
    video_path = r"C:\Users\prich\Videos\__milada_mereni\final_project_milada_2025_I\2025_09_20_Milada2025_v2.mp4"
    output_dir = r"C:\gyrus_game"
    language = "cs"  # čeština
    
    print("🎬 Generátor titulků pomocí Whisper")
    print("=" * 40)
    
    # Spusť generování titulků
    result = extract_audio_and_transcribe(video_path, language, output_dir)
    
    if result:
        print("\n✅ Hotovo! Titulky jsou připravené k použití.")
        print("💡 Pro Sony Vegas použij SRT soubor.")
    else:
        print("\n❌ Nepodařilo se vygenerovat titulky.")
#!/usr/bin/env python3
"""
YouTube Subtitle Downloader & Generator
Stahuje existující titulky nebo generuje nové pomocí Whisper
"""

import os
import sys
import tempfile
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import SRTFormatter, WebVTTFormatter
import yt_dlp
import whisper
import re

def extract_video_id(url):
    """Extrahuje YouTube video ID z URL"""
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'^([0-9A-Za-z_-]{11})$'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None

def download_existing_subtitles(video_url, language='cs', output_dir='.'):
    """
    Stáhne existující titulky z YouTube videa
    """
    print(f"🔍 Hledám existující titulky pro video: {video_url}")
    
    video_id = extract_video_id(video_url)
    if not video_id:
        print("❌ Nepodařilo se extrahovat video ID z URL")
        return None
    
    print(f"📹 Video ID: {video_id}")
    
    try:
        # Pokus o stažení titulků (starší API styl)
        print(f"🌍 Stahuji titulky v jazyce: {language}")
        
        try:
            # Zkus získat titulky přímo
            subtitle_data = YouTubeTranscriptApi.get_transcript(video_id, languages=[language])
            print(f"✅ Nalezeny titulky v jazyce: {language}")
        except Exception as e1:
            print(f"⚠️ Titulky v jazyce '{language}' nejsou dostupné")
            print("💡 Zkusím stáhnout v angličtině (en)...")
            try:
                subtitle_data = YouTubeTranscriptApi.get_transcript(video_id, languages=['en'])
                language = 'en'
                print(f"✅ Nalezeny titulky v jazyce: en")
            except Exception as e2:
                print("❌ Žádné titulky nejsou dostupné pro toto video")
                print(f"   Chyba: {str(e2)[:100]}")
                return None
        
        # Získej název videa
        ydl_opts = {'quiet': True, 'no_warnings': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
            video_title = info.get('title', 'video')
            # Vyčisti název pro soubor
            video_title = re.sub(r'[<>:"/\\|?*]', '', video_title)
        
        # Vytvoř názvy souborů
        base_name = f"{video_title}_{language}"
        srt_path = os.path.join(output_dir, f"{base_name}.srt")
        vtt_path = os.path.join(output_dir, f"{base_name}.vtt")
        
        # Uloží SRT
        print(f"\n💾 Ukládám SRT titulky: {srt_path}")
        srt_formatter = SRTFormatter()
        srt_content = srt_formatter.format_transcript(subtitle_data)
        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        
        # Uloží VTT
        print(f"💾 Ukládám VTT titulky: {vtt_path}")
        vtt_formatter = WebVTTFormatter()
        vtt_content = vtt_formatter.format_transcript(subtitle_data)
        with open(vtt_path, 'w', encoding='utf-8') as f:
            f.write(vtt_content)
        
        print("\n✅ Titulky úspěšně staženy!")
        return {"srt": srt_path, "vtt": vtt_path, "type": "existing"}
        
    except Exception as e:
        print(f"\n⚠️ Nepodařilo se stáhnout existující titulky: {e}")
        return None

def download_audio_and_generate_subtitles(video_url, language='cs', output_dir='.', whisper_model='medium'):
    """
    Stáhne audio z YouTube a vygeneruje titulky pomocí Whisper
    """
    print(f"\n🎵 Stahuji audio z YouTube videa...")
    
    # Dočasný soubor pro audio
    temp_audio = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False)
    temp_audio_path = temp_audio.name
    temp_audio.close()
    
    try:
        # Stáhni audio pomocí yt-dlp
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': temp_audio_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': False,
            'no_warnings': False,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print("📥 Stahuji video...")
            info = ydl.extract_info(video_url, download=True)
            video_title = info.get('title', 'video')
            # Vyčisti název
            video_title = re.sub(r'[<>:"/\\|?*]', '', video_title)
        
        # Najdi stažený audio soubor
        audio_file = temp_audio_path
        if not os.path.exists(audio_file):
            # yt-dlp přidává .mp3 na konec
            audio_file = temp_audio_path + '.mp3'
        
        if not os.path.exists(audio_file):
            print(f"❌ Audio soubor nebyl nalezen: {audio_file}")
            return None
        
        print(f"✅ Audio staženo: {audio_file}")
        
        # Načti Whisper model
        print(f"\n🤖 Načítám Whisper model '{whisper_model}'...")
        model = whisper.load_model(whisper_model)
        
        # Proveď transkripci
        print("🎤 Rozpoznávám řeč (může to chvíli trvat)...")
        result = model.transcribe(audio_file, language=language, verbose=True)
        
        # Vytvoř názvy souborů
        base_name = f"{video_title}_whisper"
        srt_path = os.path.join(output_dir, f"{base_name}.srt")
        vtt_path = os.path.join(output_dir, f"{base_name}.vtt")
        
        # Uloží SRT
        print(f"\n💾 Ukládám SRT titulky: {srt_path}")
        with open(srt_path, "w", encoding="utf-8") as srt_file:
            write_srt(result["segments"], srt_file)
        
        # Uloží VTT
        print(f"💾 Ukládám VTT titulky: {vtt_path}")
        with open(vtt_path, "w", encoding="utf-8") as vtt_file:
            write_vtt(result["segments"], vtt_file)
        
        print("\n✅ Titulky úspěšně vygenerovány!")
        return {"srt": srt_path, "vtt": vtt_path, "type": "generated"}
        
    except Exception as e:
        print(f"\n❌ Chyba při generování titulků: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        # Smaž dočasné soubory
        for ext in ['', '.mp3', '.webm', '.m4a']:
            temp_file = temp_audio_path + ext
            if os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                except:
                    pass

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

def main():
    print("=" * 60)
    print("🎬 YouTube Subtitle Downloader & Generator")
    print("=" * 60)
    print()
    
    # Konfigurace
    video_url = input("📹 Zadej URL YouTube videa: ").strip()
    
    if not video_url:
        print("❌ URL nemůže být prázdné!")
        return
    
    language = input("🌍 Jazyk titulků (cs/en/sk/...): [cs]: ").strip() or "cs"
    output_dir = input("📁 Výstupní složka [aktuální]: ").strip() or "."
    
    # Vytvoř výstupní složku pokud neexistuje
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print("\n" + "=" * 60)
    print("🔄 Režim zpracování:")
    print("1. Pokusit se stáhnout existující titulky (rychlé)")
    print("2. Vygenerovat nové titulky pomocí Whisper AI (pomalé, přesnější)")
    print("3. Auto - zkusit existující, pokud nejsou, vygenerovat")
    print("=" * 60)
    
    mode = input("Vyber režim [3]: ").strip() or "3"
    
    result = None
    
    if mode == "1":
        # Pouze existující titulky
        result = download_existing_subtitles(video_url, language, output_dir)
    
    elif mode == "2":
        # Pouze generování
        whisper_model = input("🤖 Whisper model (tiny/base/small/medium/large) [medium]: ").strip() or "medium"
        result = download_audio_and_generate_subtitles(video_url, language, output_dir, whisper_model)
    
    else:
        # Auto režim
        result = download_existing_subtitles(video_url, language, output_dir)
        
        if not result:
            print("\n🤖 Existující titulky nejsou dostupné, generuji nové pomocí Whisper AI...")
            whisper_model = input("🤖 Whisper model (tiny/base/small/medium/large) [medium]: ").strip() or "medium"
            result = download_audio_and_generate_subtitles(video_url, language, output_dir, whisper_model)
    
    if result:
        print("\n" + "=" * 60)
        print("✅ HOTOVO!")
        print("=" * 60)
        print(f"📄 SRT soubor: {result['srt']}")
        print(f"📄 VTT soubor: {result['vtt']}")
        print(f"🔖 Typ: {result['type']}")
        print("\n💡 Titulky jsou připravené k použití ve video editoru!")
    else:
        print("\n❌ Nepodařilo se získat titulky.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Přerušeno uživatelem")
    except Exception as e:
        print(f"\n❌ Neočekávaná chyba: {e}")
        import traceback
        traceback.print_exc()

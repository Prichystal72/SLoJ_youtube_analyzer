#!/usr/bin/env python3
"""
Rychlé stažení titulků z YouTube (bez Whisper AI)
Pouze stáhne existující titulky pokud jsou dostupné
"""

from youtube_transcript_api import YouTubeTranscriptApi
import re
import sys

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

def download_subtitles(video_url):
    """Stáhne titulky z YouTube"""
    print("="*70)
    print("📥 YouTube Subtitle Downloader (FAST)")
    print("="*70)
    
    video_id = extract_video_id(video_url)
    if not video_id:
        print("❌ Nepodařilo se extrahovat video ID")
        return None
    
    print(f"📹 Video ID: {video_id}")
    
    try:
        # Zkus získat seznam všech dostupných titulků
        print("\n🔍 Hledám dostupné titulky...")
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        
        print("\n📋 Dostupné titulky:")
        available = []
        for transcript in transcript_list:
            auto = "AUTO" if transcript.is_generated else "MANUAL"
            print(f"   - {transcript.language} [{transcript.language_code}] ({auto})")
            available.append(transcript)
        
        if not available:
            print("\n❌ Žádné titulky nejsou dostupné")
            return None
        
        # Vyber první dostupné (preferuj manuální)
        manual_transcripts = [t for t in available if not t.is_generated]
        selected = manual_transcripts[0] if manual_transcripts else available[0]
        
        print(f"\n✅ Vybírám: {selected.language} [{selected.language_code}]")
        transcript_data = selected.fetch()
        
        # Ulož do SRT
        filename = f"{video_id}_{selected.language_code}.srt"
        save_srt(transcript_data, filename)
        
        print(f"\n💾 Uloženo do: {filename}")
        print(f"📊 Celkem segmentů: {len(transcript_data)}")
        
        return filename
        
    except Exception as e:
        print(f"\n❌ Chyba: {str(e)}")
        print("\n💡 Toto video pravděpodobně nemá žádné titulky.")
        print("   Použij Whisper AI v GUI aplikaci pro vygenerování.")
        return None

def save_srt(segments, filename):
    """Uloží segmenty do SRT formátu"""
    with open(filename, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, 1):
            start = format_time_srt(segment['start'])
            end = format_time_srt(segment['end'])
            text = segment['text']
            
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{text}\n\n")

def format_time_srt(seconds):
    """Formátuje čas pro SRT (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    milliseconds = int((secs % 1) * 1000)
    secs = int(secs)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

if __name__ == "__main__":
    # Video URL
    VIDEO_URL = "https://www.youtube.com/watch?v=S6khSUfIIRU"
    
    if len(sys.argv) > 1:
        VIDEO_URL = sys.argv[1]
    
    print(f"Video: {VIDEO_URL}\n")
    
    result = download_subtitles(VIDEO_URL)
    
    if result:
        print("\n" + "="*70)
        print("✅ HOTOVO!")
        print("="*70)
        print(f"\nNyní můžeš:")
        print(f"1. Otevřít GUI aplikaci (video_analyzer_gui.py)")
        print(f"2. Kliknout 'Načíst SRT'")
        print(f"3. Vybrat soubor: {result}")
    else:
        print("\n" + "="*70)
        print("❌ NEPODAŘILO SE")
        print("="*70)
        print("\nVideo nemá titulky. Můžeš:")
        print("1. Otevřít GUI aplikaci")
        print("2. Použít Whisper AI (bude trvat déle, ale vytvoří titulky)")

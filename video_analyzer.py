#!/usr/bin/env python3
"""
YouTube Video Analyzer - Vyhledávání prohlášení a timestamps
Analyzuje video titulky a najde konkrétní fráze s časovými značkami
"""

import yt_dlp
import whisper
import os
import re
from datetime import timedelta

VIDEO_URL = "https://www.youtube.com/watch?v=S6khSUfIIRU"
LANGUAGE = "cs"
OUTPUT_DIR = "."

class VideoAnalyzer:
    def __init__(self, video_url, language="cs"):
        self.video_url = video_url
        self.language = language
        self.transcript = None
        self.video_title = None
        
    def download_and_transcribe(self):
        """Stáhne audio a vytvoří přepis pomocí Whisper"""
        print("="*70)
        print("🎬 YouTube Video Analyzer")
        print("="*70)
        print(f"📹 Video: {self.video_url}")
        print(f"🌍 Jazyk: {self.language}")
        print("="*70)
        
        # Stáhni audio
        print("\n📥 KROK 1: Stahování audia z YouTube...")
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(OUTPUT_DIR, 'temp_audio.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.video_url, download=True)
                self.video_title = info.get('title', 'video')
                self.video_title = re.sub(r'[<>:"/\\|?*]', '', self.video_title)
                duration = info.get('duration', 0)
                print(f"   ✅ Název: {self.video_title}")
                print(f"   ⏱️  Délka: {timedelta(seconds=duration)}")
        except Exception as e:
            print(f"   ❌ Chyba: {e}")
            return False
        
        # Najdi audio soubor
        audio_file = None
        for ext in ['.webm', '.m4a', '.opus', '.mp3', '.ogg']:
            test_file = os.path.join(OUTPUT_DIR, f'temp_audio{ext}')
            if os.path.exists(test_file):
                audio_file = test_file
                break
        
        if not audio_file:
            print("   ❌ Audio soubor nebyl nalezen!")
            return False
        
        print(f"   ✅ Audio staženo: {os.path.basename(audio_file)}")
        
        # Načti Whisper model
        print("\n🤖 KROK 2: Načítání Whisper AI modelu...")
        print("   (První spuštění může trvat déle - stahuje se model)")
        model = whisper.load_model("medium")
        print("   ✅ Model načten")
        
        # Proveď transkripci
        print("\n🎤 KROK 3: Rozpoznávání řeči...")
        print("   ⏳ Toto může trvat 10-20 minut pro delší video")
        print("   💡 Sleduj progress níže:")
        print()
        
        result = model.transcribe(audio_file, language=self.language, verbose=True)
        self.transcript = result["segments"]
        
        # Smaž dočasný soubor
        try:
            os.remove(audio_file)
        except:
            pass
        
        print("\n   ✅ Přepis dokončen!")
        print(f"   📊 Celkem segmentů: {len(self.transcript)}")
        
        # Ulož přepis do souboru
        self.save_transcript()
        
        return True
    
    def save_transcript(self):
        """Uloží kompletní přepis do textového souboru"""
        txt_path = os.path.join(OUTPUT_DIR, f"{self.video_title}_transcript.txt")
        
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(f"Přepis videa: {self.video_title}\n")
            f.write(f"URL: {self.video_url}\n")
            f.write("="*70 + "\n\n")
            
            for segment in self.transcript:
                timestamp = self.format_timestamp(segment["start"])
                text = segment["text"].strip()
                f.write(f"[{timestamp}] {text}\n")
        
        print(f"\n💾 Kompletní přepis uložen: {txt_path}")
        
        # Ulož i SRT
        srt_path = os.path.join(OUTPUT_DIR, f"{self.video_title}.srt")
        self.save_srt(srt_path)
        print(f"💾 SRT titulky uloženy: {srt_path}")
    
    def save_srt(self, path):
        """Uloží titulky ve formátu SRT"""
        with open(path, "w", encoding="utf-8") as f:
            for i, segment in enumerate(self.transcript):
                start = self.format_time_srt(segment["start"])
                end = self.format_time_srt(segment["end"])
                text = segment["text"].strip()
                
                f.write(f"{i + 1}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
    
    def format_time_srt(self, seconds):
        """Formátuje čas pro SRT (HH:MM:SS,mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        milliseconds = int((secs % 1) * 1000)
        secs = int(secs)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
    
    def format_timestamp(self, seconds):
        """Formátuje timestamp pro zobrazení"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"
    
    def search_phrase(self, phrase, case_sensitive=False):
        """Vyhledá frázi v přepisu a vrátí všechny výskyty s timestamps"""
        if not self.transcript:
            print("❌ Nejprve musíš vytvořit přepis!")
            return []
        
        results = []
        search_phrase = phrase if case_sensitive else phrase.lower()
        
        for segment in self.transcript:
            text = segment["text"]
            search_text = text if case_sensitive else text.lower()
            
            if search_phrase in search_text:
                results.append({
                    'timestamp': segment["start"],
                    'formatted_time': self.format_timestamp(segment["start"]),
                    'text': text.strip(),
                    'start': segment["start"],
                    'end': segment["end"]
                })
        
        return results
    
    def search_words(self, words, match_all=False):
        """Vyhledá segmenty obsahující konkrétní slova"""
        if not self.transcript:
            print("❌ Nejprve musíš vytvořit přepis!")
            return []
        
        results = []
        words_lower = [w.lower() for w in words]
        
        for segment in self.transcript:
            text_lower = segment["text"].lower()
            
            if match_all:
                # Všechna slova musí být přítomna
                if all(word in text_lower for word in words_lower):
                    results.append({
                        'timestamp': segment["start"],
                        'formatted_time': self.format_timestamp(segment["start"]),
                        'text': segment["text"].strip(),
                        'start': segment["start"],
                        'end': segment["end"]
                    })
            else:
                # Stačí jedno slovo
                if any(word in text_lower for word in words_lower):
                    results.append({
                        'timestamp': segment["start"],
                        'formatted_time': self.format_timestamp(segment["start"]),
                        'text': segment["text"].strip(),
                        'start': segment["start"],
                        'end': segment["end"]
                    })
        
        return results
    
    def display_results(self, results, search_term):
        """Zobrazí výsledky vyhledávání"""
        print("\n" + "="*70)
        print(f"🔍 Výsledky vyhledávání: '{search_term}'")
        print("="*70)
        
        if not results:
            print("❌ Žádné výsledky nenalezeny")
            return
        
        print(f"✅ Nalezeno {len(results)} výskytů:\n")
        
        for i, result in enumerate(results, 1):
            print(f"{i}. [{result['formatted_time']}] {result['text']}")
            # Vytvoř YouTube link s časovou značkou
            timestamp_seconds = int(result['timestamp'])
            youtube_link = f"{self.video_url}&t={timestamp_seconds}s"
            print(f"   🔗 {youtube_link}")
            print()
        
        # Ulož výsledky do souboru
        self.save_search_results(results, search_term)
    
    def save_search_results(self, results, search_term):
        """Uloží výsledky vyhledávání do souboru"""
        safe_term = re.sub(r'[<>:"/\\|?*]', '_', search_term)
        filename = f"search_{safe_term}_{len(results)}_results.txt"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"Vyhledávání: '{search_term}'\n")
            f.write(f"Video: {self.video_title}\n")
            f.write(f"Nalezeno výskytů: {len(results)}\n")
            f.write("="*70 + "\n\n")
            
            for i, result in enumerate(results, 1):
                timestamp_seconds = int(result['timestamp'])
                youtube_link = f"{self.video_url}&t={timestamp_seconds}s"
                
                f.write(f"{i}. [{result['formatted_time']}]\n")
                f.write(f"   Text: {result['text']}\n")
                f.write(f"   Link: {youtube_link}\n\n")
        
        print(f"💾 Výsledky uloženy do: {filename}")
    
    def interactive_search(self):
        """Interaktivní vyhledávání"""
        print("\n" + "="*70)
        print("🔍 INTERAKTIVNÍ VYHLEDÁVÁNÍ")
        print("="*70)
        print("Zadej 'q' nebo 'quit' pro ukončení\n")
        
        while True:
            search_term = input("🔎 Co chceš najít? ").strip()
            
            if search_term.lower() in ['q', 'quit', 'exit']:
                print("👋 Ukončuji vyhledávání")
                break
            
            if not search_term:
                continue
            
            # Vyhledej
            results = self.search_phrase(search_term)
            self.display_results(results, search_term)
            
            print()

def main():
    analyzer = VideoAnalyzer(VIDEO_URL, LANGUAGE)
    
    # Vytvoř přepis
    if not analyzer.download_and_transcribe():
        print("❌ Nepodařilo se vytvořit přepis")
        return
    
    print("\n" + "="*70)
    print("✅ PŘEPIS DOKONČEN!")
    print("="*70)
    
    # Interaktivní vyhledávání
    analyzer.interactive_search()
    
    # Nebo můžeš vyhledat konkrétní věci rovnou:
    # results = analyzer.search_phrase("důležité prohlášení")
    # analyzer.display_results(results, "důležité prohlášení")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Přerušeno uživatelem")
    except Exception as e:
        print(f"\n❌ Chyba: {e}")
        import traceback
        traceback.print_exc()

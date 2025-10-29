"""Test stahování titulků"""
import os
import tempfile
import yt_dlp

# Test video
video_url = "https://www.youtube.com/watch?v=S6khSUfIIRU"
video_id = "S6khSUfIIRU"
temp_dir = tempfile.gettempdir()

print(f"Test video: {video_url}")
print(f"Temp dir: {temp_dir}")
print()

# Zkus stáhnout titulky
for lang in ['cs', 'en']:
    print(f"Zkouším {lang}...")
    
    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': [lang],
        'subtitlesformat': 'srt',
        'outtmpl': os.path.join(temp_dir, f'test_subs_{video_id}'),
        'quiet': False,
        'verbose': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
        
        # Zkontroluj soubory
        srt_file = os.path.join(temp_dir, f'test_subs_{video_id}.{lang}.srt')
        vtt_file = os.path.join(temp_dir, f'test_subs_{video_id}.{lang}.vtt')
        
        if os.path.exists(srt_file):
            print(f"✅ Nalezen SRT: {srt_file}")
            print(f"   Velikost: {os.path.getsize(srt_file)} bytes")
            # Cleanup
            os.remove(srt_file)
        elif os.path.exists(vtt_file):
            print(f"✅ Nalezen VTT: {vtt_file}")
            print(f"   Velikost: {os.path.getsize(vtt_file)} bytes")
            # Cleanup
            os.remove(vtt_file)
        else:
            print(f"❌ Soubor nenalezen")
            # Vypis všechny soubory v temp
            print(f"   Soubory v temp:")
            for f in os.listdir(temp_dir):
                if video_id in f:
                    print(f"     - {f}")
        
        print()
    except Exception as e:
        print(f"❌ Chyba: {e}")
        print()

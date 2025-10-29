#!/usr/bin/env python3
"""
YouTube Video Analyzer - PySide6 GUI
Profesionální rozhraní pro analýzu YouTube videí a vyhledávání prohlášení
"""

import sys
import os
import re
from datetime import timedelta
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                               QTextEdit, QProgressBar, QGroupBox, QSpinBox,
                               QCheckBox, QFileDialog, QMessageBox, QSplitter,
                               QTableWidget, QTableWidgetItem, QHeaderView)
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QFont, QDesktopServices, QColor
from PySide6.QtCore import QUrl

import yt_dlp
import whisper
from difflib import SequenceMatcher
import requests
from bs4 import BeautifulSoup
import json

class TranscriptWorker(QThread):
    """Worker thread pro stahování a přepisování videa"""
    progress = Signal(str)
    finished = Signal(list, str, str)  # transcript, channel, title
    error = Signal(str)
    
    def __init__(self, video_url, language, use_whisper=False):
        super().__init__()
        self.video_url = video_url
        self.language = language
        self.use_whisper = use_whisper
        
    def run(self):
        try:
            # Extrahuj video ID
            video_id = self.extract_video_id(self.video_url)
            if not video_id:
                self.error.emit("Nepodařilo se extrahovat video ID z URL")
                return
            
            self.video_id = video_id  # Ulož jako atribut pro další metody
            self.progress.emit(f"📹 Video ID: {video_id}")
            
            # Pokus o stažení existujících titulků
            if not self.use_whisper:
                # HLAVNÍ METODA: yt-dlp - stáhne soubor přímo (bez HTTP requestů)
                self.progress.emit("📥 Stahuji titulky (yt-dlp)...")
                transcript = self.download_subtitles_ytdlp()
                
                if transcript:
                    channel, video_title = self.get_video_title(self.video_url)
                    self.progress.emit(f"✅ Titulky staženy! ({len(transcript)} segmentů)")
                    self.finished.emit(transcript, channel, video_title)
                    return
                else:
                    self.progress.emit("⚠️ Titulky nejsou dostupné")
                    self.error.emit("Video nemá dostupné titulky (CS/EN).\n\nMůžeš zkusit:\n1. Zaškrtnout 'Vždy použít Whisper AI'\n2. Nebo najít jiné video s titulky")
                    return
            
            # Whisper AI - pouze pokud uživatel výslovně chce
            self.progress.emit("⚠️ POZOR: Whisper AI má špatné rozpoznávání!")
            self.progress.emit("📥 Stahuji audio z YouTube...")
            audio_file = self.download_audio()
            
            if not audio_file:
                self.error.emit("Nepodařilo se stáhnout audio")
                return
            
            self.progress.emit("🤖 Načítám Whisper model...")
            model = whisper.load_model("medium")
            
            self.progress.emit("🎤 Rozpoznávám řeč (může trvat dlouho)...")
            result = model.transcribe(audio_file, language=self.language, verbose=False)
            
            # Převeď na formát s timestamps
            transcript = []
            for segment in result["segments"]:
                transcript.append({
                    'start': segment['start'],
                    'end': segment['end'],
                    'text': segment['text'].strip()
                })
            
            # Smaž dočasný soubor
            try:
                os.remove(audio_file)
            except:
                pass
            
            channel, video_title = self.get_video_title(self.video_url)
            self.finished.emit(transcript, channel, video_title)
            
        except Exception as e:
            self.error.emit(f"Chyba: {str(e)}")
    
    def extract_video_id(self, url):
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
    
    def download_youtube_captions(self, video_id):
        """Stáhne titulky přímo z YouTube pomocí interní API"""
        try:
            # Získej info o videu pomocí yt-dlp (bez stahování)
            ydl_opts = {
                'skip_download': True,
                'quiet': True,
                'no_warnings': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'allsubtitles': True,  # Získej VŠECHNY dostupné titulky
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.progress.emit("📺 Získávám info o videu...")
                info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
                
                # Získej dostupné titulky
                subtitles = info.get('subtitles', {})
                automatic_captions = info.get('automatic_captions', {})
                
                # Zobraz dostupné jazyky
                all_langs = set(list(subtitles.keys()) + list(automatic_captions.keys()))
                if all_langs:
                    self.progress.emit(f"📋 Dostupné jazyky: {', '.join(sorted(all_langs))}")
                
                # Preferuj manuální titulky před automatickými
                all_captions = {}
                all_captions.update(automatic_captions)  # Nejprve auto
                all_captions.update(subtitles)  # Pak manuální (přepíše auto)
                
                if not all_captions:
                    self.progress.emit("⚠️ YouTube nemá žádné titulky")
                    return None
                
                # Priorita jazyků: požadovaný > angličtina > první dostupný
                selected_lang = None
                is_auto = False
                
                # 1. Zkus požadovaný jazyk v manuálních
                if self.language in subtitles:
                    selected_lang = self.language
                    is_auto = False
                    self.progress.emit(f"✅ Nalezeny MANUÁLNÍ titulky: {self.language}")
                # 2. Zkus požadovaný jazyk v automatických
                elif self.language in automatic_captions:
                    selected_lang = self.language
                    is_auto = True
                    self.progress.emit(f"✅ Nalezeny AUTO titulky: {self.language}")
                # 3. Zkus angličtinu v manuálních
                elif 'en' in subtitles:
                    selected_lang = 'en'
                    is_auto = False
                    self.progress.emit(f"✅ Nalezeny MANUÁLNÍ titulky: en (English)")
                # 4. Zkus angličtinu v automatických
                elif 'en' in automatic_captions:
                    selected_lang = 'en'
                    is_auto = True
                    self.progress.emit(f"✅ Nalezeny AUTO titulky: en (English)")
                # 5. Vezmi první dostupný manuální
                elif subtitles:
                    selected_lang = list(subtitles.keys())[0]
                    is_auto = False
                    self.progress.emit(f"✅ Nalezeny MANUÁLNÍ titulky: {selected_lang}")
                # 6. Vezmi první dostupný automatický
                else:
                    selected_lang = list(automatic_captions.keys())[0]
                    is_auto = True
                    self.progress.emit(f"✅ Nalezeny AUTO titulky: {selected_lang}")
                
                # Získej URL titulků ze správného zdroje
                caption_source = automatic_captions if is_auto else subtitles
                caption_formats = caption_source[selected_lang]
                
                # Preferuj SRT formát
                srt_url = None
                for fmt in caption_formats:
                    if fmt.get('ext') == 'srt':
                        srt_url = fmt.get('url')
                        break
                
                # Pokud není SRT, vezmi srv3 nebo první dostupný
                if not srt_url:
                    for fmt in caption_formats:
                        if fmt.get('ext') in ['srv3', 'srv2', 'srv1', 'vtt']:
                            srt_url = fmt.get('url')
                            break
                
                # Poslední pokus - vezmi úplně první
                if not srt_url and caption_formats:
                    srt_url = caption_formats[0].get('url')
                
                if not srt_url:
                    self.progress.emit("⚠️ Nepodařilo se najít URL titulků")
                    return None
                
                # Stáhni titulky s retry logikou
                self.progress.emit("📥 Stahuji titulky z YouTube...")
                
                import time
                for attempt in range(3):  # 3 pokusy
                    try:
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Accept-Language': 'en-US,en;q=0.9',
                        }
                        response = requests.get(srt_url, headers=headers, timeout=30)
                        
                        if response.status_code == 200:
                            break
                        elif response.status_code == 429:
                            if attempt < 2:
                                wait_time = (attempt + 1) * 2
                                self.progress.emit(f"⏳ Rate limit, čekám {wait_time}s...")
                                time.sleep(wait_time)
                                continue
                            else:
                                self.progress.emit(f"⚠️ Příliš mnoho požadavků (429)")
                                return None
                        else:
                            self.progress.emit(f"⚠️ Chyba: {response.status_code}")
                            return None
                    except Exception as e:
                        if attempt < 2:
                            self.progress.emit(f"⏳ Pokus {attempt + 1} selhal, zkouším znovu...")
                            time.sleep(2)
                        else:
                            raise e
                
                # Ulož do dočasného souboru
                import tempfile
                content = response.text
                
                # Detekuj a převeď formát
                if content.startswith('WEBVTT') or 'WEBVTT' in content[:100]:
                    self.progress.emit("🔄 Převádím VTT → SRT...")
                    content = self.convert_vtt_to_srt(content)
                elif '<?xml' in content[:100] or '<transcript' in content[:200]:
                    self.progress.emit("🔄 Převádím XML → SRT...")
                    content = self.convert_youtube_xml_to_srt(content)
                
                with tempfile.NamedTemporaryFile(mode='w', suffix='.srt', delete=False, encoding='utf-8') as f:
                    f.write(content)
                    temp_file = f.name
                
                # Parsuj
                transcript = self.parse_srt_file(temp_file)
                
                # Smaž dočasný soubor
                try:
                    os.remove(temp_file)
                except:
                    pass
                
                if transcript and len(transcript) > 0:
                    return transcript
                else:
                    self.progress.emit("⚠️ Parsování selhalo")
                    return None
                
        except Exception as e:
            self.progress.emit(f"⚠️ Chyba YouTube API: {str(e)}")
            return None
    
    def convert_youtube_xml_to_srt(self, xml_content):
        """Převede YouTube XML titulky na SRT"""
        try:
            from xml.etree import ElementTree as ET
            
            root = ET.fromstring(xml_content)
            srt_lines = []
            counter = 1
            
            for text_elem in root.findall('.//text'):
                start = float(text_elem.get('start', 0))
                duration = float(text_elem.get('dur', 0))
                end = start + duration
                text = text_elem.text or ''
                
                # Dekóduj HTML entity
                import html
                text = html.unescape(text)
                
                # Formátuj čas
                start_time = self.format_time_srt(start)
                end_time = self.format_time_srt(end)
                
                srt_lines.append(f"{counter}")
                srt_lines.append(f"{start_time} --> {end_time}")
                srt_lines.append(text)
                srt_lines.append("")
                counter += 1
            
            return '\n'.join(srt_lines)
        except Exception as e:
            self.progress.emit(f"⚠️ Chyba při převodu XML: {str(e)}")
            return ""
    
    def format_time_srt(self, seconds):
        """Formátuje sekundy na SRT čas"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        milliseconds = int((secs % 1) * 1000)
        secs = int(secs)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
    
    def convert_vtt_to_srt(self, vtt_content):
        """Převede VTT na SRT formát"""
        lines = vtt_content.split('\n')
        srt_lines = []
        counter = 1
        skip_header = True
        
        for i, line in enumerate(lines):
            # Přeskoč WEBVTT header
            if skip_header:
                if line.strip() == '':
                    skip_header = False
                continue
            
            # Převeď časové značky z . na ,
            if ' --> ' in line:
                srt_lines.append(str(counter))
                srt_lines.append(line.replace('.', ','))
                counter += 1
            elif line.strip() and not line.startswith('NOTE'):
                srt_lines.append(line)
        
        return '\n'.join(srt_lines)
    
    def download_from_downsub(self, video_id):
        """Stáhne titulky pomocí downsub.com API"""
        try:
            # Downsub.com používá YouTube URL
            youtube_url = f"https://www.youtube.com/watch?v={video_id}"
            
            self.progress.emit("🌐 Připojuji se k downsub.com...")
            
            # Vytvoř session s realistickými headers
            session = requests.Session()
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate, br',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': 'https://downsub.com',
                'Referer': 'https://downsub.com/',
            })
            
            # GET request nejprve pro získání session
            api_url = "https://downsub.com/"
            session.get(api_url)
            
            # POST request s URL videa
            self.progress.emit("📤 Odesílám požadavek...")
            data = {
                'url': youtube_url
            }
            response = session.post(api_url, data=data, allow_redirects=True)
            
            if response.status_code != 200:
                self.progress.emit(f"⚠️ Downsub vrátil chybu: {response.status_code}")
                return None
            
            self.progress.emit("📄 Parsování odpovědi...")
            
            # Parsuj HTML odpověď
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Najdi všechny download linky
            download_links = []
            
            # Hledej různé možné selektory
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                text = a_tag.get_text().strip().lower()
                
                # Hledej SRT download linky
                if '.srt' in href.lower() or 'download' in href.lower():
                    # Prioritizuj požadovaný jazyk
                    priority = 999
                    
                    if self.language.lower() in text or self.language.lower() in href.lower():
                        priority = 0
                    elif 'english' in text or 'en' in text or '.en.' in href:
                        priority = 1
                    elif 'auto' in text or 'generated' in text:
                        priority = 2
                    
                    download_links.append((priority, href, text))
            
            # Seřaď podle priority
            download_links.sort(key=lambda x: x[0])
            
            if not download_links:
                self.progress.emit("⚠️ Downsub nenalezl žádné titulky")
                return None
            
            # Vezmi první (nejlepší) link
            _, srt_url, lang_text = download_links[0]
            
            # Opravi URL pokud je relativní
            if srt_url.startswith('/'):
                srt_url = 'https://downsub.com' + srt_url
            elif not srt_url.startswith('http'):
                srt_url = 'https://downsub.com/' + srt_url
            
            self.progress.emit(f"📥 Stahuji titulky: {lang_text}")
            
            # Stáhni SRT soubor
            srt_response = session.get(srt_url, timeout=30)
            
            if srt_response.status_code != 200:
                self.progress.emit(f"⚠️ Nepodařilo se stáhnout SRT: {srt_response.status_code}")
                return None
            
            # Ulož do dočasného souboru a parsuj
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.srt', delete=False, encoding='utf-8') as f:
                f.write(srt_response.text)
                temp_file = f.name
            
            # Parsuj SRT
            transcript = self.parse_srt_file(temp_file)
            
            # Smaž dočasný soubor
            try:
                os.remove(temp_file)
            except:
                pass
            
            if transcript and len(transcript) > 0:
                self.progress.emit(f"✅ Načteno {len(transcript)} segmentů")
                return transcript
            else:
                return None
            
        except requests.exceptions.RequestException as e:
            self.progress.emit(f"⚠️ Síťová chyba: {str(e)}")
            return None
        except Exception as e:
            self.progress.emit(f"⚠️ Chyba při downsub.com: {str(e)}")
            return None
    
    def download_subtitles_ytdlp(self):
        try:
            import tempfile
            temp_dir = tempfile.gettempdir()
            for lang in ['en', 'cs']:
                try:
                    self.progress.emit(f' Stahuji: {lang}...')
                    ydl_opts = {
                        'skip_download': True,
                        'writesubtitles': True,
                        'writeautomaticsub': True,
                        'subtitleslangs': [lang],
                        'subtitlesformat': 'srt',
                        'outtmpl': temp_dir + f'/subs_{self.video_id}',
                        'quiet': True,
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([self.video_url])
                    srt_file = temp_dir + f'/subs_{self.video_id}.{lang}.srt'
                    vtt_file = temp_dir + f'/subs_{self.video_id}.{lang}.vtt'
                    subtitle_file = None
                    if os.path.exists(srt_file):
                        subtitle_file = srt_file
                    elif os.path.exists(vtt_file):
                        subtitle_file = vtt_file
                    if subtitle_file:
                        self.progress.emit(f' Staženo: {lang}')
                        with open(subtitle_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        if subtitle_file.endswith('.vtt'):
                            content = self.convert_vtt_to_srt(content)
                            srt_file = subtitle_file.replace('.vtt', '.srt')
                            with open(srt_file, 'w', encoding='utf-8') as f:
                                f.write(content)
                            subtitle_file = srt_file
                        transcript = self.parse_srt_file(subtitle_file)
                        for f in [srt_file, vtt_file]:
                            try:
                                if os.path.exists(f):
                                    os.remove(f)
                            except:
                                pass
                        if transcript:
                            self.progress.emit(f' {len(transcript)} segmentů')
                            return transcript
                except Exception as e:
                    if '429' not in str(e):
                        self.progress.emit(f' {lang}: {str(e)[:40]}')
                    continue
            return None
        except Exception as e:
            self.progress.emit(f' {str(e)}')
            return None

    def parse_srt_file(self, filename):
        """Parsuje SRT soubor"""
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        segments = []
        blocks = content.strip().split('\n\n')
        
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                try:
                    # Parse časové značky
                    time_line = lines[1]
                    times = time_line.split(' --> ')
                    if len(times) == 2:
                        start_seconds = self.parse_srt_time(times[0])
                        end_seconds = self.parse_srt_time(times[1])
                        text = '\n'.join(lines[2:])
                        
                        segments.append({
                            'start': start_seconds,
                            'end': end_seconds,
                            'text': text
                        })
                except:
                    continue
        
        return segments
    
    def parse_srt_time(self, time_str):
        """Převede SRT časový formát na sekundy"""
        time_str = time_str.strip().replace(',', '.')
        parts = time_str.split(':')
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
        return hours * 3600 + minutes * 60 + seconds
    
    def download_audio(self):
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': 'temp_audio.%(ext)s',
            'quiet': True,
            'no_warnings': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.extract_info(self.video_url, download=True)
            
            for ext in ['.webm', '.m4a', '.opus', '.mp3', '.ogg']:
                test_file = f'temp_audio{ext}'
                if os.path.exists(test_file):
                    return test_file
        except:
            pass
        return None
    
    def get_video_title(self, url):
        """Vrátí (channel, title) videa"""
        try:
            ydl_opts = {'quiet': True, 'no_warnings': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                title = info.get('title', 'video')
                channel = info.get('channel', info.get('uploader', 'Unknown'))
                # Očisti názvy
                clean_title = re.sub(r'[<>:"/\\|?*]', '', title)
                clean_channel = re.sub(r'[<>:"/\\|?*]', '_', channel)
                return clean_channel, clean_title
        except:
            return "Unknown", "video"

class VideoAnalyzerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.transcript = []
        self.video_title = ""
        self.video_channel = ""  # Nový atribut
        self.video_url = ""
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("SLoJ youtube analyzer")
        self.setGeometry(100, 100, 1400, 820)
        
        # Hlavní widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # === SEKCE 1: URL a načítání ===
        url_group = QGroupBox("📹 YouTube Video")
        url_layout = QVBoxLayout()
        
        url_input_layout = QHBoxLayout()
        url_input_layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://www.youtube.com/watch?v=...")
        url_input_layout.addWidget(self.url_input)
        url_layout.addLayout(url_input_layout)
        
        options_layout = QHBoxLayout()
        options_layout.addWidget(QLabel("Jazyk:"))
        self.language_input = QLineEdit("cs")
        self.language_input.setMaximumWidth(50)
        options_layout.addWidget(self.language_input)
        
        self.force_whisper_check = QCheckBox("Vždy použít Whisper AI (NEDOPORUČENO - špatné rozpoznání)")
        self.force_whisper_check.setStyleSheet("QCheckBox { color: red; }")
        options_layout.addWidget(self.force_whisper_check)
        options_layout.addStretch()
        
        self.load_srt_btn = QPushButton("� Načíst SRT")
        self.load_srt_btn.setStyleSheet("QPushButton { background-color: #FF9800; color: white; padding: 10px; font-weight: bold; }")
        self.load_srt_btn.setToolTip("Načti existující SRT soubor místo stahování z YouTube")
        self.load_srt_btn.clicked.connect(self.load_srt_file)
        options_layout.addWidget(self.load_srt_btn)
        
        self.load_btn = QPushButton("🚀 Načíst z YouTube")
        self.load_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 10px; font-weight: bold; }")
        self.load_btn.clicked.connect(self.load_video)
        options_layout.addWidget(self.load_btn)
        
        url_layout.addLayout(options_layout)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        url_layout.addWidget(self.progress_bar)
        
        self.status_text = QTextEdit()
        self.status_text.setMaximumHeight(100)
        self.status_text.setReadOnly(True)
        url_layout.addWidget(self.status_text)
        
        url_group.setLayout(url_layout)
        layout.addWidget(url_group)
        
        # === SEKCE 2: Vyhledávání ===
        search_group = QGroupBox("🔍 Vyhledávání výrazů")
        search_layout = QVBoxLayout()
        
        search_input_layout = QHBoxLayout()
        search_input_layout.addWidget(QLabel("Hledaný výraz:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Zadej slovo nebo frázi (pro více výrazů odděl čárkou)")
        self.search_input.returnPressed.connect(self.search)
        search_input_layout.addWidget(self.search_input)
        search_layout.addLayout(search_input_layout)
        
        options2_layout = QHBoxLayout()
        options2_layout.addWidget(QLabel("Shoda (%):"))
        self.similarity_spin = QSpinBox()
        self.similarity_spin.setRange(50, 100)
        self.similarity_spin.setValue(80)
        self.similarity_spin.setSuffix("%")
        self.similarity_spin.setToolTip("Minimální procentuální shoda pro fuzzy vyhledávání")
        options2_layout.addWidget(self.similarity_spin)
        
        self.case_sensitive_check = QCheckBox("Rozlišovat velká/malá písmena")
        options2_layout.addWidget(self.case_sensitive_check)
        
        self.match_all_check = QCheckBox("Hledat všechny výrazy současně")
        self.match_all_check.setToolTip("Pokud je zaškrtnuto, segment musí obsahovat všechny výrazy")
        options2_layout.addWidget(self.match_all_check)
        
        options2_layout.addStretch()
        
        self.search_btn = QPushButton("🔎 Hledat")
        self.search_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; padding: 10px; font-weight: bold; }")
        self.search_btn.clicked.connect(self.search)
        options2_layout.addWidget(self.search_btn)
        
        self.clear_btn = QPushButton("🗑️ Vymazat")
        self.clear_btn.clicked.connect(self.clear_results)
        options2_layout.addWidget(self.clear_btn)
        
        search_layout.addLayout(options2_layout)
        search_group.setLayout(search_layout)
        layout.addWidget(search_group)
        
        # === SEKCE 3: Výsledky ===
        results_group = QGroupBox("📊 Výsledky vyhledávání")
        results_layout = QVBoxLayout()
        
        self.results_label = QLabel("Žádné výsledky")
        results_layout.addWidget(self.results_label)
        
        # Tabulka výsledků
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(4)
        self.results_table.setHorizontalHeaderLabels(["#", "Čas", "Text", "Akce"])
        self.results_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setSelectionBehavior(QTableWidget.SelectRows)
        results_layout.addWidget(self.results_table)
        
        # Tlačítka pro export
        export_layout = QHBoxLayout()
        export_layout.addStretch()
        
        self.save_full_srt_btn = QPushButton("💾 Uložit celé titulky (SRT)")
        self.save_full_srt_btn.clicked.connect(self.save_full_subtitles)
        self.save_full_srt_btn.setToolTip("Uloží kompletní stažené titulky jako SRT soubor")
        export_layout.addWidget(self.save_full_srt_btn)
        
        self.export_txt_btn = QPushButton("💾 Exportovat výsledky (TXT)")
        self.export_txt_btn.clicked.connect(self.export_txt)
        self.export_txt_btn.setToolTip("Exportuje pouze nalezené výsledky vyhledávání")
        export_layout.addWidget(self.export_txt_btn)
        
        self.export_srt_btn = QPushButton("💾 Exportovat výsledky (SRT)")
        self.export_srt_btn.clicked.connect(self.export_srt)
        self.export_srt_btn.setToolTip("Exportuje pouze nalezené výsledky jako SRT")
        export_layout.addWidget(self.export_srt_btn)
        
        results_layout.addLayout(export_layout)
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)
        
        # Status bar
        self.statusBar().showMessage("Připraveno")
    
    def log(self, message):
        """Přidá zprávu do logu"""
        self.status_text.append(message)
        self.status_text.verticalScrollBar().setValue(
            self.status_text.verticalScrollBar().maximum()
        )
    
    def load_srt_file(self):
        """Načte SRT soubor přímo ze souboru"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Otevřít SRT soubor", 
            "",
            "SRT Files (*.srt);;All Files (*.*)"
        )
        
        if not filename:
            return
        
        try:
            self.log(f"📂 Načítám SRT soubor: {filename}")
            transcript = self.parse_srt_file(filename)
            
            self.transcript = transcript
            self.video_title = os.path.splitext(os.path.basename(filename))[0]
            self.video_url = ""  # Není z YouTube
            
            self.log(f"✅ SRT načten! Celkem segmentů: {len(transcript)}")
            self.statusBar().showMessage(f"Načteno: {self.video_title} ({len(transcript)} segmentů)")
            self.search_btn.setEnabled(True)
            
            QMessageBox.information(self, "Hotovo", 
                                   f"SRT úspěšně načten!\n\nSegmentů: {len(transcript)}")
        except Exception as e:
            QMessageBox.critical(self, "Chyba", f"Nepodařilo se načíst SRT:\n{str(e)}")
            self.log(f"❌ Chyba při načítání SRT: {str(e)}")
    
    def parse_srt_file(self, filename):
        """Parsuje SRT soubor a vrátí seznam segmentů"""
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        segments = []
        blocks = content.strip().split('\n\n')
        
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                # Parse časové značky
                time_line = lines[1]
                times = time_line.split(' --> ')
                if len(times) == 2:
                    start_seconds = self.parse_srt_time(times[0])
                    end_seconds = self.parse_srt_time(times[1])
                    text = '\n'.join(lines[2:])
                    
                    segments.append({
                        'start': start_seconds,
                        'end': end_seconds,
                        'text': text
                    })
        
        return segments
    
    def parse_srt_time(self, time_str):
        """Převede SRT časový formát (HH:MM:SS,mmm) na sekundy"""
        time_str = time_str.strip().replace(',', '.')
        parts = time_str.split(':')
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
        return hours * 3600 + minutes * 60 + seconds
    
    def load_video(self):
        """Načte video a vytvoří přepis"""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Chyba", "Zadej URL YouTube videa!")
            return
        
        self.video_url = url
        language = self.language_input.text().strip() or "cs"
        use_whisper = self.force_whisper_check.isChecked()
        
        self.log(f"▶️ Spouštím načítání: {url}")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.load_btn.setEnabled(False)
        self.search_btn.setEnabled(False)
        
        # Spusť worker thread
        self.worker = TranscriptWorker(url, language, use_whisper)
        self.worker.progress.connect(self.log)
        self.worker.finished.connect(self.on_transcript_loaded)
        self.worker.error.connect(self.on_error)
        self.worker.start()
    
    def on_transcript_loaded(self, transcript, channel, video_title):
        """Callback po načtení přepisu"""
        self.transcript = transcript
        self.video_channel = channel
        self.video_title = video_title
        
        self.progress_bar.setVisible(False)
        self.load_btn.setEnabled(True)
        self.search_btn.setEnabled(True)
        
        self.log(f"✅ Přepis načten! Celkem segmentů: {len(transcript)}")
        self.log(f"� Kanál: {channel}")
        self.log(f"�📄 Název videa: {video_title}")
        self.statusBar().showMessage(f"Načteno: {channel} - {video_title} ({len(transcript)} segmentů)")
        
        QMessageBox.information(self, "Hotovo", 
                               f"Přepis úspěšně načten!\n\nKanál: {channel}\nNázev: {video_title}\nSegmentů: {len(transcript)}")
    
    def on_error(self, error_msg):
        """Callback při chybě"""
        self.progress_bar.setVisible(False)
        self.load_btn.setEnabled(True)
        self.search_btn.setEnabled(True)
        
        self.log(f"❌ CHYBA: {error_msg}")
        QMessageBox.critical(self, "Chyba", error_msg)
    
    def search(self):
        """Vyhledá výrazy v přepisu"""
        if not self.transcript:
            QMessageBox.warning(self, "Chyba", "Nejprve načti video!")
            return
        
        search_text = self.search_input.text().strip()
        if not search_text:
            QMessageBox.warning(self, "Chyba", "Zadej hledaný výraz!")
            return
        
        # Rozdělení na více výrazů (oddělené čárkou)
        search_terms = [term.strip() for term in search_text.split(',') if term.strip()]
        
        similarity_threshold = self.similarity_spin.value() / 100.0
        case_sensitive = self.case_sensitive_check.isChecked()
        match_all = self.match_all_check.isChecked()
        
        self.log(f"🔍 Vyhledávám: {', '.join(search_terms)} (shoda >= {int(similarity_threshold*100)}%)")
        
        results = []
        
        for segment in self.transcript:
            text = segment['text']
            search_text_comp = text if case_sensitive else text.lower()
            
            matches = []
            for term in search_terms:
                term_comp = term if case_sensitive else term.lower()
                
                # Přesná shoda
                if term_comp in search_text_comp:
                    matches.append(term)
                    continue
                
                # Fuzzy matching
                similarity = SequenceMatcher(None, term_comp, search_text_comp).ratio()
                if similarity >= similarity_threshold:
                    matches.append(term)
            
            # Kontrola podmínky match_all
            if match_all:
                if len(matches) == len(search_terms):
                    results.append(segment)
            else:
                if matches:
                    results.append(segment)
        
        self.display_results(results, search_terms)
    
    def display_results(self, results, search_terms):
        """Zobrazí výsledky v tabulce"""
        self.results_table.setRowCount(0)
        
        if not results:
            self.results_label.setText("❌ Žádné výsledky nenalezeny")
            self.log("❌ Žádné výsledky")
            return
        
        self.results_label.setText(f"✅ Nalezeno {len(results)} výskytů pro: {', '.join(search_terms)}")
        self.log(f"✅ Nalezeno {len(results)} výskytů")
        
        for i, segment in enumerate(results):
            row = self.results_table.rowCount()
            self.results_table.insertRow(row)
            
            # Číslo
            self.results_table.setItem(row, 0, QTableWidgetItem(str(i + 1)))
            
            # Čas
            timestamp = self.format_timestamp(segment['start'])
            time_item = QTableWidgetItem(timestamp)
            self.results_table.setItem(row, 1, time_item)
            
            # Text
            text_item = QTableWidgetItem(segment['text'])
            self.results_table.setItem(row, 2, text_item)
            
            # Tlačítko pro otevření v YouTube
            btn = QPushButton("▶️ Otevřít")
            timestamp_seconds = int(segment['start'])
            youtube_link = self.create_youtube_link_with_timestamp(timestamp_seconds)
            btn.clicked.connect(lambda checked, url=youtube_link: QDesktopServices.openUrl(QUrl(url)))
            self.results_table.setCellWidget(row, 3, btn)
        
        self.results_table.resizeColumnsToContents()
        self.statusBar().showMessage(f"Nalezeno {len(results)} výskytů")
    
    def format_timestamp(self, seconds):
        """Formátuje timestamp"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"
    
    def create_youtube_link_with_timestamp(self, timestamp_seconds):
        """Vytvoří správný YouTube link s časovou značkou"""
        import re
        
        # Zajisti že timestamp je integer
        timestamp_seconds = int(timestamp_seconds)
        
        # Odebereme všechny existující časové značky z URL
        clean_url = re.sub(r'[&?]t=\d+[s]?', '', self.video_url)
        
        # Zjistíme jestli URL má už nějaké parametry
        if '?' in clean_url:
            # URL už má parametry, přidej časovou značku jako další parametr
            youtube_link = f"{clean_url}&t={timestamp_seconds}s"
        else:
            # URL nemá parametry, přidej časovou značku jako první parametr
            youtube_link = f"{clean_url}?t={timestamp_seconds}s"
        
        return youtube_link
    
    def format_time_srt(self, seconds):
        """Formátuje čas pro SRT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        milliseconds = int((secs % 1) * 1000)
        secs = int(secs)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
    
    def clear_results(self):
        """Vymaže výsledky"""
        self.results_table.setRowCount(0)
        self.results_label.setText("Žádné výsledky")
        self.search_input.clear()
        self.log("🗑️ Výsledky vymazány")
    
    def export_txt(self):
        """Exportuje výsledky do TXT"""
        if self.results_table.rowCount() == 0:
            QMessageBox.warning(self, "Chyba", "Žádné výsledky k exportu!")
            return
        
        # Vytvoř složku: Kanál/Video_název
        import re
        safe_channel = re.sub(r'[<>:"/\\|?*]', '_', self.video_channel)[:50]
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', self.video_title)[:100]
        
        video_folder = os.path.join(os.getcwd(), safe_channel, safe_title)
        os.makedirs(video_folder, exist_ok=True)
        
        default_path = os.path.join(video_folder, f"{safe_title}_vysledky.txt")
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Uložit výsledky", 
            default_path,
            "Text Files (*.txt)"
        )
        
        if not filename:
            return
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"Výsledky vyhledávání\n")
                f.write(f"Video: {self.video_title}\n")
                f.write(f"Kanál: {self.video_channel}\n")
                f.write(f"URL: {self.video_url}\n")
                f.write(f"Hledaný výraz: {self.search_input.text()}\n")
                f.write(f"Nalezeno výskytů: {self.results_table.rowCount()}\n")
                f.write("="*70 + "\n\n")
                
                for row in range(self.results_table.rowCount()):
                    num = self.results_table.item(row, 0).text()
                    time = self.results_table.item(row, 1).text()
                    text = self.results_table.item(row, 2).text()
                    
                    # Získej timestamp pro URL
                    time_parts = time.split(':')
                    if len(time_parts) == 2:
                        timestamp_sec = int(time_parts[0]) * 60 + int(time_parts[1])
                    else:
                        timestamp_sec = int(time_parts[0]) * 3600 + int(time_parts[1]) * 60 + int(time_parts[2])
                    
                    youtube_link = self.create_youtube_link_with_timestamp(timestamp_sec)
                    
                    f.write(f"{num}. [{time}]\n")
                    f.write(f"   Text: {text}\n")
                    f.write(f"   Link: {youtube_link}\n\n")
            
            self.log(f"💾 Exportováno do: {filename}")
            self.log(f"📁 Složka: {safe_channel}/{safe_title}")
            QMessageBox.information(self, "Hotovo", f"Výsledky exportovány do:\n{filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "Chyba", f"Nepodařilo se uložit soubor:\n{str(e)}")
    
    def export_srt(self):
        """Exportuje výsledky jako SRT titulky"""
        if self.results_table.rowCount() == 0:
            QMessageBox.warning(self, "Chyba", "Žádné výsledky k exportu!")
            return
        
        # Vytvoř složku: Kanál/Video_název
        import re
        safe_channel = re.sub(r'[<>:"/\\|?*]', '_', self.video_channel)[:50]
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', self.video_title)[:100]
        
        video_folder = os.path.join(os.getcwd(), safe_channel, safe_title)
        os.makedirs(video_folder, exist_ok=True)
        
        default_path = os.path.join(video_folder, f"{safe_title}_vysledky.srt")
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Uložit SRT titulky", 
            default_path,
            "SRT Files (*.srt)"
        )
        
        if not filename:
            return
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for row in range(self.results_table.rowCount()):
                    text = self.results_table.item(row, 2).text()
                    
                    # Najdi původní segment pro získání start/end času
                    for segment in self.transcript:
                        if segment['text'] == text:
                            start = self.format_time_srt(segment['start'])
                            end = self.format_time_srt(segment['end'])
                            
                            f.write(f"{row + 1}\n")
                            f.write(f"{start} --> {end}\n")
                            f.write(f"{text}\n\n")
                            break
            
            self.log(f"💾 SRT exportováno do: {filename}")
            self.log(f"📁 Složka: {safe_channel}/{safe_title}")
            QMessageBox.information(self, "Hotovo", f"SRT titulky exportovány do:\n{filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "Chyba", f"Nepodařilo se uložit soubor:\n{str(e)}")
    
    def save_full_subtitles(self):
        """Uloží kompletní stažené titulky jako SRT"""
        if not self.transcript:
            QMessageBox.warning(self, "Chyba", "Nejsou načteny žádné titulky!")
            return
        
        # Vytvoř strukturu: Kanál/Video_název
        import re
        safe_channel = re.sub(r'[<>:"/\\|?*]', '_', self.video_channel)[:50]
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', self.video_title)[:100]
        
        video_folder = os.path.join(os.getcwd(), safe_channel, safe_title)
        os.makedirs(video_folder, exist_ok=True)
        
        default_path = os.path.join(video_folder, f"{safe_title}_full.srt")
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Uložit kompletní titulky", 
            default_path,
            "SRT Files (*.srt)"
        )
        
        if not filename:
            return
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for idx, segment in enumerate(self.transcript, 1):
                    start = self.format_time_srt(segment['start'])
                    end = self.format_time_srt(segment['end'])
                    text = segment['text']
                    
                    f.write(f"{idx}\n")
                    f.write(f"{start} --> {end}\n")
                    f.write(f"{text}\n\n")
            
            self.log(f"💾 Celé titulky uloženy do: {filename}")
            self.log(f"📁 Složka: {safe_channel}/{safe_title}")
            QMessageBox.information(self, "Hotovo", 
                f"Kompletní titulky uloženy ({len(self.transcript)} segmentů):\n{filename}\n\nSložka:\n{video_folder}")
            
        except Exception as e:
            QMessageBox.critical(self, "Chyba", f"Nepodařilo se uložit soubor:\n{str(e)}")

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Moderní vzhled
    
    window = VideoAnalyzerGUI()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

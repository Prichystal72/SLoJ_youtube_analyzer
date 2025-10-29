#!/usr/bin/env python3
"""
Build script pro vytvoření Windows executable
"""
import os
import subprocess
import sys
import shutil

print("=" * 60)
print("🏗️ SLoJ YouTube Analyzer - Windows Build")
print("=" * 60)

# Kontrola PyInstaller
try:
    import PyInstaller
    print("✅ PyInstaller nalezen")
except ImportError:
    print("❌ PyInstaller není nainstalován")
    print("Instaluji PyInstaller...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    print("✅ PyInstaller nainstalován")

# Smaž předchozí build
if os.path.exists("dist"):
    print("🗑️ Mažu předchozí build...")
    shutil.rmtree("dist")

if os.path.exists("build"):
    shutil.rmtree("build")

print("\n🔨 Builduju Windows executable...")

# PyInstaller command
cmd = [
    "pyinstaller",
    "--onefile",                    # Jeden soubor
    "--windowed",                   # Bez konzole (GUI app)
    "--name=SLoJ-YouTube-Analyzer", # Název exe
    "--icon=icon.ico",              # Ikona (pokud existuje)
    "--add-data=requirements.txt;.", # Přidej requirements
    "--hidden-import=whisper",      # Hidden imports
    "--hidden-import=yt_dlp", 
    "--hidden-import=PySide6",
    "--hidden-import=youtube_transcript_api",
    "--hidden-import=moviepy",
    "--hidden-import=requests",
    "--hidden-import=bs4",
    "--collect-all=torch",          # Torch data
    "--collect-all=whisper",        # Whisper data
    "video_analyzer_gui.py"         # Hlavní soubor
]

# Spusť build
try:
    subprocess.check_call(cmd)
    print("\n✅ Build dokončen!")
    
    # Vytvoř distribution složku
    dist_folder = "SLoJ-YouTube-Analyzer-Windows"
    if os.path.exists(dist_folder):
        shutil.rmtree(dist_folder)
    
    os.makedirs(dist_folder)
    
    # Zkopíruj executable
    exe_source = os.path.join("dist", "SLoJ-YouTube-Analyzer.exe")
    exe_dest = os.path.join(dist_folder, "SLoJ-YouTube-Analyzer.exe")
    shutil.copy2(exe_source, exe_dest)
    
    # Zkopíruj README a další soubory
    shutil.copy2("README.md", dist_folder)
    if os.path.exists("requirements.txt"):
        shutil.copy2("requirements.txt", dist_folder)
    
    # Vytvoř batch soubor pro spuštění
    batch_content = """@echo off
echo Starting SLoJ YouTube Analyzer...
SLoJ-YouTube-Analyzer.exe
pause
"""
    with open(os.path.join(dist_folder, "start.bat"), "w") as f:
        f.write(batch_content)
    
    # Vytvoř ZIP
    print("📦 Vytvářím ZIP archiv...")
    shutil.make_archive("SLoJ-YouTube-Analyzer-Windows", "zip", ".", dist_folder)
    
    print(f"\n🎉 HOTOVO!")
    print(f"📁 Složka: {dist_folder}/")
    print(f"📦 ZIP: SLoJ-YouTube-Analyzer-Windows.zip")
    print(f"💾 Velikost exe: {os.path.getsize(exe_dest) // (1024*1024)} MB")
    
except subprocess.CalledProcessError as e:
    print(f"\n❌ Build selhal: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ Windows executable je připraven!")
print("💡 Zkopíruj ZIP soubor kolegům")
print("=" * 60)
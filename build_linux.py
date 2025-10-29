#!/usr/bin/env python3
"""
Build script pro vytvoření Linux executable
"""
import os
import subprocess
import sys
import shutil

print("=" * 60)
print("🏗️ SLoJ YouTube Analyzer - Linux Build")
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

print("\n🔨 Builduju Linux executable...")

# PyInstaller command
cmd = [
    "pyinstaller",
    "--onefile",                    # Jeden soubor
    "--name=SLoJ-YouTube-Analyzer", # Název binárky
    "--add-data=requirements.txt:.", # Přidej requirements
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
    dist_folder = "SLoJ-YouTube-Analyzer-Linux"
    if os.path.exists(dist_folder):
        shutil.rmtree(dist_folder)
    
    os.makedirs(dist_folder)
    
    # Zkopíruj executable
    exe_source = os.path.join("dist", "SLoJ-YouTube-Analyzer")
    exe_dest = os.path.join(dist_folder, "SLoJ-YouTube-Analyzer")
    shutil.copy2(exe_source, exe_dest)
    
    # Nastavit executable permissions
    os.chmod(exe_dest, 0o755)
    
    # Zkopíruj README a další soubory
    shutil.copy2("README.md", dist_folder)
    if os.path.exists("requirements.txt"):
        shutil.copy2("requirements.txt", dist_folder)
    
    # Vytvoř shell script pro spuštění
    shell_content = """#!/bin/bash
echo "Starting SLoJ YouTube Analyzer..."
./SLoJ-YouTube-Analyzer
read -p "Press Enter to continue..."
"""
    script_path = os.path.join(dist_folder, "start.sh")
    with open(script_path, "w") as f:
        f.write(shell_content)
    os.chmod(script_path, 0o755)
    
    # Vytvoř TAR.GZ
    print("📦 Vytvářím TAR.GZ archiv...")
    subprocess.check_call([
        "tar", "-czf", 
        "SLoJ-YouTube-Analyzer-Linux.tar.gz",
        dist_folder
    ])
    
    print(f"\n🎉 HOTOVO!")
    print(f"📁 Složka: {dist_folder}/")
    print(f"📦 TAR.GZ: SLoJ-YouTube-Analyzer-Linux.tar.gz")
    print(f"💾 Velikost binary: {os.path.getsize(exe_dest) // (1024*1024)} MB")
    
except subprocess.CalledProcessError as e:
    print(f"\n❌ Build selhal: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ Linux executable je připraven!")
print("💡 Zkopíruj TAR.GZ soubor kolegům")
print("=" * 60)
#!/bin/bash
"""
Automatický WSL Linux Build Script
Tento script se spustí po restartu Windows v WSL
"""

echo "🏗️ SLoJ YouTube Analyzer - Linux Build via WSL"
echo "=" * 60

# Přepni do správné složky
cd "/mnt/c/Users/prich/Documents/ept_programky/SLoJ youtube analyzer/"

# Aktualizuj systém
sudo apt update
sudo apt install -y python3 python3-pip python3-venv

# Vytvoř venv (pokud neexistuje)
if [ ! -d "linux_venv" ]; then
    python3 -m venv linux_venv
fi

# Aktivuj venv
source linux_venv/bin/activate

# Nainstaluj závislosti
echo "📦 Instaluji závislosti..."
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

echo "🔨 Spouštím Linux build..."
python3 build_linux.py

echo "✅ Linux build dokončen!"
echo "📁 Zkontrolujte složku SLoJ-YouTube-Analyzer-Linux/"
echo "📦 A soubor SLoJ-YouTube-Analyzer-Linux.tar.gz"
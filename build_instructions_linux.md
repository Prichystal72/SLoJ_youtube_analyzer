# Linux Build Instrukce

## Možnost 1: Po restartu Windows s WSL

Po restartu Windows (kvůli WSL) spusťte:

```bash
# Otevřete PowerShell jako administrátor a spusťte:
wsl

# V WSL terminálu:
cd /mnt/c/Users/prich/Documents/ept_programky/SLoJ\ youtube\ analyzer/
python3 build_linux.py
```

## Možnost 2: Na Linux stroji

1. Zkopírujte celou složku projektu na Linux stroj
2. Nainstalujte závislosti:

```bash
# Ubuntu/Debian:
sudo apt update
sudo apt install python3 python3-pip python3-venv

# Vytvořte virtuální prostředí
python3 -m venv venv
source venv/bin/activate

# Nainstalujte závislosti
pip install -r requirements.txt
pip install pyinstaller
```

3. Spusťte build:
```bash
python3 build_linux.py
```

## Možnost 3: Docker (pokud nainstalujete Docker)

Vytvořte Dockerfile a buildněte v kontejneru.

## Výstup

Build vytvoří:
- `SLoJ-YouTube-Analyzer-Linux/` - složka s executable
- `SLoJ-YouTube-Analyzer-Linux.tar.gz` - archiv k distribuci

Executable bude mít přibližně stejnou velikost jako Windows verze (~340 MB).
#!/usr/bin/env python3
"""
Universal build script - builduje pro OBĚ platformy
"""
import platform
import subprocess
import sys

print("=" * 60)
print("🏗️ SLoJ YouTube Analyzer - Universal Builder")
print("=" * 60)
print(f"🖥️ Aktuální systém: {platform.system()}")
print("🎯 Builduji pro: Windows + Linux")
print("=" * 60)

# Build Windows verze
print("\n🪟 Spouštím Windows build...")
try:
    subprocess.check_call([sys.executable, "build_windows.py"])
    print("✅ Windows build dokončen!")
except subprocess.CalledProcessError as e:
    print(f"❌ Windows build selhal: {e}")

# Build Linux verze
print("\n🐧 Spouštím Linux build...")
try:
    subprocess.check_call([sys.executable, "build_linux.py"])
    print("✅ Linux build dokončen!")
except subprocess.CalledProcessError as e:
    print(f"❌ Linux build selhal: {e}")

print("\n" + "=" * 60)
print("🎉 Všechny buildy dokončeny!")
print("📦 Výstup:")
print("   - SLoJ-YouTube-Analyzer-Windows.zip")
print("   - SLoJ-YouTube-Analyzer-Linux.tar.gz")
print("=" * 60)
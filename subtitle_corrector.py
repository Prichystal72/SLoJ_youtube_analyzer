#!/usr/bin/env python3
"""
Korektor českých titulků z Whisper
Automaticky opraví časté chyby, překlepy a vylepší gramatiku
"""

import re
import os
import sys

# Slovník často chybějících/špatně rozpoznaných slov
COMMON_CORRECTIONS = {
    # Časté překlepy z Whisper
    "naušký": "naučili",
    "naučený": "naučeni", 
    "zucáme": "soudíme",
    "berešťávu": "bereš távu",
    "balamutí": "balamutí",
    "hlížení": "sledování",
    "korekzice": "korekce",
    "rektifiká": "rektifikace",
    "terrolit": "teodolit",
    "terorolit": "teodolit",
    "terrolit": "teodolit",
    "hranol": "hranol",
    "metru": "metrů",
    "centimetru": "centimetrů",
    "kilometry": "kilometrů",
    "změřil": "změřil",
    "zaměřil": "zaměřil",
    "zaměřoval": "zaměřoval",
    "zaměření": "zaměření",
    "měření": "měření",
    "souřadnic": "souřadnic",
    "souřadnicz": "souřadnic",
    "vzdálenost": "vzdálenost",
    "precizní": "precizní",
    "precizně": "precizně",
    "kompletní": "kompletní",
    "definitný": "definitivní",
    "definitivní": "definitivní",
    "optický": "optické",
    "digitálů": "digitálních",
    "analogů": "analogových",
    "přesnější": "přesnější",
    "stoprocentní": "stoprocentní",
    "sofistikovaněji": "sofistikovaněji",
    "refrakci": "refrakce",
    "refrakce": "refrakce",
    "refrakcia": "refrakce",
    "orientační": "orientační",
    "tolerančí": "toleranční",
    "toleranční": "toleranční",
    "perspektiva": "perspektiva",
    "obdélní": "obdélník",
    "obdélník": "obdélník",
    "predikce": "predikce",
    "predikci": "predikce",
    "souladu": "souhlasu",
    "prostěch": "prospěch",
    "jednoznačně": "jednoznačně",
    "dokázat": "dokázat",
    "nevzdělance": "nevzdělanců",
    "komukoliv": "komukoliv",
    "zopakuje": "zopakuje",
    "nasazení": "nasazení",
    "úspěšném": "úspěšném",
    "zakončení": "zakončení",
    "lidskosti": "lidskosti",
    "tolerance": "tolerance",
    "názore": "názorech",
    "společnou": "společnou",
    "správný": "správném",
    "všere": "směru",
    "záznamy": "záznamy",
    "expedice": "expedice",
    "závěrečních": "závěrečných",
    "výkoncích": "titulcích",
    
    # Technické termíny
    "totální stanici": "totální stanice",
    "totální stanice": "totální stanice", 
    "teodolit": "teodolit",
    "teodolitu": "teodolitu",
    "okluár": "okulár",
    "okluárem": "okulárem",
    "nonius": "nonius",
    "rektifikace": "rektifikace",
    "rektifikaci": "rektifikaci",
    "rektifikovaný": "rektifikovaný",
    "vodorovinu": "vodorovinu",
    "vodorovně": "vodorovně",
    "vertikálním": "vertikálním",
    "horizontálním": "horizontálním",
    "zaměřovací": "zaměřovací",
    "zamětřil": "zaměřil",
    "vystřil": "vystřelil",
    "AutoCAD": "AutoCAD",
    "AutoCADu": "AutoCAD-u",
    
    # Místa a jména
    "O2": "O2",
    "Petr": "Petr",
    "Roman": "Roman",
    "Romana": "Roman",
    "QR kódem": "QR kódem",
    "QR kodem": "QR kódem",
    
    # Čísla a jednotky
    "265 cm": "265 cm",
    "235 cm": "235 cm", 
    "230 cm": "230 cm",
    "2,5 km": "2,5 km",
    "3 km": "3 km",
    "46 cm": "46 cm",
    "180 stytíl": "180°",
    "180°": "180°",
}

def load_srt_file(file_path):
    """Načte SRT soubor a rozdělí na jednotlivé titulky"""
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    
    # Rozdělí soubor na jednotlivé titulky
    subtitles = []
    blocks = content.strip().split('\n\n')
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            subtitle_id = lines[0]
            timestamp = lines[1]
            text = '\n'.join(lines[2:])
            subtitles.append({
                'id': subtitle_id,
                'timestamp': timestamp,
                'text': text
            })
    
    return subtitles

def apply_common_corrections(text):
    """Aplikuje časté opravy z předem připraveného slovníku"""
    corrected_text = text
    
    for wrong, correct in COMMON_CORRECTIONS.items():
        # Respektuje hranice slov a zachovává velikost písmen
        corrected_text = re.sub(r'\b' + re.escape(wrong) + r'\b', correct, corrected_text, flags=re.IGNORECASE)
    
    return corrected_text

def fix_punctuation(text):
    """Opraví základní interpunkci"""
    # Odstraní nadbytečné mezery
    text = re.sub(r'\s+', ' ', text)
    
    # Opraví mezery kolem interpunkce
    text = re.sub(r'\s*,\s*', ', ', text)
    text = re.sub(r'\s*\.\s*', '. ', text) 
    text = re.sub(r'\s*\?\s*', '? ', text)
    text = re.sub(r'\s*!\s*', '! ', text)
    text = re.sub(r'\s*:\s*', ': ', text)
    text = re.sub(r'\s*;\s*', '; ', text)
    
    # Odstraní mezery na konci
    text = text.strip()
    
    # Zajistí, že věty končí tečkou (pokud nekončí jinak)
    if text and text[-1] not in '.?!':
        text += '.'
    
    return text

def fix_capitalization(text):
    """Opraví základní velká písmena"""
    # První písmeno věty
    text = re.sub(r'(^|\. )([a-záčďéěíňóřšťúůýžä])', 
                  lambda m: m.group(1) + m.group(2).upper(), text)
    
    # Po otázce nebo vykřičníku
    text = re.sub(r'(\?|\! )([a-záčďéěíňóřšťúůýžä])', 
                  lambda m: m.group(1) + m.group(2).upper(), text)
    
    return text

def improve_text_ai_style(text):
    """Základní vylepšení textu bez AI API - pravidlové opravy"""
    
    # Opraví některé obvyklé fráze
    replacements = {
        r'\bjo,?\s+': 'Jo, ',
        r'\btakže\s+': 'Takže ',
        r'\bale\s+': 'Ale ', 
        r'\ba\s+': 'a ',
        r'\bv\s+tom\b': 'v tom',
        r'\bna\s+tom\b': 'na tom',
        r'\bz\s+toho\b': 'z toho',
        r'\btedy\s+': 'tedy ',
        r'\bvlastně\s+': 'vlastně ',
        r'\bsamozřejmě\s+': 'samozřejmě ',
        r'\bprotože\s+': 'protože ',
        r'\btotiž\s+': 'totiž ',
    }
    
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    
    return text

def correct_subtitle_text(text):
    """Kompletní korekce textu titulku"""
    # 1. Základní opravy
    corrected = apply_common_corrections(text)
    
    # 2. Interpunkce
    corrected = fix_punctuation(corrected)
    
    # 3. Velká písmena
    corrected = fix_capitalization(corrected)
    
    # 4. Vylepšení textu
    corrected = improve_text_ai_style(corrected)
    
    return corrected

def save_corrected_srt(subtitles, output_path):
    """Uloží opravené titulky do nového SRT souboru"""
    with open(output_path, 'w', encoding='utf-8') as file:
        for subtitle in subtitles:
            file.write(f"{subtitle['id']}\n")
            file.write(f"{subtitle['timestamp']}\n") 
            file.write(f"{subtitle['text']}\n\n")

def main():
    # Cesta k původním titulkům
    input_file = r"C:\Users\prich\Videos\__milada_mereni\final_project_milada_2025\2025_09_20_Milada2025_v2.srt"
    
    # Zkontroluj, zda soubor existuje
    if not os.path.exists(input_file):
        print(f"❌ ERROR: SRT soubor nebyl nalezen: {input_file}")
        print("Ujisti se, že Whisper dokončil generování titulků.")
        return
    
    # Cesta k opraveným titulkům
    output_file = input_file.replace('.srt', '_corrected.srt')
    
    print("🔧 Korektor českých titulků")
    print("=" * 40)
    print(f"📄 Vstupní soubor: {input_file}")
    print(f"💾 Výstupní soubor: {output_file}")
    print()
    
    # Načti titulky
    print("📖 Načítám titulky...")
    subtitles = load_srt_file(input_file)
    print(f"✅ Načteno {len(subtitles)} titulků")
    
    # Oprav titulky
    print("🔧 Provádím korekce...")
    corrected_count = 0
    
    for subtitle in subtitles:
        original_text = subtitle['text']
        corrected_text = correct_subtitle_text(original_text)
        
        if original_text != corrected_text:
            corrected_count += 1
            print(f"   Opraveno #{subtitle['id']}: '{original_text[:50]}...' → '{corrected_text[:50]}...'")
        
        subtitle['text'] = corrected_text
    
    # Uloží opravené titulky
    print("💾 Ukládám opravené titulky...")
    save_corrected_srt(subtitles, output_file)
    
    print()
    print("✅ Korekce dokončena!")
    print(f"📊 Opraveno {corrected_count} z {len(subtitles)} titulků")
    print(f"📄 Opravené titulky: {output_file}")
    print()
    print("💡 Pro Sony Vegas použij opravený soubor (_corrected.srt)")

if __name__ == "__main__":
    main()
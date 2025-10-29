# SLoJ YouTube Analyzer
**Uživatelský manuál**

Nástroj pro vyhledávání konkrétních výrazů v YouTube videích s přesnými časovými značkami.

## 🚀 Instalace a spuštění

### Windows
1. Stáhni `SLoJ-YouTube-Analyzer-Windows.zip`
2. Rozbal kamkoli na disk (např. na Plochu)
3. Ve složce spusť `SLoJ-YouTube-Analyzer.exe`
4. Hotovo! 🎉

### Linux
1. Stáhni `SLoJ-YouTube-Analyzer-Linux.tar.gz`
2. Rozbal: `tar -xzf SLoJ-YouTube-Analyzer-Linux.tar.gz`
3. Spusť: `./SLoJ-YouTube-Analyzer`
4. Hotovo! 🎉

## 📖 Jak používat

### Krok 1: Načtení videa
1. **Zkopíruj URL** YouTube videa (např. `https://www.youtube.com/watch?v=abc123`)
2. **Vlož URL** do pole "URL:"
3. **Nastav jazyk** titulků (cs = čeština, en = angličtina)
4. **Klikni** na "🚀 Načíst z YouTube"
5. **Počkej** až se video načte (může trvat 1-2 minuty)

### Krok 2: Vyhledávání
1. **Zadej hledaný výraz** do pole "Hledaný výraz:"
   - Např: "sextant", "navigace", "GPS"
   - Pro více výrazů odděl čárkou: "sextant, navigace, GPS"
2. **Nastav přesnost** vyhledávání (80% = najde i podobné výrazy)
3. **Klikni** na "🔎 Hledat"

### Krok 3: Prohlížení výsledků
- **Tabulka** zobrazí všechny nalezené výskyty
- **Čas** ukazuje kdy se výraz objevil
- **Text** ukazuje kontext kolem výrazu
- **Tlačítko ▶️** otevře video přesně na daném místě

### Krok 4: Export výsledků
- **💾 Uložit celé titulky** - uloží kompletní titulky videa
- **💾 Exportovat výsledky (TXT)** - uloží pouze nalezené výsledky
- **💾 Exportovat výsledky (SRT)** - uloží výsledky jako titulky

## 🎯 Praktické příklady

### Příklad 1: Hledání konkrétní věci
```
Video: "Jak funguje sextant a astronavigace"
Hledaný výraz: "sextant"
→ Najde všechny zmínky o sextantu
→ Ukáže přesný čas kdy se o něm mluví
```

### Příklad 2: Hledání více věcí najednou
```
Hledaný výraz: "GPS, satelit, navigace"
→ Najde segmenty kde se mluví o kterémkoli z těchto témat
```

### Příklad 3: Nepřesné vyhledávání
```
Hledaný výraz: "astronavigace"
Shoda: 70%
→ Najde i "astronavigační", "navigace", "navigovat"
```

## 🔧 Nastavení

### Jazyk titulků
- **cs** = čeština
- **en** = angličtina
- **de** = němčina
- **fr** = francouzština
- atd.

### Přesnost vyhledávání
- **100%** = pouze přesná shoda
- **90%** = téměř přesná shoda
- **80%** = podobné výrazy (doporučeno)
- **70%** = volnější vyhledávání

### Možnosti vyhledávání
- ☑️ **Rozlišovat velká/malá písmena** - "GPS" ≠ "gps"
- ☑️ **Hledat všechny výrazy současně** - segment musí obsahovat VŠECHNY zadané výrazy

## 📁 Výstupní soubory

Aplikace automaticky vytváří složky podle názvu kanálu a videa:

```
Space League of Justice/
└── Jak funguje sextant a astronavigace/
    ├── Jak funguje sextant a astronavigace_full.srt     # Celé titulky
    ├── Jak funguje sextant a astronavigace_vysledky.txt # Výsledky vyhledávání
    └── Jak funguje sextant a astronavigace_vysledky.srt # Výsledky jako titulky
```

### Formát TXT výsledků
```
1. [15:30] Sextant je navigační přístroj...
   Link: https://youtube.com/watch?v=abc123&t=930s

2. [22:45] Moderní sextanty se stále používají...
   Link: https://youtube.com/watch?v=abc123&t=1365s
```

### Formát SRT výsledků
```
1
00:15:30,000 --> 00:15:35,000
Sextant je navigační přístroj...

2
00:22:45,000 --> 00:22:50,000
Moderní sextanty se stále používají...
```

## ⚠️ Důležité poznámky

### Whisper AI varování
- Pokud video nemá titulky, aplikace použije AI rozpoznávání řeči
- **POZOR**: AI rozpoznávání má často chyby!
- Doporučuje se najít videa s manuálními titulky

### Rychlost načítání
- **S titulky**: 30 sekund - 2 minuty
- **Bez titulků (AI)**: 10-30 minut (závisí na délce videa)

### Internetové připojení
- Aplikace potřebuje internet pro stahování z YouTube
- Při pomalém internetoum může načítání trvat déle

## 🆘 Řešení problémů

### "Nepodařilo se načíst video"
1. ✅ Zkontroluj internetové připojení
2. ✅ Ověř že YouTube URL je správné
3. ✅ Zkus jiné video
4. ✅ Restartuj aplikaci

### "Žádné titulky nejsou dostupné"
1. ✅ Zkus zaškrtnout "Vždy použít Whisper AI"
2. ✅ Změň jazyk na "en" (angličtinu)
3. ✅ Najdi jiné video se stejným obsahem

### "Aplikace se zasekla"
1. ✅ Počkej 5-10 minut (může zpracovávat)
2. ✅ Zkontroluj "Status" okno pro zprávy
3. ✅ Restartuj aplikaci
4. ✅ Zkus kratší video

### "Žádné výsledky nenalezeny"
1. ✅ Sniž přesnost vyhledávání na 70%
2. ✅ Zkus jiný výraz nebo synonym
3. ✅ Odškrtni "Rozlišovat velká/malá písmena"
4. ✅ Zkus jednotlivá slova místo celých frází

### "Nelze uložit soubor"
1. ✅ Zkontroluj že máš práva k zápisu do složky
2. ✅ Zavři soubor pokud je otevřený v jiné aplikaci
3. ✅ Zkus uložit na jiné místo (Plochu)

## 💡 Tipy a triky

### Pro lepší výsledky
- **Používej krátké výrazy** místo dlouhých vět
- **Zkus synonyma** pokud nenajdeš výsledky
- **Kombinuj více výrazů** oddělených čárkou
- **Snižuj přesnost** pro fuzzy vyhledávání

### Pro rychlejší práci
- **Zkopíruj URL** rovnou z YouTube
- **Nastav oblíbený jazyk** na začátku
- **Otevíraj odkazy** v novém okně prohlížeče
- **Exportuj vše** před zavřením aplikace

### Pro organizaci
- **Pojmenuj soubory** podle tématu
- **Vytvoř složky** pro různé projekty  
- **Zálohuj výsledky** na cloudové úložiště

---

**Vytvořeno pro Space League of Justice** 🚀

*Verze: 1.0 | Datum: Říjen 2025*
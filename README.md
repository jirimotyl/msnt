# MS Naming Task (CZ)

Samostatný desktopový experiment pro pojmenovávání 80 obrázků v češtině.
Nahrazuje verzi běžící přes PsychoPy/Pavlovia — běží lokálně, nepotřebuje
žádný webový hosting ani synchronizaci přes git.

## Co program umí

- Zobrazí instrukce, požádá o souhlas s nahráváním a projde krátkým zácvikem.
- Během hlavního testu (3 minuty) účastník **nahlas pojmenovává** obrázky
  a **mezerníkem** přechází na další. Pokud neodpoví do 5 s, obrázek se vymění.
- Souvisle nahrává mikrofon a u každého pokusu eviduje nástup obrázku,
  reakční dobu mezerníku a případný timeout.
- Po skončení **automaticky analyzuje nahrávky**:
  - přepis řeči do textu (lokální faster-whisper offline, nebo Voxtral přes API),
  - detekci nástupu řeči ze zvukové energie → **latence pojmenování**
    (nástup řeči − zobrazení obrázku).
- Vše ukládá lokálně do CSV/WAV — žádná síť ani cloud.
- Dvojjazyčné instrukce a rozhraní (čeština, angličtina); jazyk odpovědí
  lze zvlášť nastavit pro přepis řeči.

## Instalace

```bash
pip install -r requirements.txt
```

Na Windows je potřeba mít Python 3.10–3.12 z python.org. Mikrofon se používá
výchozí systémový vstup; při problému s nahráváním experiment poběží i bez něj.

## Spuštění

```bash
python run_experiment.py
```

Užitečné přepínače:

```
--no-analysis     jen sběr dat, bez přepisu a analýzy
--no-record       bez nahrávání mikrofonu
--sequential      podněty v pořadí ze stimuli.csv (bez promíchání)
--windowed        okénko místo fullscreenu
--model STREDNÍ   velikost whisper modelu (tiny, base, small, medium, large-v3)
--stt voxtral     přepis přes Voxtral API místo lokálního Whisperu
--voxtral-model   název modelu Voxtral (výchozí voxtral-mini-latest)
--language cs|en  jazyk instrukcí a rozhraní (výchozí cs, en = anglicky)
--stt-language    jazyk odpovědí pro přepis (výchozí = --language)
--beep            kalibrační pípnutí (1000 Hz, 50 ms) na nástup každého obrázku
```

### Kalibrační pípnutí a přesnost latencí

S `--beep` se na nástup každého obrázku přehraje krátké pípnutí, které se
nahrává ve stejné nahrávce jako odpověď. Latence pojmenování se pak počítá
čistě ze zvuku: **nástup řeči − nástup pípnutí**. Konstantní zpoždění
zvukového vstupu se tím vyruší; zbývá pouze kvantizace detekce (řádově
desítky ms). V `analysis.csv` je navíc sloupec `beep_onset_s`.

Bez pípnutí se latence počítá jako nástup řeči − nástup obrázku z
`responses.csv`; kvůli nekalibrovanému zpoždění zvukového vstupu může mít
konstantní posun.

Příklad s anglickými instrukcemi a anglickými odpověďmi:

```bash
python run_experiment.py --language en --stt-language en
```

### Voxtral (cloud přepis)

Voxtral je alternativa k lokálnímu Whisperu — přepis probíhá na Mistral API,
takže je potřeba internet a API klíč. Klíč se zadává **lokálně jako proměnná
prostředí** a nikdy se neukládá do repozitáře:

```bash
export MISTRAL_API_KEY=váš_klíč      # Linux/macOS
set MISTRAL_API_KEY=váš_klíč         # Windows cmd
python run_experiment.py --stt voxtral
```

Detekce nástupu řeči a výpočet latencí běží i při Voxtralu lokálně; na cloud
se odesílají pouze zvukové segmenty k přepisu. Jazyk odpovědí (`--stt-language`)
se Voxtralu předává jako parametr API; pokud není nastaven, jazyk detekuje
sám. Použití API je zpoplatněné podle tarifu Mistral.

První spuštění s analýzou stáhne zvolený whisper model (offline poté běží
napořád). Pro česká jednotlivá slova doporučuji `small` nebo `medium`.

## Data

Každý účastník dostane vlastní složku `data/<id>_<datum_čas>/`:

| Soubor | Obsah |
| --- | --- |
| `session.json` | údaje o účastníkovi, souhlas, stav nahrávání |
| `responses.csv` | pořadí pokusů, nástupy obrázků, RT mezerníku, timeouty |
| `recording.wav` | souvislá nahrávka mikrofonu z hlavního testu |
| `analysis.csv` | přepis odpovědí, detekovaný nástup řeči, latence pojmenování |

## Vlastní obrázky

Obrázky vložte do `stimuli/` podle popisu v `stimuli/README.md` a doplňte
správné odpovědi do `stimuli.csv` (sloupec `correct_answer`).

## Testy

```bash
pytest tests/
```

Testy běží i bez mikrofonu a bez displeje (pygame používá dummy video výstup).

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SAMPLE_RATE = 48000
CHANNELS = 1

TEST_DURATION_S = 180.0
TRIAL_TIMEOUT_S = 5.0
PRACTICE_TIMEOUT_S = 6.0
COUNTDOWN_FROM = 3

BACKGROUND_COLOR = (205, 133, 63)
TEXT_COLOR = (255, 255, 255)

WINDOW_SIZE = (1920, 1200)

INSTRUCTIONS_TEXT = (
    "V následující úloze se vám budou postupně zobrazovat obrázky.\n"
    "Vaším úkolem bude postupně NAHLAS POJMENOVAT všechny obrázky, "
    "jak nejrychleji dokážete, aniž byste chyboval(a).\n"
    "Jakmile obrázek pojmenujete, bez čekání zmáčkněte ukazováčkem "
    "Vaší dominantní ruky CO NEJRYCHLEJI mezerník pro zobrazení dalšího obrázku.\n\n"
    "Používejte výhradně české názvy. Jestliže narazíte na obrázek, "
    "který neznáte nebo si na jeho název nemůžete vzpomenout – stačí chvíli počkat, "
    "po krátké době se vám zobrazí nový obrázek. "
    "Budete mít 3 minuty na pojmenování co nejvíce obrázků."
)

CONSENT_TEXT = (
    "Vaše odpovědi v tomto testu budou nahrávány.\n"
    "Souhlasíte s pořízením nahrávky vašich odpovědí?\n\n"
    "Pokud nesouhlasíte, test ukončíme."
)

PRACTICE_INTRO_TEXT = "Nyní si vyzkoušíme krátký zácvik."

PRACTICE_INSTRUCTION_TEXT = (
    "Nezapomeňte:\n\n"
    "Vaším úkolem je NAHLAS POJMENOVAT zobrazený obrázek, "
    "jak nejrychleji dokážete, aniž byste chyboval(a) "
    "a co NEJRYCHLEJI STISKNOUT MEZERNÍK ukazováčkem dominantní ruky.\n\n"
    "Pokud jste připraven(a), pokračujte stisknutím mezerníku!"
)

FAREWELL_TEXT = "Děkujeme za účast"

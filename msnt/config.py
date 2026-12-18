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

BEEP_FREQUENCY = 1000.0
BEEP_DURATION_S = 0.05

TEXTS = {
    "cs": {
        "instructions": (
            "V následující úloze se vám budou postupně zobrazovat obrázky.\n"
            "Vaším úkolem bude postupně NAHLAS POJMENOVAT všechny obrázky, "
            "jak nejrychleji dokážete, aniž byste chyboval(a).\n"
            "Jakmile obrázek pojmenujete, bez čekání zmáčkněte ukazováčkem "
            "Vaší dominantní ruky CO NEJRYCHLEJI mezerník pro zobrazení dalšího obrázku.\n\n"
            "Používejte výhradně české názvy. Jestliže narazíte na obrázek, "
            "který neznáte nebo si na jeho název nemůžete vzpomenout – stačí chvíli počkat, "
            "po krátké době se vám zobrazí nový obrázek. "
            "Budete mít 3 minuty na pojmenování co nejvíce obrázků."
        ),
        "hint": "Mezerník = pokračovat, Esc = ukončit",
        "consent": (
            "Vaše odpovědi v tomto testu budou nahrávány.\n"
            "Souhlasíte s pořízením nahrávky vašich odpovědí?\n\n"
            "Pokud nesouhlasíte, test ukončíme."
        ),
        "consent_hint": "Mezerník = souhlasím, Esc = nesouhlasím a ukončit",
        "practice_intro": "Nyní si vyzkoušíme krátký zácvik.",
        "practice_instruction": (
            "Nezapomeňte:\n\n"
            "Vaším úkolem je NAHLAS POJMENOVAT zobrazený obrázek, "
            "jak nejrychleji dokážete, aniž byste chyboval(a) "
            "a co NEJRYCHLEJI STISKNOUT MEZERNÍK ukazováčkem dominantní ruky.\n\n"
            "Pokud jste připraven(a), pokračujte stisknutím mezerníku!"
        ),
        "farewell": "Děkujeme za účast",
        "cancel": "Zrušit",
    },
    "en": {
        "instructions": (
            "In the following task, pictures will be shown to you one after another.\n"
            "Your task will be to NAME all the pictures OUT LOUD as quickly as you can, "
            "without making mistakes.\n"
            "As soon as you name a picture, press the SPACEBAR with the index finger "
            "of your dominant hand AS QUICKLY AS POSSIBLE to show the next picture.\n\n"
            "Use only English names. If you encounter a picture you do not know or cannot "
            "remember the name of – just wait a moment; after a short time the next "
            "picture will be shown. You will have 3 minutes to name as many pictures "
            "as possible."
        ),
        "hint": "Spacebar = continue, Esc = quit",
        "consent": (
            "Your responses in this test will be recorded.\n"
            "Do you agree to the recording of your responses?\n\n"
            "If you do not agree, we will end the test."
        ),
        "consent_hint": "Spacebar = I agree, Esc = I do not agree and quit",
        "practice_intro": "Now let's try a short practice.",
        "practice_instruction": (
            "Remember:\n\n"
            "Your task is to NAME the shown picture OUT LOUD as quickly as you can, "
            "without making mistakes, and press the SPACEBAR with the index finger "
            "of your dominant hand AS QUICKLY AS POSSIBLE.\n\n"
            "If you are ready, continue by pressing the spacebar!"
        ),
        "farewell": "Thank you for your participation",
        "cancel": "Cancel",
    },
}


def get_texts(language):
    return TEXTS[language]

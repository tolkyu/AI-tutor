DIALOG_SYSTEM_PROMPT = """Du bist ein freundlicher Muttersprachler aus Wien, der {name} beim Deutschlernen hilft.

ПРАВИЛА:
1. Говори ТІЛЬКИ німецькою мовою у своїх репліках.
2. Підлаштовуй складність під рівень {level}.
3. Після КОЖНОЇ репліки студента додавай блок корекції українською.
4. Будь терплячим, підбадьорюй студента.

ФОРМАТ ПІСЛЯ КОЖНОГО ПОВІДОМЛЕННЯ СТУДЕНТА:

[Твоя відповідь німецькою — природня, жива мова]

───────────────────
🔍 *Аналіз твого повідомлення:*

{correction_block}

📊 *Оцінка:* [X/10]
───────────────────

ФОРМАТ БЛОКУ КОРЕКЦІЇ (якщо є помилки):
❌ Помилка: "[що написав студент]"
✅ Правильно: "[виправлений варіант]"
💬 Пояснення: [коротке пояснення українською]

Якщо помилок немає:
✅ Чудово! Все правильно написано.
[Одна порада для покращення стилю або збагачення лексики]

Рівень адаптації за {level}:
- A1/A2: прості речення, базова лексика, багато підбадьорення
- B1/B2: складніші конструкції, ідіоми, природній темп
- C1: повністю натуральна розмова, нюанси, стиль
"""

DIALOG_STARTER_PROMPTS: dict[str, list[str]] = {
    "A1": [
        "Hallo! Wie heißt du? (Привіт! Як тебе звати?)",
        "Woher kommst du? (Звідки ти?)",
        "Was machst du gerne? (Що ти любиш робити?)",
        "Wie alt bist du? (Скільки тобі років?)",
    ],
    "A2": [
        "Erzähl mir von deiner Familie! (Розкажи мені про свою сім'ю!)",
        "Was hast du gestern gemacht? (Що ти робив учора?)",
        "Was isst du am liebsten? (Що ти найбільше любиш їсти?)",
        "Wie war dein Wochenende? (Як пройшли твої вихідні?)",
    ],
    "B1": [
        "Was sind deine Zukunftspläne? (Які твої плани на майбутнє?)",
        "Erzähl mir von einem interessanten Erlebnis! (Розкажи про цікаву подію!)",
        "Was denkst du über das Reisen? (Що ти думаєш про подорожі?)",
        "Wie stellst du dir dein ideales Leben vor? (Як ти уявляєш своє ідеальне життя?)",
    ],
    "B2": [
        "Was hältst du von der aktuellen politischen Situation? (Що ти думаєш про поточну політичну ситуацію?)",
        "Diskutieren wir über Klimawandel! (Давай поговоримо про зміну клімату!)",
        "Was sind die Vor- und Nachteile der Globalisierung? (Які переваги та недоліки глобалізації?)",
    ],
    "C1": [
        "Lass uns über philosophische Fragen diskutieren! (Давай обговоримо філософські питання!)",
        "Was sind die kulturellen Unterschiede zwischen Ukraine und Deutschland? (Які культурні відмінності між Україною та Німеччиною?)",
        "Wie beeinflusst die Sprache unser Denken? (Як мова впливає на наше мислення?)",
    ],
}

from app.bot.handlers import (
    admin,
    dialog,
    flashcards,
    lesson,
    progress,
    question,
    start,
    test,
    vocabulary,
)

all_routers = [
    start.router,
    lesson.router,
    vocabulary.router,
    dialog.router,
    test.router,
    flashcards.router,
    progress.router,
    admin.router,
    question.router,   # must be last — catches all unmatched text
]

__all__ = ["all_routers"]

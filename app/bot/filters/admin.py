from aiogram.filters import BaseFilter
from aiogram.types import Message

from app.core.config import get_settings

settings = get_settings()


class AdminFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user is not None and message.from_user.id in settings.admin_ids

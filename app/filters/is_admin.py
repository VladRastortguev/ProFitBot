from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery

from app.database.models import User, UserRole

class IsAdmin(BaseFilter):

    async def __call__(
        self,
        event: Message | CallbackQuery,
        db_user: User
    ) -> bool:

        return db_user.role == UserRole.ADMIN
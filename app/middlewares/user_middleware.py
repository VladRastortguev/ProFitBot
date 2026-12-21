from typing import Callable, Awaitable, Any

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from sqlalchemy import select

from app.database.engine import async_session
from app.database.models import User, UserRole
from app.config.settings import ADMIN_IDS

class UserMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[
            [Message | CallbackQuery, dict[str, Any]],
            Awaitable[Any]
        ],
        event: Message | CallbackQuery,
        data: dict[str, Any]
    ) -> Any:

        telegram_user = event.from_user

        if not telegram_user:
            return await handler(event, data)

        async with async_session() as session:

            result = await session.execute(
                select(User).where(
                    User.telegram_id == telegram_user.id
                )
            )

            user = result.scalar_one_or_none()

            if user is None:
                user = User(
                    telegram_id=telegram_user.id,
                    username=telegram_user.username,
                    first_name=telegram_user.first_name,
                    role=(
                        UserRole.ADMIN
                        if telegram_user.id in ADMIN_IDS
                        else UserRole.USER
                    )
                )

                session.add(user)
            
            else:
                user.username = telegram_user.username
                user.first_name = telegram_user.first_name

                if telegram_user.id in ADMIN_IDS:
                    user.role = UserRole.ADMIN

            await session.commit()

            data["db_user"] = user

            return await handler(event, data)
        
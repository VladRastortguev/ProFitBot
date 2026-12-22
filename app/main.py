import asyncio

from aiogram import Bot, Dispatcher

from app.config.settings import BOT_TOKEN

from app.database.engine import (
    init_db,
    close_db
)

from app.middlewares.user_middleware import UserMiddleware

from app.handlers.user import (
    start, 
    questionnaire, 
    profile,
    profile_setup,
    profile_edit,
    measurements,
    profile_delete
)

from app.handlers.admin import panel, questions

async def main():
    await init_db()

    bot = Bot(token=BOT_TOKEN)

    dp = Dispatcher()

    dp.message.outer_middleware(UserMiddleware())
    dp.callback_query.outer_middleware(UserMiddleware())

    dp.include_router(profile_delete.router)
    dp.include_router(measurements.router)
    dp.include_router(profile_edit.router)
    dp.include_router(profile_setup.router)
    dp.include_router(profile.router)
    dp.include_router(questionnaire.router)
    dp.include_router(start.router)
    
    dp.include_router(panel.router)
    dp.include_router(questions.router)

    try:
        print("=====START=====")

        await dp.start_polling(bot)

    finally:
        await bot.session.close()
        await close_db()

if __name__ == "__main__":
    asyncio.run(main()) 
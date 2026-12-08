import logging

from fearModule import ClientType, Command, Module
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError
from pyrogram.handlers import CallbackQueryHandler, MessageHandler
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaAudio,
    Message,
)

logger = logging.getLogger(__name__)

MUSIC_BOT = 1717007366
CALLBACK_PREFIX = "music"


async def cleanup_messages(client: Client, messages: list[Message]) -> None:
    for message in messages:
        try:
            await message.delete()
        except RPCError:
            logger.warning(
                "Failed to delete temporary message %s in chat %s",
                message.id,
                message.chat.id if message.chat else None,
                exc_info=True,
            )


async def search_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    args = message.text.split(" ", 1) if message.text else []
    if len(args) <= 1 or not args[1].strip():
        await message.edit(
            "**Введите название трека**",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    title = args[1].strip()
    await message.edit("🔎 Ищу трек...")

    found_songs: Message | None = None

    try:
        found_songs = await client.send_message_wait(
            MUSIC_BOT,
            title,
            wait_from=MUSIC_BOT,
            delete=True,
        )

        if not found_songs:
            await message.edit("**Музыкальный бот не ответил**")
            return

        markup = found_songs.reply_markup
        if not isinstance(markup, InlineKeyboardMarkup):
            await cleanup_messages(client, [found_songs])
            await message.edit("**Треков не найдено**")
            return

        buttons = []
        for row_index, row in enumerate(markup.inline_keyboard):
            result_row = []
            for column_index, button in enumerate(row):
                if button.callback_data is None:
                    continue

                result_row.append(
                    InlineKeyboardButton(
                        button.text,
                        callback_data=(
                            f"{CALLBACK_PREFIX}:{found_songs.id}:"
                            f"{row_index}:{column_index}"
                        ),
                    )
                )

            if result_row:
                buttons.append(result_row)

        if not buttons:
            await cleanup_messages(client, [found_songs])
            await message.edit("**Не удалось получить список треков**")
            return

        await message.edit(
            "🎵 **Выбери нужный трек:**",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
    except RPCError:
        logger.exception("Telegram API error while searching for %r", title)

        if found_songs:
            await cleanup_messages(client, [found_songs])

        await message.edit(
            "**Не удалось выполнить поиск. Попробуй ещё раз.**"
        )


async def select_track_handler(
    client: Client,
    callback: CallbackQuery,
) -> None:
    client = Module.castUser(client)

    if not callback.message or not callback.data or not isinstance(callback.data, str):
        await callback.answer("Не удалось получить сообщение.", show_alert=True)
        return

    found_songs: Message | None = None
    new_messages: list[Message] = []

    try:
        _, result_id, row_index, column_index = callback.data.split(":")
        found_songs = await client.get_messages(MUSIC_BOT, int(result_id))
        if not found_songs:
            await callback.answer("Результаты поиска устарели.", show_alert=True)
            return

        await callback.answer("🎵 Получаю аудио...")
        await callback.message.edit_text("🎵 Получаю аудио...")

        latest_id = found_songs.id
        async for latest_message in client.get_chat_history(
            MUSIC_BOT,
            limit=1,
        ):
            latest_id = latest_message.id
            break

        await found_songs.click(int(row_index), int(column_index))

        audio_message = None
        async for bot_message in client.get_chat_history(MUSIC_BOT, limit=10):
            if bot_message.id <= latest_id:
                break

            new_messages.append(bot_message)
            if bot_message.audio and audio_message is None:
                audio_message = bot_message

        if audio_message and audio_message.audio:
            await callback.message.edit_media(
                InputMediaAudio(audio_message.audio.file_id),
            )
        else:
            await callback.message.edit_text("**Не удалось получить аудио.**")
    except RPCError:
        logger.exception("Telegram API error while selecting a music track")
        await callback.message.edit_text(
            "**Не удалось получить трек. Попробуй выполнить поиск ещё раз.**"
        )
    finally:
        if found_songs:
            new_messages.append(found_songs)
        await cleanup_messages(client, new_messages)


command = Command("music", ".", "Поиск музыки по названию.", ClientType.USER)

command.add_handler(
    MessageHandler(
        search_handler,
        command.filter & filters.me,
    )
)

command.add_handler(
    CallbackQueryHandler(
        select_track_handler,
        filters.regex(r"^music:\d+:\d+:\d+$"),
    )
)

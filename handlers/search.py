import asyncio
import logging

from fearModule import ClientType, Command, Module
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError
from pyrogram.handlers import MessageHandler
from pyrogram.types import InlineKeyboardMarkup, InputMediaAudio, Message

logger = logging.getLogger(__name__)

MUSIC_BOT = 1717007366
HISTORY_LIMIT = 3


async def cleanup_messages(
    client: Client,
    messages: list[Message],
) -> None:
    seen: set[int] = set()

    for msg in messages:
        if msg.id in seen:
            continue

        seen.add(msg.id)

        try:
            await msg.delete()
        except RPCError:
            logger.warning(
                "Failed to delete temporary message %s in chat %s",
                msg.id,
                msg.chat.id if msg.chat else None,
                exc_info=True,
            )


async def search_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    args = message.text.split(maxsplit=1) if message.text else []
    if len(args) < 2 or not args[1].strip():
        await message.edit(
            "**Введите название трека**",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    title = args[1].strip()
    temporary_messages: list[Message] = []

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

        temporary_messages.append(found_songs)

        markup = found_songs.reply_markup
        if not isinstance(markup, InlineKeyboardMarkup):
            await message.edit("**Треков не найдено**")
            return

        if not markup.inline_keyboard or not markup.inline_keyboard[0]:
            await message.edit("**Треков не найдено**")
            return

        await found_songs.click(0, 0)

        audio_message: Message | None = None

        await asyncio.sleep(0.5)

        async for msg in client.get_chat_history(
            MUSIC_BOT,
            limit=HISTORY_LIMIT,
        ):
            temporary_messages.append(msg)

            if msg.audio and audio_message is None:
                audio_message = msg

        if not audio_message or not audio_message.audio:
            await message.edit("**Не удалось получить аудио**")
            return

        await message.edit_media(
            InputMediaAudio(audio_message.audio.file_id),
        )

    except RPCError:
        logger.exception(
            "Telegram API error while searching for %r",
            title,
        )

        try:
            await message.edit("**Не удалось выполнить поиск. Попробуй ещё раз.**")
        except RPCError:
            logger.warning(
                "Failed to update search message %s",
                message.id,
                exc_info=True,
            )

    finally:
        await cleanup_messages(client, temporary_messages)


command = Command(
    "music",
    ".",
    "Поиск музыки по названию.",
    ClientType.USER,
)

command.add_handler(
    MessageHandler(
        search_handler,
        command.filter & filters.me,
    )
)

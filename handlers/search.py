from fearModule import ClientType, Command, Module
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.handlers import MessageHandler
from pyrogram.types import InlineKeyboardMarkup, InputMediaAudio, Message

MUSIC_BOT = 1717007366

async def search_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    args = message.text.split(" ", 1) if message.text else []

    if message.chat and message.chat.id:
        if len(args) <= 1:
            await message.edit(
                "**Введите название трека**", parse_mode=ParseMode.MARKDOWN
            )
        else:
            title = args[-1]

            found_songs = await client.send_message_wait(
                MUSIC_BOT, title, wait_from=MUSIC_BOT, delete=True
            )
            keyboard = found_songs.reply_markup if found_songs else None
            keyboard = (
                keyboard.inline_keyboard
                if isinstance(keyboard, InlineKeyboardMarkup)
                else None
            )

            if not keyboard or not found_songs:
                await message.edit(
                    "**Треков не найдено**", parse_mode=ParseMode.MARKDOWN
                )
                return

            await found_songs.click(0, 0)

            await found_songs.delete()

            async for msg in client.get_chat_history(MUSIC_BOT, limit=3):
                if msg.audio:
                    await message.edit_media(InputMediaAudio(msg.audio.file_id))
                await msg.delete()


command = Command("music", ".", "Поиск музыки по названию.", ClientType.USER)

handler = MessageHandler(
    search_handler,
    command.filter & filters.me,
)

command.add_handler(handler)

from fearModule import ClientType, Command, Module
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message


async def search_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    if message.chat:
        await message.edit(
            "**Example module message edit**", parse_mode=ParseMode.MARKDOWN
        )


command = Command("music", ".", "Searches for music with name", ClientType.USER)

handler = MessageHandler(
    search_handler,
    command.filter & filters.me,
)

command.add_handler(handler)

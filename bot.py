import os
import asyncio
import sqlite3
import secrets
import string
import ast
import operator as op

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")

bot = Bot(token=TOKEN)
dp = Dispatcher()

db = sqlite3.connect("bot.db")
cursor = db.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    text TEXT NOT NULL
)
""")
db.commit()

OPERATORS = {
    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
    ast.Div: op.truediv, ast.Mod: op.mod, ast.Pow: op.pow,
    ast.USub: op.neg,
}

def calculate(expression):
    expression = expression.replace("^", "**")
    def solve(node):
        if isinstance(node, ast.Expression):
            return solve(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp):
            fn = OPERATORS.get(type(node.op))
            if not fn:
                raise ValueError()
            return fn(solve(node.left), solve(node.right))
        if isinstance(node, ast.UnaryOp):
            fn = OPERATORS.get(type(node.op))
            if not fn:
                raise ValueError()
            return fn(solve(node.operand))
        raise ValueError()
    return solve(ast.parse(expression, mode="eval"))

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🤖 SMART UTILITY BOT\n\n"
        "📝 Notes\n🧮 Calculator\n🔐 Password Generator\n\n"
        "/note <text>\n/notes\n/delnote <id>\n"
        "/calc <expression>\n/password <length>\n/help"
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📚 COMMANDS\n\n"
        "📝 /note Buy milk\n/notes\n/delnote 1\n\n"
        "🧮 /calc 25*4+10\n\n"
        "🔐 /password 20"
    )

@dp.message(Command("note"))
async def add_note(message: Message):
    text = message.text.partition(" ")[2].strip()
    if not text:
        await message.answer("Example: /note Buy milk")
        return
    cursor.execute("INSERT INTO notes(user_id,text) VALUES(?,?)",
                   (message.from_user.id, text))
    db.commit()
    await message.answer("✅ Note saved!")

@dp.message(Command("notes"))
async def show_notes(message: Message):
    cursor.execute("SELECT id,text FROM notes WHERE user_id=? ORDER BY id DESC",
                   (message.from_user.id,))
    notes = cursor.fetchall()
    if not notes:
        await message.answer("📝 No notes found.")
        return
    await message.answer("📝 YOUR NOTES\n\n" +
                         "\n".join(f"{i}. {t}" for i, t in notes))

@dp.message(Command("delnote"))
async def delete_note(message: Message):
    value = message.text.partition(" ")[2].strip()
    if not value.isdigit():
        await message.answer("Example: /delnote 1")
        return
    cursor.execute("DELETE FROM notes WHERE id=? AND user_id=?",
                   (int(value), message.from_user.id))
    db.commit()
    await message.answer("🗑️ Note deleted." if cursor.rowcount else "❌ Note not found.")

@dp.message(Command("calc"))
async def calculator(message: Message):
    expression = message.text.partition(" ")[2].strip()
    if not expression:
        await message.answer("Example: /calc 25*4+10")
        return
    try:
        await message.answer(f"🧮 Result: {calculate(expression)}")
    except Exception:
        await message.answer("❌ Invalid calculation.")

@dp.message(Command("password"))
async def password_generator(message: Message):
    value = message.text.partition(" ")[2].strip()
    length = 16
    if value:
        if not value.isdigit():
            await message.answer("Example: /password 20")
            return
        length = int(value)
    if not 8 <= length <= 64:
        await message.answer("❌ Length must be 8–64.")
        return
    chars = string.ascii_letters + string.digits + "!@#$%^&*_-+="
    password = "".join(secrets.choice(chars) for _ in range(length))
    await message.answer(f"🔐 PASSWORD\n\n`{password}`", parse_mode="Markdown")

async def main():
    print("🤖 Smart Utility Bot is running...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

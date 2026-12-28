import asyncio, json, logging
from pathlib import Path

import discord
from discord.ext import commands
import config
from database import init_db

BASE = Path(__file__).parent
SETTINGS = BASE / "data" / "settings.json"
MODULES = {
    "feldsher": "modules.feldsher",
    "sanitar": "modules.sanitar",
    "doctor": "modules.doctor",
    "leader": "modules.leader",
}

def module_settings():
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    if not SETTINGS.exists():
        SETTINGS.write_text(json.dumps(config.DEFAULT_MODULES, indent=4), encoding="utf-8")
    try:
        saved = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except Exception:
        saved = {}
    return {k: bool(saved.get(k, v)) for k, v in config.DEFAULT_MODULES.items()}

def save_settings(values):
    SETTINGS.write_text(json.dumps(values, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")

class PoliklinikaBot(commands.Bot):
    async def setup_hook(self):
        init_db()
        selected = module_settings()
        for key, extension in MODULES.items():
            if selected.get(key, False):
                await self.load_extension(extension)
                logging.info("Модуль включён: %s", key)
            else:
                logging.info("Модуль выключен: %s", key)
        guild = discord.Object(id=config.GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

intents = discord.Intents.default()
intents.members = True
bot = PoliklinikaBot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"POLIKLINIKA | Онлайн: {bot.user}")

async def main():
    token = (config.TOKEN or "").strip()
    if not token or token == "ВАШ_ТОКЕН_СЮДА":
        raise RuntimeError(
            'Токен не задан!\n'
            'Откройте файл config.py и вставьте токен бота в строку:\n'
            'TOKEN = "ваш_токен_сюда"'
        )
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")

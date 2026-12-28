from discord.ext import commands

class Doctor(commands.Cog):
    """Роль врача проверяется в обработчиках кнопок заявок."""
    def __init__(self, bot): self.bot = bot

async def setup(bot): await bot.add_cog(Doctor(bot))

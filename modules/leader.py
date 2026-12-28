import discord
from discord import app_commands
from discord.ext import commands
import config
from modules.common import has_role, log

class Leader(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="giverole2", description="Выдать разрешённую роль")
    @app_commands.describe(member="Участник", role="Выдаваемая роль")
    @app_commands.choices(role=[
        app_commands.Choice(name="Благотворитель", value="0"),
        app_commands.Choice(name="Спонсор", value="1"),
        app_commands.Choice(name="Оратор", value="2"),
        app_commands.Choice(name="Птичьи права", value="3"),
        app_commands.Choice(name="Идол", value="4")])
    async def giverole2(self, interaction, member: discord.Member, role: app_commands.Choice[str]):
        if interaction.guild_id != config.GUILD_ID: return await interaction.response.send_message("Только основной сервер.", ephemeral=True)
        if interaction.channel_id != config.LEADER_COMMAND_CHANNEL_ID: return await interaction.response.send_message(f"Используйте <#{config.LEADER_COMMAND_CHANNEL_ID}>.", ephemeral=True)
        if not has_role(interaction.user, config.LEADER_ROLE_ID): return await interaction.response.send_message("Требуется роль Ведущий.", ephemeral=True)
        target = interaction.guild.get_role(config.LEADER_ALLOWED_ROLE_IDS[int(role.value)])
        if target is None: return await interaction.response.send_message("Роль не найдена.", ephemeral=True)
        if target >= interaction.guild.me.top_role: return await interaction.response.send_message("Роль выше роли бота.", ephemeral=True)
        try:
            await member.add_roles(target, reason=f"Выдано ведущим {interaction.user}")
            e = discord.Embed(title="Ведущий выдал роль", color=discord.Color.green())
            e.add_field(name="Участник", value=member.mention)
            e.add_field(name="Роль", value=target.mention)
            e.add_field(name="Ведущий", value=interaction.user.mention)
            ok, err = await log(interaction.guild, config.LEADER_LOG_CHANNEL_ID, embed=e)
            msg = f"Роль {target.mention} выдана." + ("" if ok else "\n⚠️ " + err)
            await interaction.response.send_message(msg, ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Боту не хватает прав Manage Roles или роль выше бота.", ephemeral=True)

async def setup(bot): await bot.add_cog(Leader(bot))

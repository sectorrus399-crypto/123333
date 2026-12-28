import discord
from discord import app_commands
from discord.ext import commands
import config
from database import add_case, case, restored
from modules.common import has_role, removable_roles, log

class RestoreView(discord.ui.View):
    def __init__(self, case_id):
        super().__init__(timeout=None)
        self.case_id = case_id
        b = discord.ui.Button(label="Восстановить снятые роли", style=discord.ButtonStyle.success,
                              custom_id=f"poliklinika_restore_{case_id}")
        b.callback = self.restore
        self.add_item(b)

    async def restore(self, interaction):
        row = case(self.case_id)
        if not row or row["restored"]:
            return await interaction.response.send_message("Случай уже восстановлен или не найден.", ephemeral=True)
        if not has_role(interaction.user, config.FELDSHER_ROLE_ID):
            return await interaction.response.send_message("Только Фельдшер может восстановить роли.", ephemeral=True)
        guild = interaction.guild
        member = guild.get_member(row["member_id"])
        if member is None:
            return await interaction.response.send_message("Участник не найден.", ephemeral=True)
        ok, skipped = [], []
        for raw in filter(None, row["removed_roles"].split(",")):
            role = guild.get_role(int(raw))
            if role and role < guild.me.top_role and not role.managed:
                try:
                    await member.add_roles(role, reason=f"Восстановление случая #{self.case_id}")
                    ok.append(role.name)
                except discord.HTTPException:
                    skipped.append(role.name)
            elif role:
                skipped.append(role.name)
        restored(self.case_id)
        msg = "Восстановлено: " + (", ".join(ok) or "нет")
        if skipped: msg += "\nНе удалось: " + ", ".join(skipped)
        await interaction.response.send_message(msg, ephemeral=True)
        for item in self.children: item.disabled = True
        try: await interaction.message.edit(view=self)
        except discord.HTTPException: pass

class Feldsher(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="giverole", description="Выдать медицинскую роль")
    @app_commands.describe(member="Участник", role="Медицинская роль")
    @app_commands.choices(role=[
        app_commands.Choice(name="Пациент", value="Пациент"),
        app_commands.Choice(name="Пациентка", value="Пациентка"),
        app_commands.Choice(name="Больной", value="Больной")])
    async def giverole(self, interaction, member: discord.Member, role: app_commands.Choice[str]):
        if interaction.guild_id != config.GUILD_ID: return await interaction.response.send_message("Только основной сервер.", ephemeral=True)
        if interaction.channel_id != config.FELDSHER_CHANNEL_ID: return await interaction.response.send_message(f"Используйте <#{config.FELDSHER_CHANNEL_ID}>.", ephemeral=True)
        if not has_role(interaction.user, config.FELDSHER_ROLE_ID): return await interaction.response.send_message("Требуется роль Фельдшер.", ephemeral=True)
        role_ids = {
            "Пациент": config.PATIENT_ROLE_ID,
            "Пациентка": config.PATIENT_FEMALE_ROLE_ID,
            "Больной": config.SICK_ROLE_ID,
        }
        target = interaction.guild.get_role(role_ids[role.value])
        if target is None: return await interaction.response.send_message(f"Роль «{role.value}» не найдена.", ephemeral=True)
        if target >= interaction.guild.me.top_role: return await interaction.response.send_message("Роль выше роли бота.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        try:
            if role.value == "Больной":
                old = removable_roles(member, interaction.guild.me)
                if old:
                    await member.remove_roles(*old, reason="Назначение роли Больной")
                await member.add_roles(target, reason=f"Фельдшер: {interaction.user}")
                cid = add_case(interaction.guild.id, member.id, interaction.user.id, "sick", [r.id for r in old])
                e = discord.Embed(title="Назначена роль «Больной»", color=discord.Color.orange())
                e.add_field(name="Участник", value=member.mention)
                e.add_field(name="Фельдшер", value=interaction.user.mention)
                e.add_field(name="Снятые роли", value=", ".join(r.name for r in old) or "Нет", inline=False)
                e.set_footer(text=f"Случай #{cid}")
                sent, err = await log(interaction.guild, config.FELDSHER_LOG_CHANNEL_ID, embed=e, view=RestoreView(cid))
                msg = f"Роль выдана. Снято ролей: {len(old)}."
            else:
                medical_role_ids = (config.PATIENT_ROLE_ID, config.PATIENT_FEMALE_ROLE_ID, config.SICK_ROLE_ID)
                conflicts = [r for r in member.roles if r.id in medical_role_ids and r != target]
                if conflicts: await member.remove_roles(*conflicts, reason="Замена медицинской роли")
                if target not in member.roles: await member.add_roles(target, reason=f"Фельдшер: {interaction.user}")
                e = discord.Embed(title="Выдана медицинская роль", color=discord.Color.green())
                e.add_field(name="Участник", value=member.mention)
                e.add_field(name="Роль", value=target.mention)
                e.add_field(name="Фельдшер", value=interaction.user.mention)
                sent, err = await log(interaction.guild, config.FELDSHER_LOG_CHANNEL_ID, embed=e)
                msg = f"Роль «{target.name}» выдана."
            if not sent: msg += "\n⚠️ " + err
            await interaction.followup.send(msg, ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Боту не хватает Manage Roles или роль бота стоит ниже целевой.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"Ошибка Discord: {exc}", ephemeral=True)

async def setup(bot): await bot.add_cog(Feldsher(bot))

import discord
from discord import app_commands
from discord.ext import commands
import config
from database import add_application, application, application_status, add_case
from modules.common import has_role, removable_roles, log

class ReviewView(discord.ui.View):
    def __init__(self, app_id):
        super().__init__(timeout=None)
        self.app_id = app_id
        for label, style, decision in [("Одобрить", discord.ButtonStyle.success, True), ("Отказать", discord.ButtonStyle.danger, False)]:
            b = discord.ui.Button(label=label, style=style, custom_id=f"poliklinika_review_{app_id}_{int(decision)}")
            async def callback(interaction, approved=decision): await self.decide(interaction, approved)
            b.callback = callback
            self.add_item(b)

    async def decide(self, interaction, approved):
        row = application(self.app_id)
        if not row or row["status"] != "pending": return await interaction.response.send_message("Заявка уже рассмотрена.", ephemeral=True)
        if not has_role(interaction.user, config.DOCTOR_ROLE_ID): return await interaction.response.send_message("Только Врач может рассматривать заявки.", ephemeral=True)
        guild = interaction.guild
        member = guild.get_member(row["member_id"])
        if member is None: return await interaction.response.send_message("Участник не найден.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        removed, case_id = [], None
        if approved:
            target = guild.get_role(config.INVALID_ROLE_ID)
            if target is None: return await interaction.followup.send("Роль инвалид не найдена.", ephemeral=True)
            if target >= guild.me.top_role: return await interaction.followup.send("Роль инвалид выше роли бота.", ephemeral=True)
            removed = removable_roles(member, guild.me)
            try:
                if removed: await member.remove_roles(*removed, reason=f"Одобрена заявка #{self.app_id}")
                await member.add_roles(target, reason=f"Одобрена заявка #{self.app_id}")
            except discord.HTTPException as exc:
                for r in removed:
                    try: await member.add_roles(r, reason="Откат заявки")
                    except discord.HTTPException: pass
                return await interaction.followup.send(f"Не удалось изменить роли; выполнена попытка отката. {exc}", ephemeral=True)
            case_id = add_case(guild.id, member.id, interaction.user.id, "invalid", [r.id for r in removed])
            status = "approved"
        else: status = "rejected"
        application_status(self.app_id, status)
        for child in self.children: child.disabled = True
        try: await interaction.message.edit(view=self)
        except discord.HTTPException: pass
        result = f"Заявка #{self.app_id}: {'ОДОБРЕНА' if approved else 'ОТКЛОНЕНА'}\nУчастник: {member.mention}\nСанитар: <@{row['sanitizer_id']}>\nВрач: {interaction.user.mention}"
        await log(guild, config.SANITAR_CHANNEL_ID, content=result)
        e = discord.Embed(title="Результат заявки", description=result, color=discord.Color.green() if approved else discord.Color.red())
        e.add_field(name="Доказательство", value=row["evidence_url"], inline=False)
        if approved:
            e.add_field(name="Снятые роли", value=", ".join(r.name for r in removed) or "Нет", inline=False)
            e.set_footer(text=f"Случай восстановления #{case_id}")
        await log(guild, config.SANITAR_LOG_CHANNEL_ID, embed=e)
        await interaction.followup.send("Решение сохранено.", ephemeral=True)

class Sanitar(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="invalid", description="Подать заявку на роль инвалид")
    @app_commands.describe(member="Участник", evidence="Фото или видео доказательство")
    async def invalid(self, interaction, member: discord.Member, evidence: discord.Attachment):
        if interaction.guild_id != config.GUILD_ID: return await interaction.response.send_message("Только основной сервер.", ephemeral=True)
        if interaction.channel_id != config.SANITAR_CHANNEL_ID: return await interaction.response.send_message(f"Используйте <#{config.SANITAR_CHANNEL_ID}>.", ephemeral=True)
        if not has_role(interaction.user, config.SANITAR_ROLE_ID): return await interaction.response.send_message("Требуется роль Санитар.", ephemeral=True)
        if not (evidence.content_type or "").startswith(("image/", "video/")):
            return await interaction.response.send_message("Прикрепите изображение или видео.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        app_id = add_application(interaction.guild.id, member.id, interaction.user.id, evidence.url)
        e = discord.Embed(title=f"Заявка на роль «инвалид» №{app_id}", color=discord.Color.blurple())
        e.add_field(name="Участник", value=member.mention)
        e.add_field(name="Санитар", value=interaction.user.mention)
        e.add_field(name="Время", value=discord.utils.format_dt(discord.utils.utcnow(), "F"))
        e.add_field(name="Доказательство", value=evidence.url, inline=False)
        if (evidence.content_type or "").startswith("image/"): e.set_image(url=evidence.url)
        channel = interaction.guild.get_channel(config.SANITAR_REVIEW_CHANNEL_ID)
        if channel is None: return await interaction.followup.send("Канал рассмотрения недоступен.", ephemeral=True)
        try:
            await channel.send(embed=e, view=ReviewView(app_id))
            await interaction.followup.send(f"Заявка №{app_id} отправлена врачам.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("У бота нет прав писать в канал рассмотрения.", ephemeral=True)

async def setup(bot): await bot.add_cog(Sanitar(bot))

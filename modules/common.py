import discord

def has_role(member, role_id):
    return any(r.id == role_id for r in member.roles)

def removable_roles(member, bot_member):
    return [r for r in member.roles if r != member.guild.default_role and not r.managed and r < bot_member.top_role]

async def log(guild, channel_id, *, embed=None, content=None, view=None):
    channel = guild.get_channel(channel_id)
    if channel is None:
        return False, f"Канал логов {channel_id} не найден или недоступен."
    try:
        await channel.send(content=content, embed=embed, view=view)
        return True, None
    except discord.Forbidden:
        return False, f"Нет доступа к каналу {channel_id}: проверьте View Channel и Send Messages."

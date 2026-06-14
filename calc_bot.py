import json
import os
import re
from datetime import datetime, timezone

import discord
from discord.ext import commands


TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CALC_CHANNEL_ID = 1515749805022773400
REVIEWER_ROLE_ID = 1515750138176602303
REVIEW_EMOJI = "✅"
MIN_REVIEWS = 2
DATA_FILE = "calcs.json"

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
URL_REGEX = re.compile(r"https?://\S+")


def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


calc_tracking: dict = load_data()


def build_embed(
    submitter_mention: str,
    calc_link: str,
    reviewer_mention: str,
    resolved: bool = False,
    resolver_count: int = 0,
) -> discord.Embed:
    if resolved:
        color = discord.Color.green()
        title = "Calc Resolved"
        desc = f"Reviewed by **{resolver_count}** staff member(s)."
    else:
        color = discord.Color.orange()
        title = "New Calc Ready for Review"
        desc = (
            f"{reviewer_mention}, a new calc needs review.\n"
            f"React with **{REVIEW_EMOJI}** on this message once you finish reviewing it."
        )

    embed = discord.Embed(
        title=title,
        description=desc,
        color=color,
        timestamp=datetime.now(tz=timezone.utc),
    )
    embed.add_field(name="Submitted by", value=submitter_mention, inline=True)
    embed.add_field(name="Link", value=calc_link, inline=False)

    if resolved:
        embed.set_footer(text="Closed")
    else:
        embed.set_footer(text=f"Needs {MIN_REVIEWS} review(s) to close")

    return embed


@bot.event
async def on_ready():
    print(f"[OK] Bot online as {bot.user} | monitored channel: {CALC_CHANNEL_ID}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if message.channel.id != CALC_CHANNEL_ID:
        return

    urls = URL_REGEX.findall(message.content)
    if not urls:
        return

    calc_link = urls[0]
    reviewer_role = message.guild.get_role(REVIEWER_ROLE_ID)

    if reviewer_role is None:
        await message.channel.send(
            "Reviewer role not found. Check REVIEWER_ROLE_ID in the bot configuration."
        )
        return

    embed = build_embed(message.author.mention, calc_link, reviewer_role.mention)
    bot_msg = await message.channel.send(embed=embed)
    await bot_msg.add_reaction(REVIEW_EMOJI)

    calc_tracking[str(bot_msg.id)] = {
        "submitter_mention": message.author.mention,
        "calc_link": calc_link,
        "resolved": False,
    }
    save_data(calc_tracking)

    await bot.process_commands(message)


@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    if payload.channel_id != CALC_CHANNEL_ID:
        return
    if str(payload.emoji) != REVIEW_EMOJI:
        return
    if payload.user_id == bot.user.id:
        return

    msg_id = str(payload.message_id)
    if msg_id not in calc_tracking:
        return
    if calc_tracking[msg_id]["resolved"]:
        return

    guild = bot.get_guild(payload.guild_id)
    if guild is None:
        return

    member = guild.get_member(payload.user_id)
    reviewer_role = guild.get_role(REVIEWER_ROLE_ID)

    if not member or not reviewer_role or reviewer_role not in member.roles:
        return

    channel = bot.get_channel(payload.channel_id)
    if channel is None:
        return

    message = await channel.fetch_message(payload.message_id)
    reaction = discord.utils.get(message.reactions, emoji=REVIEW_EMOJI)

    if reaction is None:
        return

    reviewer_count = 0
    async for user in reaction.users():
        if user.bot:
            continue
        reviewer = guild.get_member(user.id)
        if reviewer and reviewer_role in reviewer.roles:
            reviewer_count += 1

    if reviewer_count >= MIN_REVIEWS:
        calc_tracking[msg_id]["resolved"] = True
        save_data(calc_tracking)

        data = calc_tracking[msg_id]
        new_embed = build_embed(
            data["submitter_mention"],
            data["calc_link"],
            reviewer_role.mention,
            resolved=True,
            resolver_count=reviewer_count,
        )
        await message.edit(embed=new_embed)
        await channel.send(
            f"Calc from {data['submitter_mention']} was reviewed by "
            f"{reviewer_count} staff member(s) and is now **closed**."
        )


bot.run(TOKEN)

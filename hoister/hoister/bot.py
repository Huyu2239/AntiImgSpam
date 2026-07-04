from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import discord
from dotenv import load_dotenv


LOGGER = logging.getLogger("hoister")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff", ".svg"}


@dataclass(frozen=True)
class Config:
    token: str
    source_guild_id: int
    target_channel_id: int

    @classmethod
    def from_env(cls) -> "Config":
        token = require_env("DISCORD_TOKEN")
        source_guild_id = parse_int_env("SOURCE_GUILD_ID")
        target_channel_id = parse_int_env("TARGET_CHANNEL_ID")
        return cls(
            token=token,
            source_guild_id=source_guild_id,
            target_channel_id=target_channel_id,
        )


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def parse_int_env(name: str) -> int:
    raw = require_env(name)
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer") from exc

def is_image_attachment(attachment: discord.Attachment) -> bool:
    if attachment.content_type and attachment.content_type.startswith("image/"):
        return True
    return Path(attachment.filename).suffix.lower() in IMAGE_SUFFIXES


def collect_embed_image_urls(message: discord.Message) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()

    for embed in message.embeds:
        candidates = [
            getattr(embed.image, "url", None),
            getattr(embed.thumbnail, "url", None),
            embed.url if embed.type == "image" else None,
        ]
        for candidate in candidates:
            if candidate and candidate not in seen:
                seen.add(candidate)
                urls.append(candidate)

    return urls


def dedupe_preserve_order(values: list[str]) -> list[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        deduped.append(value)
    return deduped


def build_forward_embed(
    message: discord.Message,
    *,
    attachment_count: int,
    external_image_urls: list[str],
    oversized_attachments: list[str],
) -> discord.Embed:
    embed = discord.Embed(
        title="Captured image post",
        color=discord.Color.orange(),
        url=message.jump_url,
    )
    embed.add_field(name="Server", value=message.guild.name if message.guild else "Unknown", inline=True)
    embed.add_field(
        name="Channel",
        value=message.channel.mention if isinstance(message.channel, discord.abc.GuildChannel) else "Unknown",
        inline=True,
    )
    embed.add_field(
        name="Author",
        value=f"{message.author} (`{message.author.id}`)",
        inline=False,
    )

    description = message.content.strip() or "(no text)"
    if len(description) > 1000:
        description = f"{description[:997]}..."
    embed.description = description

    summary_bits = [f"attachments: {attachment_count}"]
    if external_image_urls:
        summary_bits.append(f"embed images: {len(external_image_urls)}")
    if oversized_attachments:
        summary_bits.append(f"url fallback: {len(oversized_attachments)}")
    embed.add_field(name="Summary", value=" | ".join(summary_bits), inline=False)

    if external_image_urls:
        joined = "\n".join(external_image_urls[:10])
        if len(external_image_urls) > 10:
            joined += "\n..."
        embed.add_field(name="Embedded image URLs", value=joined, inline=False)

    if oversized_attachments:
        joined = "\n".join(oversized_attachments[:10])
        if len(oversized_attachments) > 10:
            joined += "\n..."
        embed.add_field(name="Attachments sent as URLs", value=joined, inline=False)

    embed.set_footer(text=f"Message ID: {message.id}")
    return embed


class ImageForwarderBot(discord.Client):
    def __init__(self, config: Config) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents)
        self.config = config

    async def on_ready(self) -> None:
        LOGGER.info("Logged in as %s (%s)", self.user, getattr(self.user, "id", "unknown"))

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if message.guild is None or message.guild.id != self.config.source_guild_id:
            return

        image_attachments = [attachment for attachment in message.attachments if is_image_attachment(attachment)]
        attachment_urls = {attachment.url for attachment in image_attachments}
        embed_image_urls = [
            url for url in collect_embed_image_urls(message) if url not in attachment_urls
        ]
        if not image_attachments and not embed_image_urls:
            return

        target = self.get_channel(self.config.target_channel_id)
        if not isinstance(target, discord.TextChannel):
            target = await self.fetch_channel(self.config.target_channel_id)
        if not isinstance(target, discord.TextChannel):
            raise RuntimeError("TARGET_CHANNEL_ID does not point to a text channel")

        files: list[discord.File] = []
        oversized_urls: list[str] = []
        for attachment in image_attachments:
            try:
                files.append(await attachment.to_file())
            except (discord.HTTPException, discord.NotFound):
                oversized_urls.append(attachment.url)

        forward_embed = build_forward_embed(
            message,
            attachment_count=len(image_attachments),
            external_image_urls=embed_image_urls,
            oversized_attachments=oversized_urls,
        )

        await target.send(embed=forward_embed, files=files)
        if embed_image_urls or oversized_urls:
            lines = dedupe_preserve_order([*embed_image_urls, *oversized_urls])
            for chunk in chunk_lines(lines):
                await target.send(chunk)


def chunk_lines(lines: list[str], limit: int = 1900) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for line in lines:
        extra = len(line) + (1 if current else 0)
        if current and current_len + extra > limit:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
            continue
        current.append(line)
        current_len += extra

    if current:
        chunks.append("\n".join(current))

    return chunks


async def run_bot() -> None:
    load_dotenv()
    config = Config.from_env()
    bot = ImageForwarderBot(config)
    async with bot:
        await bot.start(config.token)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        LOGGER.info("Shutting down")


if __name__ == "__main__":
    main()

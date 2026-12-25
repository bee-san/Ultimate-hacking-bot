"""The bot itself: start, stop, command registration and error handling."""

import asyncio
import contextlib
import logging
import signal
import uuid

import discord
from discord import app_commands
from discord.ext import commands

from uhb.config import Config, load_config
from uhb.errors import ConfigError, UserError
from uhb.http import HttpClient
from uhb.replies import error_embed

logger = logging.getLogger(__name__)

EXTENSIONS = ("cogs.cryptography", "cogs.research")

# EX_CONFIG of sysexits.h. A restart can't fix a missing or wrong token, so a
# service manager can be told not to restart on this code.
EXIT_CONFIG = 78


class CommandTree(app_commands.CommandTree):
    """Answers every failed command with an embed."""

    async def on_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
        /,
    ) -> None:
        message = describe_error(interaction, error)
        with contextlib.suppress(discord.HTTPException):
            # The interaction may have expired, then nobody can be told.
            if interaction.response.is_done():
                await interaction.followup.send(
                    embed=error_embed(message), ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    embed=error_embed(message), ephemeral=True
                )


def describe_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
) -> str:
    """Turn an error into a message for the user, and log it if it is a bug."""
    cause = getattr(error, "original", error)
    if isinstance(cause, UserError):
        return str(cause)
    if isinstance(error, app_commands.CommandOnCooldown):
        return f"Slow down. Try again in {error.retry_after:.0f} s."
    if isinstance(error, app_commands.CheckFailure):
        return "You can't use this command here."
    if isinstance(
        error, (app_commands.CommandNotFound, app_commands.CommandSignatureMismatch)
    ):
        return "This command has changed. Restart Discord and try again."

    # The reference lets a bug report be matched with the log. The options of the
    # command are not logged, because people paste secrets into them.
    reference = uuid.uuid4().hex[:8]
    name = interaction.command.qualified_name if interaction.command else "unknown"
    logger.error("/%s failed (reference %s)", name, reference, exc_info=cause)
    return f"Something went wrong. Reference: `{reference}`"


class UltimateHackingBot(commands.Bot):
    http_client: HttpClient

    def __init__(self, config: Config) -> None:
        # Slash commands need no privileged intents. "guilds" only fills the
        # server cache.
        super().__init__(
            command_prefix=commands.when_mentioned,
            help_command=None,
            description=config.description,
            intents=discord.Intents(guilds=True),
            allowed_mentions=discord.AllowedMentions.none(),
            tree_cls=CommandTree,
        )
        self.config = config

    async def setup_hook(self) -> None:
        self.http_client = HttpClient(
            timeout=self.config.http_timeout_seconds,
            max_bytes=self.config.http_max_bytes,
        )
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        await self.sync_commands()

    async def sync_commands(self) -> None:
        """Tell Discord which commands exist.

        With a guild ID they are registered in that server only, for development.
        """
        guild = None
        if self.config.guild_id is not None:
            guild = discord.Object(self.config.guild_id)
            self.tree.copy_global_to(guild=guild)
        try:
            synced = await self.tree.sync(guild=guild)
        except discord.HTTPException:
            # The commands of the last sync still work.
            logger.exception("Could not sync the commands")
        else:
            where = "everywhere" if guild is None else f"in server {guild.id}"
            logger.info("Synced %d commands %s", len(synced), where)

    async def on_ready(self) -> None:
        # Runs again after a reconnect, so it only logs.
        logger.info(
            "Running as %s (ID: %s) in %d servers",
            self.user,
            self.user.id if self.user else "?",
            len(self.guilds),
        )

    async def close(self) -> None:
        await super().close()
        if hasattr(self, "http_client"):
            await self.http_client.close()


async def run(config: Config) -> None:
    """Run the bot until it is told to stop with SIGINT or SIGTERM."""
    task = asyncio.current_task()
    stopping = False

    def stop() -> None:
        nonlocal stopping
        # A second signal must not interrupt the shutdown.
        if not stopping:
            stopping = True
            logger.info("Shutting down")
            if task is not None:
                task.cancel()

    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        # Windows has no signal handlers in asyncio. Ctrl+C still works there.
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(signum, stop)

    try:
        async with UltimateHackingBot(config) as bot:
            await bot.start(config.token)
    except asyncio.CancelledError:
        if not stopping:
            raise


def main() -> int:
    """Return the exit code of the process."""
    discord.utils.setup_logging(level=logging.INFO)
    # The bot doesn't use voice, so its missing libraries are not worth a warning.
    discord.VoiceClient.warn_nacl = False
    discord.VoiceClient.warn_dave = False
    try:
        config = load_config()
        logging.getLogger().setLevel(config.log_level)
        asyncio.run(run(config))
    except ConfigError as error:
        logger.critical("%s", error)
        return EXIT_CONFIG
    except discord.LoginFailure:
        logger.critical("Discord rejected DISCORD_TOKEN")
        return EXIT_CONFIG
    except KeyboardInterrupt:
        pass
    return 0

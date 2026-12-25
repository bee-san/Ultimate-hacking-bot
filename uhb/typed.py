"""Commands that people type as a message: $ciphey, $ares and $what.

With them the bot receives every message it can see. It looks at how a message
starts, and drops all others at once.
"""

import re
from typing import Any

import discord

DECODE, IDENTIFY = "ciphey", "what"
# $ares is the name that the bot before this one had for it.
_COMMANDS = {"ciphey": DECODE, "ares": DECODE, "what": IDENTIFY}
_TYPED = re.compile(r"\$(ciphey|ares|what)(?:\s+(.*))?", re.IGNORECASE | re.DOTALL)

HELP = "\n".join(
    (
        "**Without a slash**",
        "`$ciphey text` or `$ares text`: The same as `/ciphey`",
        "`$what text`: The same as `/identify`",
        "Or reply to a message with one of them, to read that message. The bot "
        "receives the messages here, but only reads those that start with one of "
        "these commands and what they reply to. It stores none.",
    )
)


def parse(content: str) -> tuple[str, str] | None:
    """The command that a message starts with and the text after it."""
    if not content.startswith("$") or not (typed := _TYPED.fullmatch(content)):
        return None
    return _COMMANDS[typed[1].lower()], (typed[2] or "").strip()


def missing_permissions(message: discord.Message) -> list[str]:
    """What the bot lacks to answer a message with an embed, a file and a reply."""
    channel = message.channel
    if not message.guild or isinstance(channel, discord.PartialMessageable):
        return []
    has = channel.permissions_for(message.guild.me)
    in_thread = isinstance(channel, discord.Thread)
    needed = (
        "send_messages_in_threads" if in_thread else "send_messages",
        "embed_links",
        "attach_files",
        "read_message_history",
    )
    return [name for name in needed if not getattr(has, name)]


class _Response:
    def __init__(self, request: "TypedRequest") -> None:
        self._request = request

    def is_done(self) -> bool:
        return self._request.answer is not None

    async def send_message(self, **reply: Any) -> None:
        sent = await self._request.send(**reply)
        # Only its ID: the message itself has the one that it replies to in it.
        self._request.answer = self._request.channel.get_partial_message(sent.id)


class TypedRequest:
    """A typed command, with the parts of an Interaction that the answers use.

    So it gets the same answers and buttons as a slash command. They are replies
    that everybody in the channel sees, because a message can't have hidden ones.
    """

    command = None

    def __init__(self, message: discord.Message, name: str) -> None:
        # This lives as long as the buttons below the answer, so it doesn't hold on
        # to the message itself.
        self.name = name
        self.user = message.author
        self.guild = message.guild
        self.guild_id = message.guild.id if message.guild else None
        self.channel = message.channel
        self.extras: dict[Any, Any] = {}
        self.answer: discord.PartialMessage | None = None
        self.response = _Response(self)
        self.followup = self
        self._reference = message.to_reference(fail_if_not_exists=False)

    async def send(self, *, ephemeral: bool = False, **reply: Any) -> discord.Message:
        return await self.channel.send(
            **reply, reference=self._reference, mention_author=False
        )

    async def edit_original_response(self, **changes: Any) -> None:
        await self.answer.edit(**changes)

    async def delete_original_response(self) -> None:
        await self.answer.delete()

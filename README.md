# Ultimate-hacking-bot

[![Discord](https://img.shields.io/discord/754001738184392704?logo=discord&label=Discord)](https://discord.skerritt.blog)
[![CI](https://github.com/bee-san/Ultimate-hacking-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/bee-san/Ultimate-hacking-bot/actions/workflows/ci.yml)

The UHB provides infosec tools, all in one place available to everyone.

| Command | What it does | Source |
| --- | --- | --- |
| `/ciphey text` | Decodes or decrypts text without knowing how | [Ciphey](https://github.com/bee-san/Ciphey) |
| `/crack hash` | Looks up MD5, NTLM, SHA-1 and SHA-256 hashes | [Weakpass](https://weakpass.com) |
| `/identify text` | Says what a hash or other text could be | [Name-That-Hash](https://github.com/bee-san/Name-That-Hash), [pyWhat](https://github.com/bee-san/pyWhat) |
| `/binaries name` | Shows ways to abuse a binary | [GTFOBins](https://gtfobins.org), [LOLBAS](https://lolbas-project.github.io) |
| `/tldr command` | Shows short examples for a command line tool | [tldr-pages](https://github.com/tldr-pages/tldr) |
| `/revshells name` | Finds a reverse shell | |

## Run it

You need Python 3.11 or newer on Linux (x86-64 or ARM64) or an Apple silicon Mac, and a bot token from the [Discord developer portal](https://discord.com/developers/applications). The bot needs no privileged intents.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env    # then put your token in it
set -a; . ./.env; set +a
.venv/bin/python main.py
```

Or with Docker:

```sh
docker build -t uhb .
docker run --rm --env-file .env uhb
```

## Settings

`config.toml` has the defaults. Environment variables override them.

| Variable | Meaning |
| --- | --- |
| `DISCORD_TOKEN` | The bot token. Required. |
| `UHB_HIDDEN_REPLIES` | `true`: only the person who used a command sees the answer |
| `UHB_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `UHB_GUILD_ID` | Registers the commands in this server only, for development |
| `SHODAN_API_KEY` | Not used yet |

The bot exits with code 78 if the settings or the token are wrong. A restart doesn't help then, so with systemd use `RestartPreventExitStatus=78`.

## Work on it

```sh
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/pytest
```

`uhb/services/` has what the commands do, without any Discord code. `cogs/` connects it to slash commands. Raise `UserError` for anything the user should read. The error handler shows it, and logs everything else as a bug.

## Licence

[GPL-3.0](LICENSE)

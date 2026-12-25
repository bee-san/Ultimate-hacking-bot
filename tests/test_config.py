import pytest

from uhb.config import load_config
from uhb.errors import ConfigError


@pytest.fixture
def path(tmp_path):
    file = tmp_path / "config.toml"
    file.write_text('[bot]\ndescription = "Test"\nhidden_replies = true\n')
    return file


def test_defaults_come_from_the_file(path):
    config = load_config({"DISCORD_TOKEN": "secret"}, path)
    assert config.description == "Test"
    assert config.hidden_replies is True
    assert config.log_level == "INFO"
    assert config.guild_id is None
    assert config.shodan_api_key is None


def test_the_environment_wins(path):
    config = load_config(
        {
            "DISCORD_TOKEN": " secret\n",
            "UHB_HIDDEN_REPLIES": "false",
            "UHB_LOG_LEVEL": "debug",
            "UHB_GUILD_ID": "42",
            "SHODAN_API_KEY": "key",
        },
        path,
    )
    assert config.token == "secret"
    assert config.hidden_replies is False
    assert config.log_level == "DEBUG"
    assert config.guild_id == 42
    assert config.shodan_api_key == "key"


def test_the_repository_config_is_valid():
    assert load_config({"DISCORD_TOKEN": "secret"}).hidden_replies is False


def test_a_missing_file_is_fine(tmp_path):
    assert load_config({"DISCORD_TOKEN": "secret"}, tmp_path / "none").token == "secret"


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({}, "DISCORD_TOKEN"),
        ({"DISCORD_TOKEN": " "}, "DISCORD_TOKEN"),
        ({"DISCORD_TOKEN": "x", "UHB_HIDDEN_REPLIES": "maybe"}, "UHB_HIDDEN_REPLIES"),
        ({"DISCORD_TOKEN": "x", "UHB_LOG_LEVEL": "loud"}, "log level"),
        ({"DISCORD_TOKEN": "x", "UHB_GUILD_ID": "my server"}, "UHB_GUILD_ID"),
    ],
)
def test_mistakes_are_named(path, env, message):
    with pytest.raises(ConfigError, match=message):
        load_config(env, path)


def test_broken_toml_is_named(tmp_path):
    file = tmp_path / "config.toml"
    file.write_text("[bot")
    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config({"DISCORD_TOKEN": "x"}, file)


def test_secrets_are_not_in_the_repr(path):
    config = load_config({"DISCORD_TOKEN": "s3cret", "SHODAN_API_KEY": "k3y"}, path)
    assert "s3cret" not in repr(config)
    assert "k3y" not in repr(config)

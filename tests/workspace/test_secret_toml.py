# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from avin.workspace.secret_toml import SecretToml

_SAMPLE_SECRET_TOML = """
# Bybit api key
bybit_api_key = ""

# TBank token
tbank_token = "xxx"

# MOEX account
moex_login = "alex@gmail.com"
moex_password = "zzz"

# Moex api key
moex_api_key = "yyy"
"""


class TestSecretToml:
    def test_load_secrets_with_empty_and_filled_values(
        self, tmp_path: Path
    ) -> None:
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text(_SAMPLE_SECRET_TOML, encoding="utf-8")

        secrets = SecretToml(secret_file)

        assert secrets.path == secret_file.resolve()
        assert str(secrets) == str(secret_file.resolve())
        assert secrets.bybit_api_key is None
        assert secrets.tbank_token == "xxx"
        assert secrets.moex_login == "alex@gmail.com"
        assert secrets.moex_password == "zzz"
        assert secrets.moex_api_key == "yyy"

    def test_missing_keys_default_to_none(self, tmp_path: Path) -> None:
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text(
            'tbank_token = "only_tbank"\n', encoding="utf-8"
        )

        secrets = SecretToml(secret_file)

        assert secrets.tbank_token == "only_tbank"
        assert secrets.bybit_api_key is None
        assert secrets.moex_login is None
        assert secrets.moex_password is None
        assert secrets.moex_api_key is None

    def test_whitespace_values_stripped_or_converted_to_none(
        self, tmp_path: Path
    ) -> None:
        content = """
        bybit_api_key = "   \\t\\n  "
        tbank_token = "  my_token  "
        """
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text(content, encoding="utf-8")

        secrets = SecretToml(secret_file)

        assert secrets.bybit_api_key is None
        assert secrets.tbank_token == "my_token"

    def test_repr_does_not_leak_secrets(self, tmp_path: Path) -> None:
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text(_SAMPLE_SECRET_TOML, encoding="utf-8")

        secrets = SecretToml(secret_file)
        representation = repr(secrets)

        assert "xxx" not in representation
        assert "zzz" not in representation
        assert "yyy" not in representation
        assert "alex@gmail.com" not in representation

    @pytest.mark.parametrize("non_path", ["secret.toml", None, 123])
    def test_init_non_path_raises_type_error(self, non_path: object) -> None:
        expected_type = type(non_path).__name__
        with pytest.raises(
            TypeError, match=f"Expected Path, got {expected_type}"
        ):
            SecretToml(non_path)  # type: ignore[arg-type]

    def test_missing_file_raises_file_not_found(self, tmp_path: Path) -> None:
        missing = tmp_path / "secret.toml"
        with pytest.raises(FileNotFoundError, match="Secret file not found"):
            SecretToml(missing)

    def test_invalid_toml_syntax_raises_decode_error(
        self, tmp_path: Path
    ) -> None:
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text('tbank_token = "unclosed\n', encoding="utf-8")

        with pytest.raises(tomllib.TOMLDecodeError):
            SecretToml(secret_file)

    @pytest.mark.parametrize(
        ("key", "bad_toml_value"),
        [
            ("bybit_api_key", "12345"),
            ("tbank_token", "true"),
            ("moex_login", '["alex@gmail.com"]'),
            ("moex_password", "{ key = 'zzz' }"),
            ("moex_api_key", "3.14"),
        ],
    )
    def test_non_str_secret_value_raises_value_error(
        self, tmp_path: Path, key: str, bad_toml_value: str
    ) -> None:
        secret_file = tmp_path / "secret.toml"
        secret_file.write_text(
            f"{key} = {bad_toml_value}\n", encoding="utf-8"
        )

        with pytest.raises(
            ValueError, match=f"Invalid type for '{key}' in secret.toml"
        ):
            SecretToml(secret_file)

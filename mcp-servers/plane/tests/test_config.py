"""Leitura da configuração do Plane."""

from pathlib import Path

import pytest

from plane_mcp.config import PlaneError, load_config


def test_missing_file_explains_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sem arquivo, o erro traz o modelo da configuração."""
    monkeypatch.setenv("PLANE_CONFIG", str(tmp_path / "nada.env"))
    with pytest.raises(PlaneError, match="(?s)nada.env.*PLANE_WORKSPACE=.*PLANE_API_TOKEN_FILE="):
        load_config()


def test_missing_key_is_named(config_file: Path) -> None:
    """Chave obrigatória ausente aparece no erro."""
    config_file.write_text("PLANE_WORKSPACE=ws\n", encoding="utf-8")
    with pytest.raises(PlaneError, match="PLANE_API_TOKEN_FILE"):
        load_config()


def test_empty_token_is_rejected(config_file: Path, tmp_path: Path) -> None:
    """Arquivo de token vazio é erro de configuração."""
    (tmp_path / "token").write_text("\n", encoding="utf-8")
    with pytest.raises(PlaneError, match="vazio"):
        load_config()


def test_token_is_not_in_repr(config_file: Path) -> None:
    """O token é lido, mas não aparece na representação."""
    config = load_config()
    assert config.token == "token-de-teste"
    assert "token-de-teste" not in repr(config)

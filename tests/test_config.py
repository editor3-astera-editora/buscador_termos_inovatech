"""Testes da carga de configuração."""

import json

from buscador.config import DEFAULTS, Config, load_config


def test_defaults_quando_arquivo_ausente(tmp_path):
    cfg = load_config(tmp_path / "nao_existe.json")
    assert cfg.termos == DEFAULTS["termos"]
    assert cfg.palavra_inteira is True
    assert cfg.pasta_sem_palavra == "SEM_PALAVRA"


def test_carrega_json_e_mescla_defaults(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"termos": ["X"], "contexto_chars": 10}), encoding="utf-8")
    cfg = load_config(p)
    assert cfg.termos == ["X"]
    assert cfg.contexto_chars == 10
    # chave ausente no JSON usa o default
    assert cfg.pasta_feitos == DEFAULTS["pasta_feitos"]


def test_ignora_chaves_desconhecidas():
    cfg = Config.from_dict({"foo": "bar", "termos": ["Y"]})
    assert cfg.termos == ["Y"]
    assert not hasattr(cfg, "foo")


def test_from_dict_none():
    cfg = Config.from_dict(None)
    assert cfg.termos == DEFAULTS["termos"]

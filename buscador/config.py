"""Carga e validação da configuração (config.json)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

# Valores padrão usados quando o arquivo (ou alguma chave) está ausente.
DEFAULTS: dict = {
    "termos": ["Brasil", "Brasileiro", "Brasileiros", "Tesouro Direto", "ABNT", "Anvisa"],
    "pasta_entrada": "PDFs",
    "pasta_feitos": "FEITOS",
    "pasta_sem_palavra": "SEM_PALAVRA",
    "pasta_marcados": "PDF_COM_COMENTARIO",
    "palavra_inteira": True,
    "contexto_chars": 80,
    "sufixo_saida": "_arquivo_marcado",
    "cor_destaque": [1.0, 1.0, 0.0],
    "relatorio_txt": "relatorio.txt",
}


@dataclass
class Config:
    termos: list
    pasta_entrada: str
    pasta_feitos: str
    pasta_sem_palavra: str
    pasta_marcados: str
    palavra_inteira: bool
    contexto_chars: int
    sufixo_saida: str
    cor_destaque: list
    relatorio_txt: str

    @classmethod
    def from_dict(cls, data: dict | None) -> "Config":
        """Cria um Config mesclando ``data`` com os DEFAULTS.

        Chaves ausentes recebem o valor padrão; chaves desconhecidas são ignoradas.
        """
        merged = {**DEFAULTS, **(data or {})}
        return cls(**{chave: merged[chave] for chave in DEFAULTS})


def load_config(path: str | Path = "config.json") -> Config:
    """Carrega o config a partir de um JSON; usa apenas defaults se não existir."""
    caminho = Path(path)
    data = json.loads(caminho.read_text(encoding="utf-8")) if caminho.is_file() else {}
    return Config.from_dict(data)

"""Estruturas de dados compartilhadas entre os módulos."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Finding:
    """Uma ocorrência de um termo dentro de um PDF.

    Atributos:
        arquivo: nome do PDF de origem.
        pagina: número da página (1-based).
        termo: termo configurado que casou.
        texto: texto exato encontrado no PDF (preserva maiúsc./minúsc.).
        contexto: trecho ao redor da ocorrência.
    """

    arquivo: str
    pagina: int
    termo: str
    texto: str
    contexto: str

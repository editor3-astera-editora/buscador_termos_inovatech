"""Casamento de termos sobre listas de tokens (palavras).

Módulo puro: não depende de PyMuPDF. Recebe uma lista de palavras (na ordem de
leitura) e devolve as ocorrências encontradas, com os índices das palavras que
cada ocorrência cobre — o que permite, depois, mapear para retângulos no PDF.

A busca é sempre case-insensitive. Com ``palavra_inteira=True`` (padrão) o termo
"Brasil" NÃO casa dentro de "Brasileiro"; frases ("Tesouro Direto") casam mesmo
que haja quebra de linha, pois os tokens são unidos por um espaço.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class MatchResult:
    termo: str
    texto_encontrado: str
    contexto: str
    word_indices: list[int]


def compile_patterns(termos, palavra_inteira: bool = True) -> list[tuple[str, re.Pattern]]:
    """Compila um padrão regex (case-insensitive) para cada termo não vazio."""
    patterns: list[tuple[str, re.Pattern]] = []
    for termo in termos:
        termo_limpo = (termo or "").strip()
        if not termo_limpo:
            continue
        # Espaços internos viram \s+ para casar com qualquer separador/quebra.
        partes = re.split(r"\s+", termo_limpo)
        corpo = r"\s+".join(re.escape(parte) for parte in partes)
        if palavra_inteira:
            corpo = rf"(?<!\w){corpo}(?!\w)"
        patterns.append((termo_limpo, re.compile(corpo, re.IGNORECASE | re.UNICODE)))
    return patterns


def _build_joined(tokens) -> tuple[str, list[tuple[int, int]]]:
    """Une os tokens com espaço único e devolve o texto + offsets de cada token."""
    partes: list[str] = []
    spans: list[tuple[int, int]] = []
    pos = 0
    for i, token in enumerate(tokens):
        inicio = pos
        partes.append(token)
        pos += len(token)
        spans.append((inicio, pos))
        if i < len(tokens) - 1:
            partes.append(" ")
            pos += 1
    return "".join(partes), spans


def find_matches(tokens, patterns, contexto_chars: int = 80) -> list[MatchResult]:
    """Encontra todas as ocorrências dos ``patterns`` na sequência de ``tokens``.

    Devolve a lista ordenada pela posição de leitura (índice da primeira palavra).
    """
    joined, spans = _build_joined(tokens)
    resultados: list[MatchResult] = []
    for termo, pattern in patterns:
        for m in pattern.finditer(joined):
            ini, fim = m.start(), m.end()
            indices = [i for i, (s, e) in enumerate(spans) if s < fim and e > ini]
            if not indices:
                continue
            ctx_ini = max(0, ini - contexto_chars)
            ctx_fim = min(len(joined), fim + contexto_chars)
            contexto = joined[ctx_ini:ctx_fim].strip()
            resultados.append(MatchResult(termo, m.group(0), contexto, indices))
    resultados.sort(key=lambda r: r.word_indices[0])
    return resultados

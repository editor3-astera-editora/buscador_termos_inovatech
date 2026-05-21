"""Geração do relatório consolidado de ocorrências em texto (.txt).

Formato: um bloco por livro, separados por uma linha de "=". Dentro de cada bloco,
o nome do arquivo e, em seguida, uma linha por ocorrência (``termo: página N``).

    ========
    livro.pdf
    Brasil: página 3
    ABNT: página 4
    ========
    outro.pdf
    Tesouro Direto: página 5
"""

from __future__ import annotations

from pathlib import Path

SEPARADOR = "========"


def _agrupar_por_livro(findings) -> dict:
    """Agrupa as ocorrências por arquivo, preservando a ordem de processamento."""
    por_livro: dict[str, list] = {}
    for finding in findings:
        por_livro.setdefault(finding.arquivo, []).append(finding)
    return por_livro


def write_txt(findings, path) -> Path:
    """Escreve o relatório em texto (UTF-8), agrupado por livro."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    linhas: list[str] = []
    for arquivo, itens in _agrupar_por_livro(findings).items():
        linhas.append(SEPARADOR)
        linhas.append(arquivo)
        linhas.extend(f"{f.termo}: página {f.pagina}" for f in itens)
    conteudo = "\n".join(linhas)
    if conteudo:
        conteudo += "\n"
    path.write_text(conteudo, encoding="utf-8")
    return path

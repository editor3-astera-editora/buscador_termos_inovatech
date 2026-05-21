"""Processamento de um PDF: localiza termos, aplica destaque + comentário e salva.

Estratégia (fonte única de verdade): para cada página obtemos as palavras com suas
posições via ``page.get_text("words")``. Reconstruímos o texto, casamos os termos
(módulo ``matcher``) e mapeamos cada ocorrência de volta para os retângulos das
palavras — usados tanto para o destaque quanto para o comentário. Assim, relatório
e marcações ficam sempre consistentes.
"""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF

from .matcher import find_matches
from .models import Finding

# Autor exibido no popup de cada comentário (campo "title"/"T" da anotação).
AUTOR_COMENTARIO = "Astera Editora"


def _page_tokens_and_rects(page) -> tuple[list[str], list]:
    """Extrai (tokens, retângulos) de uma página, na ordem de leitura."""
    words = page.get_text("words")  # (x0, y0, x1, y1, palavra, bloco, linha, n)
    tokens = [w[4] for w in words]
    rects = [fitz.Rect(w[:4]) for w in words]
    return tokens, rects


def _comentario(termo: str, pagina: int) -> str:
    return f"Palavra: {termo} | Página: {pagina}"


def process_pdf(
    caminho,
    patterns,
    contexto_chars: int = 80,
    cor=(1, 1, 0),
    saida_path=None,
) -> list[Finding]:
    """Procura os ``patterns`` no PDF, anota as ocorrências e devolve os achados.

    A cópia marcada só é gravada em ``saida_path`` se houver pelo menos uma
    ocorrência (e ``saida_path`` for informado).
    """
    caminho = Path(caminho)
    findings: list[Finding] = []
    doc = fitz.open(caminho)
    try:
        total = doc.page_count
        for numero, page in enumerate(doc, start=1):
            # Em PDFs com mais de 4 páginas, ignora as bordas (1ª, 2ª e as duas
            # últimas) — capa, sumário, ficha catalográfica, referências, etc.
            if total > 4 and (numero <= 2 or numero > total - 2):
                continue
            tokens, rects = _page_tokens_and_rects(page)
            for mr in find_matches(tokens, patterns, contexto_chars):
                page_rects = [rects[i] for i in mr.word_indices if 0 <= i < len(rects)]
                if not page_rects:
                    continue
                annot = page.add_highlight_annot(page_rects)
                annot.set_colors(stroke=tuple(cor))
                annot.set_info(
                    title=AUTOR_COMENTARIO,
                    content=_comentario(mr.termo, numero),
                )
                annot.update()
                findings.append(
                    Finding(
                        arquivo=caminho.name,
                        pagina=numero,
                        termo=mr.termo,
                        texto=mr.texto_encontrado,
                        contexto=mr.contexto,
                    )
                )
        if saida_path and findings:
            saida_path = Path(saida_path)
            saida_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(saida_path), garbage=4, deflate=True)
    finally:
        doc.close()
    return findings

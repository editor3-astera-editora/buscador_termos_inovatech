"""Fixtures de teste: gera PDFs pequenos com texto conhecido via PyMuPDF."""

from __future__ import annotations

import fitz
import pytest


def _criar_pdf(path, paginas):
    doc = fitz.open()
    for texto in paginas:
        page = doc.new_page()
        page.insert_text((72, 72), texto, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path


@pytest.fixture
def make_pdf(tmp_path):
    """Factory que cria um PDF de teste.

    Uso:
        make_pdf("uma linha")                      -> PDF de 1 página
        make_pdf(["pagina 1", "pagina 2"])         -> PDF multipágina
        make_pdf("texto", nome="meu.pdf")          -> nome de arquivo explícito
    """
    contador = {"n": 0}

    def _factory(paginas, nome=None):
        if isinstance(paginas, str):
            paginas = [paginas]
        if nome is None:
            contador["n"] += 1
            nome = f"doc_{contador['n']}.pdf"
        return _criar_pdf(tmp_path / nome, paginas)

    return _factory

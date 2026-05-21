"""Testes do processamento de PDF (destaque + comentário)."""

import fitz

from buscador.matcher import compile_patterns
from buscador.pdf_processor import process_pdf


def test_marca_e_comenta(make_pdf, tmp_path):
    pdf = make_pdf(["Documento sobre o Brasil e a Anvisa hoje."])
    patterns = compile_patterns(["Brasil", "Anvisa"], True)
    saida = tmp_path / "marcado.pdf"

    findings = process_pdf(pdf, patterns, saida_path=saida)

    assert len(findings) == 2
    assert {f.termo for f in findings} == {"Brasil", "Anvisa"}
    assert saida.exists()

    doc = fitz.open(saida)
    try:
        annots = list(doc[0].annots())
        assert len(annots) == 2
        contents = [a.info["content"] for a in annots]
        assert any("Palavra: Brasil" in c for c in contents)
        assert all("Página: 1" in c for c in contents)
        assert all("Contexto:" not in c for c in contents)
        assert all(a.info["title"] == "Astera Editora" for a in annots)
    finally:
        doc.close()


def test_sem_match_nao_gera_arquivo(make_pdf, tmp_path):
    pdf = make_pdf(["Texto qualquer sem os termos."])
    patterns = compile_patterns(["Brasil"], True)
    saida = tmp_path / "marcado.pdf"

    findings = process_pdf(pdf, patterns, saida_path=saida)

    assert findings == []
    assert not saida.exists()


def test_numero_da_pagina_correto(make_pdf):
    pdf = make_pdf(["Primeira pagina sem nada.", "Segunda pagina fala do Brasil."])
    findings = process_pdf(pdf, compile_patterns(["Brasil"], True))
    assert len(findings) == 1
    assert findings[0].pagina == 2


def test_pula_primeiras_e_ultimas_paginas(make_pdf):
    # 6 páginas com o termo em todas; só as do meio (3 e 4) devem casar.
    pdf = make_pdf(["Fala do Brasil." for _ in range(6)])
    findings = process_pdf(pdf, compile_patterns(["Brasil"], True))
    assert {f.pagina for f in findings} == {3, 4}


def test_pdf_curto_busca_inteiro(make_pdf):
    # Com 4 páginas ou menos, a regra de bordas não se aplica: busca tudo.
    pdf = make_pdf(["Fala do Brasil.", "Nada.", "Nada.", "Nada."])
    findings = process_pdf(pdf, compile_patterns(["Brasil"], True))
    assert len(findings) == 1
    assert findings[0].pagina == 1


def test_frase_em_uma_unica_anotacao(make_pdf, tmp_path):
    pdf = make_pdf(["Investir no Tesouro Direto rende bem."])
    saida = tmp_path / "m.pdf"
    findings = process_pdf(pdf, compile_patterns(["Tesouro Direto"], True), saida_path=saida)
    assert len(findings) == 1
    doc = fitz.open(saida)
    try:
        assert len(list(doc[0].annots())) == 1
    finally:
        doc.close()

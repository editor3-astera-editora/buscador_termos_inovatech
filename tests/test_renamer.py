"""Testes do renomeador de PDFs (buscador.renamer)."""

import pytest

from buscador import renamer
from buscador.renamer import limpar, nome_destino


@pytest.mark.parametrize("stem, esperado", [
    # Exemplos dados pelo usuário.
    ("370. AVALIAÇÃO ESTÉTICA_P3", (370, "Avaliação estética")),
    ("INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia", (169, "Legislacao em agrimensura")),
    # Número grudado na marca, com "1" de lote no meio (não confundir com o nº do livro).
    ("INOVATECH1_130. EPIDEMIOLOGIA VETERINÁRIA", (130, "Epidemiologia veterinária")),
    # Marca repetida + número entre as marcas.
    ("INOVA_21_INOVATECH_ELETRONICA_DIGITAL_P1", (21, "Eletronica digital")),
    # Palavra de título com "nova" dentro não pode ser comida pela marca.
    ("210. ENERGIAS RENOVÁVEIS_Redia02", (210, "Energias renováveis")),
    # "miolo" dentro de "microbiologia" não pode disparar o sufixo.
    ("INOVATECH_104. MICROBIOLOGIA APLICADA AO MEIO AMBIENTE",
     (104, "Microbiologia aplicada ao meio ambiente")),
    # validação + ponto/underscore variados.
    ("INOVATECH.12_CONTROLE_QUAL._INDUSTRIAL_validação editorial_Marcela",
     (12, "Controle qual. industrial")),
    # Marca como SUFIXO.
    ("285. AGROECOLOGIA_INOVATECH", (285, "Agroecologia")),
    # Rótulo "Livro - " no início do título.
    ("INOVATECH_137. Livro - Desenho artístico à mão livre_P1",
     (137, "Desenho artístico à mão livre")),
    # Sufixos compostos: _MIOLO_GRAFICA + data.
    ("INOVATECH_143. COMBATE E PREVENÇÃO DE INCENDIOS_MIOLO_GRÁFICA_12.05.25",
     (143, "Combate e prevenção de incendios")),
    # Sufixos encadeados _2025_P1.
    ("INOVATECH_003. ANALISE DAS DEMONSTRAÇÕES CONTÁBEIS_2025_P1",
     (3, "Analise das demonstrações contábeis")),
    # (1) parentético.
    ("INOVATECH_141. PATOLOGIAS VETERINARIAS (1)", (141, "Patologias veterinarias")),
    # Grafia alternativa da marca.
    ("INOVATECYH_438. CRIATIVIDADE STORYTELLING", (438, "Criatividade storytelling")),
])
def test_limpar_casos(stem, esperado):
    assert limpar(stem) == esperado


def test_limpar_sem_numero():
    numero, titulo = limpar("Saúde_vocal_finalizado")
    assert numero is None
    assert titulo == "Saúde vocal"
    numero, titulo = limpar("Legislação_e_normas_técnicas_de_acessibilidade_finalizado")
    assert numero is None
    assert titulo == "Legislação e normas técnicas de acessibilidade"


def test_limpar_normaliza_cedilha_combinante():
    # "C" seguido de cedilha combinante (U+0327) deve virar "ç" precomposto (NFC).
    cedilha = chr(0x0327)
    decomposto = "012. INFORMA" + "C" + cedilha + "AO"
    assert "ç" not in decomposto.lower()  # de fato veio decomposto
    numero, titulo = limpar(decomposto)
    assert numero == 12
    assert titulo == "Informaçao"  # ç precomposto
    assert cedilha not in titulo


def test_nome_destino_pad_3_digitos():
    assert nome_destino(85, "Hidrologia") == "085. Hidrologia.pdf"
    assert nome_destino(2, "Algo") == "002. Algo.pdf"
    assert nome_destino(370, "Avaliação estética") == "370. Avaliação estética.pdf"
    assert nome_destino(None, "Saúde vocal") == "Saúde vocal.pdf"


def _toca(pasta, *nomes):
    for n in nomes:
        (pasta / n).write_bytes(b"%PDF-1.4\n")


def test_planejar_sem_colisao(tmp_path):
    _toca(tmp_path,
          "370. AVALIAÇÃO ESTÉTICA_P3.pdf",
          "INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia.pdf",
          "INOVATECH 85_HIDROLOGIA_validação_Marcela.pdf")
    mudancas, sem_titulo = renamer.planejar(tmp_path)
    novos = {novo for _, novo in mudancas}
    assert "370. Avaliação estética.pdf" in novos
    assert "169. Legislacao em agrimensura.pdf" in novos
    assert "085. Hidrologia.pdf" in novos
    assert sem_titulo == []


def test_planejar_detecta_colisao(tmp_path):
    _toca(tmp_path,
          "INOVATECH_091. MICROBIOLOGIA_P1.pdf",
          "091. MICROBIOLOGIA_Redia.pdf")
    with pytest.raises(ValueError, match="colis"):
        renamer.planejar(tmp_path)


def test_planejar_ja_no_padrao_nao_muda(tmp_path):
    _toca(tmp_path, "085. Hidrologia.pdf")
    mudancas, sem_titulo = renamer.planejar(tmp_path)
    assert mudancas == []
    assert sem_titulo == []


def test_aplicar_e_desfazer_roundtrip(tmp_path):
    originais = [
        "370. AVALIAÇÃO ESTÉTICA_P3.pdf",
        "INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia.pdf",
    ]
    _toca(tmp_path, *originais)
    mudancas, _ = renamer.planejar(tmp_path)
    aplicados = renamer.aplicar(mudancas)
    nomes = {p.name for p in tmp_path.glob("*.pdf")}
    assert "370. Avaliação estética.pdf" in nomes
    assert "169. Legislacao em agrimensura.pdf" in nomes
    assert not (tmp_path / originais[0]).exists()

    previa = tmp_path / "mapa.txt"
    renamer._gravar_previa(previa, [(tmp_path / a, n) for a, n in aplicados], 2, [])
    revertidos = renamer.desfazer(tmp_path, previa)
    assert revertidos == 2
    nomes = {p.name for p in tmp_path.glob("*.pdf")}
    assert set(originais) == nomes


def test_desfazer_sem_mapa(tmp_path):
    with pytest.raises(FileNotFoundError):
        renamer.desfazer(tmp_path, tmp_path / "inexistente.txt")


def test_desfazer_pula_arquivo_ausente(tmp_path, capsys):
    previa = tmp_path / "mapa.txt"
    previa.write_text(f"# cabeçalho\nantigo.pdf{renamer.SEP}novo.pdf\n", encoding="utf-8")
    revertidos = renamer.desfazer(tmp_path, previa)
    assert revertidos == 0
    assert "pulando" in capsys.readouterr().out


def test_main_dry_run_nao_renomeia(tmp_path):
    _toca(tmp_path, "370. AVALIAÇÃO ESTÉTICA_P3.pdf")
    previa = tmp_path / "previa.txt"
    rc = renamer.main(["--input", str(tmp_path), "--previa", str(previa)])
    assert rc == 0
    assert (tmp_path / "370. AVALIAÇÃO ESTÉTICA_P3.pdf").exists()  # intacto
    assert previa.exists()
    assert "370. Avaliação estética.pdf" in previa.read_text(encoding="utf-8")


def test_main_aplicar_e_desfazer(tmp_path):
    _toca(tmp_path, "INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia.pdf")
    previa = tmp_path / "previa.txt"
    assert renamer.main(
        ["--input", str(tmp_path), "--previa", str(previa), "--aplicar"]) == 0
    assert (tmp_path / "169. Legislacao em agrimensura.pdf").exists()
    assert renamer.main(
        ["--input", str(tmp_path), "--previa", str(previa), "--desfazer"]) == 0
    assert (tmp_path / "INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia.pdf").exists()


def test_main_dry_run_trunca_listagem(tmp_path, capsys):
    nomes = [f"INOVATECH_{i:03d}. LIVRO NUMERO {i}.pdf" for i in range(1, 21)]
    _toca(tmp_path, *nomes)
    renamer.main(["--input", str(tmp_path), "--previa", str(tmp_path / "p.txt")])
    assert "(+" in capsys.readouterr().out  # listou só os primeiros e truncou


def test_main_pasta_inexistente(tmp_path):
    rc = renamer.main(["--input", str(tmp_path / "nao_existe")])
    assert rc == 2


def test_main_colisao_retorna_erro(tmp_path):
    _toca(tmp_path, "INOVATECH_091. MICROBIOLOGIA_P1.pdf", "091. MICROBIOLOGIA_Redia.pdf")
    rc = renamer.main(["--input", str(tmp_path), "--previa", str(tmp_path / "p.txt")])
    assert rc == 1

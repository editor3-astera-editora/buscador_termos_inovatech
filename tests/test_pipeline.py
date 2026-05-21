"""Testes de ponta a ponta do pipeline e da CLI."""

import shutil

from buscador import cli, pipeline
from buscador.config import Config


def _config():
    return Config.from_dict(
        {
            "termos": ["Brasil"],
            "contexto_chars": 40,
        }
    )


def _semear(make_pdf, entrada, texto, nome):
    """Cria um PDF e o coloca na pasta de entrada."""
    entrada.mkdir(parents=True, exist_ok=True)
    origem = make_pdf([texto], nome=nome)
    destino = entrada / nome
    shutil.move(str(origem), destino)
    return destino


def test_roteamento_completo(make_pdf, tmp_path):
    entrada = tmp_path / "PDFs"
    _semear(make_pdf, entrada, "Fala do Brasil aqui.", "com.pdf")
    _semear(make_pdf, entrada, "Nada relevante neste.", "sem.pdf")

    resumo = pipeline.run(_config(), base_dir=tmp_path)

    assert (tmp_path / "FEITOS" / "com.pdf").exists()
    assert (tmp_path / "SEM_PALAVRA" / "sem.pdf").exists()
    marcados = list((tmp_path / "PDF_COM_COMENTARIO").glob("*.pdf"))
    assert [p.name for p in marcados] == ["com_arquivo_marcado.pdf"]
    assert (tmp_path / "relatorio.txt").exists()
    assert resumo["com_ocorrencia"] == 1
    assert resumo["sem_ocorrencia"] == 1
    assert resumo["ocorrencias"] == 1


def test_dry_run_nao_altera_nada(make_pdf, tmp_path):
    entrada = tmp_path / "PDFs"
    _semear(make_pdf, entrada, "Fala do Brasil.", "com.pdf")

    resumo = pipeline.run(_config(), dry_run=True, base_dir=tmp_path)

    assert (entrada / "com.pdf").exists()
    assert not (tmp_path / "FEITOS").exists()
    assert not (tmp_path / "relatorio.txt").exists()
    assert resumo["com_ocorrencia"] == 1


def test_pdf_corrompido_e_contabilizado(tmp_path):
    entrada = tmp_path / "PDFs"
    entrada.mkdir()
    (entrada / "ruim.pdf").write_bytes(b"isto nao e um pdf de verdade")

    resumo = pipeline.run(_config(), base_dir=tmp_path)

    assert resumo["erros"] == 1
    assert (entrada / "ruim.pdf").exists()  # permanece na entrada


def test_listar_pdfs_pasta_inexistente(tmp_path):
    assert pipeline.listar_pdfs(tmp_path / "nao_existe") == []


def test_cli_build_parser():
    args = cli.build_parser().parse_args(["--dry-run", "-v"])
    assert args.dry_run is True
    assert args.verbose is True


def test_cli_main_dry_run(make_pdf, tmp_path):
    entrada = tmp_path / "PDFs"
    _semear(make_pdf, entrada, "Fala do Brasil.", "com.pdf")
    rc = cli.main(
        ["--config", str(tmp_path / "ausente.json"), "--base-dir", str(tmp_path), "--dry-run"]
    )
    assert rc == 0
    assert (entrada / "com.pdf").exists()

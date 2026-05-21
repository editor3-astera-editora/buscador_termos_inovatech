"""Testes da geração de relatório (.txt)."""

from buscador import report
from buscador.models import Finding


def _findings():
    return [
        Finding("a.pdf", 1, "Brasil", "Brasil", "o Brasil é"),
        Finding("a.pdf", 2, "ABNT", "ABNT", "norma ABNT define"),
        Finding("b.pdf", 5, "Anvisa", "Anvisa", "a Anvisa aprovou"),
    ]


def test_write_txt(tmp_path):
    path = report.write_txt(_findings(), tmp_path / "r.txt")
    conteudo = path.read_text(encoding="utf-8")
    assert conteudo == (
        "========\n"
        "a.pdf\n"
        "Brasil: página 1\n"
        "ABNT: página 2\n"
        "========\n"
        "b.pdf\n"
        "Anvisa: página 5\n"
    )


def test_agrupa_por_livro(tmp_path):
    # Um separador por livro distinto (2 livros -> 2 separadores).
    path = report.write_txt(_findings(), tmp_path / "r.txt")
    conteudo = path.read_text(encoding="utf-8")
    assert conteudo.count(report.SEPARADOR) == 2


def test_write_txt_vazio(tmp_path):
    path = report.write_txt([], tmp_path / "r.txt")
    assert path.read_text(encoding="utf-8") == ""


def test_cria_pasta_destino(tmp_path):
    path = report.write_txt(_findings(), tmp_path / "sub" / "r.txt")
    assert path.exists()

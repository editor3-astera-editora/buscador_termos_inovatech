"""Testes das operações de arquivo."""

from buscador import file_manager


def test_marked_output_path(tmp_path):
    orig = tmp_path / "Relatório 2025.pdf"
    orig.write_bytes(b"x")
    out = file_manager.marked_output_path(orig, tmp_path / "OUT", "_arquivo_marcado")
    assert out.name == "Relatório 2025_arquivo_marcado.pdf"
    assert out.parent.name == "OUT"


def test_move_to(tmp_path):
    orig = tmp_path / "a.pdf"
    orig.write_bytes(b"x")
    movido = file_manager.move_to(orig, tmp_path / "FEITOS")
    assert movido.exists()
    assert not orig.exists()
    assert movido.parent.name == "FEITOS"


def test_colisao_de_nome_no_move(tmp_path):
    dest = tmp_path / "OUT"
    dest.mkdir()
    (dest / "a.pdf").write_bytes(b"existente")
    orig = tmp_path / "a.pdf"
    orig.write_bytes(b"novo")
    movido = file_manager.move_to(orig, dest)
    assert movido.name == "a_1.pdf"


def test_colisao_de_nome_no_output_path(tmp_path):
    out_dir = tmp_path / "OUT"
    out_dir.mkdir()
    (out_dir / "a_arquivo_marcado.pdf").write_bytes(b"x")
    orig = tmp_path / "a.pdf"
    out = file_manager.marked_output_path(orig, out_dir, "_arquivo_marcado")
    assert out.name == "a_arquivo_marcado_1.pdf"


def test_ensure_dirs(tmp_path):
    d1 = tmp_path / "x"
    d2 = tmp_path / "y" / "z"
    file_manager.ensure_dirs(d1, d2)
    assert d1.is_dir() and d2.is_dir()

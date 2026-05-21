"""Operações de arquivo: criação de pastas, nomes de saída e movimentação."""

from __future__ import annotations

import shutil
from pathlib import Path


def ensure_dirs(*dirs) -> None:
    """Cria cada pasta informada (incluindo intermediárias), se não existir."""
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)


def _resolve_collision(destino: Path) -> Path:
    """Se ``destino`` já existir, acrescenta _1, _2, ... ao nome até ser único."""
    destino = Path(destino)
    if not destino.exists():
        return destino
    parent, stem, suffix = destino.parent, destino.stem, destino.suffix
    i = 1
    while True:
        candidato = parent / f"{stem}_{i}{suffix}"
        if not candidato.exists():
            return candidato
        i += 1


def marked_output_path(original, pasta_marcados, sufixo: str = "_arquivo_marcado") -> Path:
    """Monta o caminho da cópia marcada: ``<nome>_arquivo_marcado.pdf`` em ``pasta_marcados``."""
    original = Path(original)
    nome = f"{original.stem}{sufixo}{original.suffix}"
    return _resolve_collision(Path(pasta_marcados) / nome)


def move_to(original, destino_dir) -> Path:
    """Move ``original`` para ``destino_dir`` (criando-a), evitando sobrescrita."""
    original = Path(original)
    destino_dir = Path(destino_dir)
    destino_dir.mkdir(parents=True, exist_ok=True)
    destino = _resolve_collision(destino_dir / original.name)
    return Path(shutil.move(str(original), str(destino)))

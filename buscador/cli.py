"""Interface de linha de comando: ``python -m buscador``."""

from __future__ import annotations

import argparse
import logging
import sys

from .config import load_config
from .pipeline import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="buscador",
        description="Busca termos em PDFs, destaca/comenta as ocorrências e gera relatório.",
    )
    parser.add_argument("--config", default="config.json", help="Caminho do config.json")
    parser.add_argument("--input", default=None, help="Sobrepõe a pasta de entrada do config")
    parser.add_argument("--base-dir", default=".", help="Diretório base das pastas de saída")
    parser.add_argument(
        "--dry-run", action="store_true", help="Apenas mostra o que faria; não move nem grava"
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Log detalhado (DEBUG)")
    return parser


def _forcar_utf8() -> None:
    """Evita acentos truncados no console do Windows (puramente cosmético)."""
    for stream in ("stdout", "stderr"):
        fluxo = getattr(sys, stream, None)
        if fluxo is not None and hasattr(fluxo, "reconfigure"):
            try:
                fluxo.reconfigure(encoding="utf-8")
            except (ValueError, OSError):  # pragma: no cover
                pass


def main(argv=None) -> int:
    _forcar_utf8()
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    config = load_config(args.config)
    if args.input:
        config.pasta_entrada = args.input

    resumo = run(config, dry_run=args.dry_run, base_dir=args.base_dir)

    logging.getLogger("buscador").info(
        "Resumo: %d processado(s) | %d com ocorrência | %d sem | %d erro(s) | %d ocorrência(s).",
        resumo["processados"],
        resumo["com_ocorrencia"],
        resumo["sem_ocorrencia"],
        resumo["erros"],
        resumo["ocorrencias"],
    )
    return 0

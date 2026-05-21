"""Orquestração: varre a pasta de entrada, processa cada PDF e roteia os arquivos.

Roteamento:
  - PDF com ocorrência  -> cópia marcada em PDF_COM_COMENTARIO/, original em FEITOS/.
  - PDF sem ocorrência  -> original em SEM_PALAVRA/.
  - Erro de leitura     -> registrado em log; original permanece na entrada.
Ao final, grava o relatório consolidado em texto (.txt).
"""

from __future__ import annotations

import logging
from pathlib import Path

from . import file_manager, report
from .config import Config, load_config
from .matcher import compile_patterns
from .pdf_processor import process_pdf

logger = logging.getLogger(__name__)


def listar_pdfs(pasta) -> list[Path]:
    """Lista os arquivos .pdf (qualquer caixa) da pasta, em ordem alfabética."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return []
    return sorted(
        p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"
    )


def run(config: Config | None = None, dry_run: bool = False, base_dir=".") -> dict:
    """Executa o pipeline completo e devolve um resumo da execução."""
    if config is None:
        config = load_config()
    base = Path(base_dir)
    entrada = base / config.pasta_entrada
    feitos = base / config.pasta_feitos
    sem_palavra = base / config.pasta_sem_palavra
    marcados = base / config.pasta_marcados

    patterns = compile_patterns(config.termos, config.palavra_inteira)

    todos_findings: list = []
    resumo = {
        "processados": 0,
        "com_ocorrencia": 0,
        "sem_ocorrencia": 0,
        "erros": 0,
        "ocorrencias": 0,
    }

    if not dry_run:
        file_manager.ensure_dirs(feitos, sem_palavra, marcados)

    for pdf in listar_pdfs(entrada):
        try:
            saida = file_manager.marked_output_path(pdf, marcados, config.sufixo_saida)
            findings = process_pdf(
                pdf,
                patterns,
                contexto_chars=config.contexto_chars,
                cor=config.cor_destaque,
                saida_path=None if dry_run else saida,
            )
        except Exception as exc:  # PDF corrompido, sem permissão, etc.
            logger.error("Falha ao processar %s: %s", pdf.name, exc)
            resumo["erros"] += 1
            continue

        resumo["processados"] += 1
        todos_findings.extend(findings)
        resumo["ocorrencias"] += len(findings)

        if findings:
            resumo["com_ocorrencia"] += 1
            logger.info("%s: %d ocorrência(s) -> %s", pdf.name, len(findings), feitos.name)
            if not dry_run:
                file_manager.move_to(pdf, feitos)
        else:
            resumo["sem_ocorrencia"] += 1
            logger.info("%s: sem ocorrência -> %s", pdf.name, sem_palavra.name)
            if not dry_run:
                file_manager.move_to(pdf, sem_palavra)

    if not dry_run:
        report.write_txt(todos_findings, base / config.relatorio_txt)

    resumo["findings"] = todos_findings
    return resumo

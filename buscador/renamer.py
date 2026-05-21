"""Renomeia os PDFs para o padrão ``Número. Nome limpo.pdf``.

Os nomes originais são totalmente inconsistentes: prefixos de editora
(``INOVATECH_``, ``INOVA_``, ``IINOVATECH``, ``Inovatech.``, …), sufixos de fluxo
de trabalho (``_validação_Marcela``, ``_MIOLO_GRAFICA``, ``_Redia``, ``_P1``,
datas, ``(1)``, ``_finalizado``) e separadores misturados. Este módulo extrai o
número do livro e o título, limpa o título (1ª letra maiúscula, resto minúsculo)
e monta ``{numero:03d}. {titulo}.pdf``.

Exemplos::

    "370. AVALIAÇÃO ESTÉTICA_P3"            -> "370. Avaliação estética"
    "INOVA_169_LEGISLACAO_EM_AGRIMENSURA_Redia" -> "169. Legislacao em agrimensura"

A função :func:`limpar` é pura (só strings); a CLI cuida de prévia, renomeação
em duas fases e desfazer. Por padrão roda em *dry-run* (não renomeia).
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from .file_manager import _resolve_collision

# Marca da editora em qualquer grafia (INOVATECH, INOVA, IINOVATECH, INOVATECYH,
# INOVATEC, INOVATTECH, Inovatech…). O lookbehind impede comer palavras de título
# que contenham "nova" (ex.: RENOVÁVEIS).
MARCA = re.compile(r"(?<![A-Za-zÀ-ÿ])i{1,2}nova(?:t[a-z]*)?", re.IGNORECASE)

# Número do livro (1–3 dígitos) seguido de separador(es) e do início do título.
NUM = re.compile(r"(\d{1,3})[\.\)_\s\-]+([A-Za-zÀ-ÿ].*)$")

# Rótulo "Livro - " no início do título.
LIVRO = re.compile(r"^livro\s*-?\s*", re.IGNORECASE)

# Sufixos-lixo, sempre ancorados a um separador antes (senão "miolo" casaria
# dentro de "epideMIOLOgia") e ao fim da string. Aplicados em laço até estabilizar.
SUFIXOS = [
    r"\s*\(\d+\)\s*$",                                    # (1), (2)
    r"[_\s\.\-]+p\d+\s*$",                                # _P1 _P2 _P3
    r"[_\s\.\-]+redia\d*\s*$",                            # _Redia _Redia02
    r"[_\s]+valida[çc][ãa]o.*$",                          # _validação_Marcela / editorial / ana
    r"[_\s\.\-]+miolo.*$",                                # _MIOLO_GRAFICA (+ data)
    r"[_\s\.\-]+\d{1,2}[\.\-]\d{1,2}[\.\-]\d{2,4}\s*$",   # datas 12.05.25 / 23-02-26
    r"[_\s]+finalizado\s*$",
    r"[_\s]+novo\s*$",
    r"[_\s\.\-]+20\d{2}\s*$",                             # ano solto 2025/2026
    r"[_\s\.\-]+$",                                       # separadores residuais no fim
]

PREVIA_PADRAO = "renomear_previa.txt"
SEP = "\t"  # separador no arquivo de prévia/desfazer (nomes não contêm tab)
_TMP_SUFIXO = ".renametmp"


def _limpar_titulo(titulo: str) -> str:
    """Remove sufixos-lixo, troca ``_`` por espaço e aplica caixa de sentença."""
    mudou = True
    while mudou:
        mudou = False
        for pat in SUFIXOS:
            novo = re.sub(pat, "", titulo, flags=re.IGNORECASE)
            if novo != titulo:
                titulo, mudou = novo, True
    titulo = LIVRO.sub("", titulo)
    titulo = re.sub(r"\s+", " ", titulo.replace("_", " ")).strip(" .-")
    return titulo.capitalize()


def limpar(stem: str) -> tuple[int | None, str]:
    """Devolve ``(numero, titulo)`` a partir do nome (sem extensão).

    ``numero`` é ``None`` quando nenhum número de livro é encontrado — nesse caso
    o título é limpo a partir do nome inteiro.
    """
    stem = unicodedata.normalize("NFC", stem)
    s = MARCA.sub(" ", stem)
    m = NUM.search(s)
    if not m:
        return None, _limpar_titulo(s)
    return int(m.group(1)), _limpar_titulo(m.group(2))


def nome_destino(numero: int | None, titulo: str) -> str:
    """Monta o nome final do arquivo (com extensão ``.pdf``)."""
    if numero is None:
        return f"{titulo}.pdf"
    return f"{numero:03d}. {titulo}.pdf"


def planejar(pasta: Path) -> tuple[list[tuple[Path, str]], list[Path]]:
    """Calcula o mapa de renomeação para os ``*.pdf`` de ``pasta``.

    Devolve ``(mudancas, sem_titulo)`` onde ``mudancas`` é uma lista de
    ``(origem, novo_nome)`` apenas para arquivos cujo nome muda, e ``sem_titulo``
    lista arquivos cujo título ficou vazio após a limpeza (nada a fazer).

    Levanta ``ValueError`` se dois arquivos diferentes resultarem no mesmo nome.
    """
    mudancas: list[tuple[Path, str]] = []
    sem_titulo: list[Path] = []
    destinos: dict[str, Path] = {}
    for origem in sorted(pasta.glob("*.pdf")):
        numero, titulo = limpar(origem.stem)
        if not titulo:
            sem_titulo.append(origem)
            continue
        novo = nome_destino(numero, titulo)
        chave = novo.casefold()
        if chave in destinos:
            raise ValueError(
                f"colisão: '{origem.name}' e '{destinos[chave].name}' "
                f"gerariam o mesmo nome '{novo}'"
            )
        destinos[chave] = origem
        if novo != origem.name:
            mudancas.append((origem, novo))
    return mudancas, sem_titulo


def _gravar_previa(caminho: Path, mudancas: list[tuple[Path, str]], total: int,
                   sem_titulo: list[Path]) -> None:
    linhas = [
        "# Prévia/mapa de renomeação dos PDFs (ANTIGO<TAB>NOVO).",
        f"# Gerado em {datetime.now():%Y-%m-%d %H:%M:%S}.",
        f"# Total de PDFs: {total} | renomeados: {len(mudancas)} | "
        f"já no padrão: {total - len(mudancas) - len(sem_titulo)} | "
        f"sem título: {len(sem_titulo)}",
        "#",
    ]
    linhas += [f"{origem.name}{SEP}{novo}" for origem, novo in mudancas]
    if sem_titulo:
        linhas.append("#")
        linhas += [f"# SEM TÍTULO (inalterado): {p.name}" for p in sem_titulo]
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def aplicar(mudancas: list[tuple[Path, str]]) -> list[tuple[str, str]]:
    """Renomeia em duas fases (origem → .tmp → destino) e devolve ``(antigo, novo)``.

    A passagem por um nome temporário evita sobrescrever um arquivo de origem
    ainda não processado e contorna o sistema de arquivos *case-insensitive* do
    Windows.
    """
    temporarios: list[tuple[str, Path, str]] = []
    for origem, novo in mudancas:
        tmp = _resolve_collision(origem.with_name(origem.name + _TMP_SUFIXO))
        origem.rename(tmp)
        temporarios.append((origem.name, tmp, novo))

    aplicados: list[tuple[str, str]] = []
    for antigo, tmp, novo in temporarios:
        destino = _resolve_collision(tmp.with_name(novo))
        tmp.rename(destino)
        aplicados.append((antigo, destino.name))
    return aplicados


def desfazer(pasta: Path, previa: Path) -> int:
    """Reverte a renomeação lendo o mapa ``ANTIGO<TAB>NOVO`` de ``previa``."""
    if not previa.exists():
        raise FileNotFoundError(f"mapa não encontrado: {previa}")
    pares: list[tuple[str, str]] = []
    for linha in previa.read_text(encoding="utf-8").splitlines():
        if linha.startswith("#") or SEP not in linha:
            continue
        antigo, novo = linha.split(SEP, 1)
        pares.append((antigo, novo))

    revertidos = 0
    for antigo, novo in pares:
        atual = pasta / novo
        if not atual.exists():
            print(f"  ! pulando (não existe): {novo}")
            continue
        destino = _resolve_collision(pasta / antigo)
        atual.rename(destino)
        revertidos += 1
    return revertidos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Renomeia PDFs para 'Número. Nome limpo.pdf'."
    )
    parser.add_argument("--input", default="PDFs",
                        help="pasta com os PDFs (padrão: PDFs)")
    parser.add_argument("--aplicar", action="store_true",
                        help="executa a renomeação (sem isto, apenas mostra a prévia)")
    parser.add_argument("--desfazer", action="store_true",
                        help="reverte a última renomeação usando o mapa salvo")
    parser.add_argument("--previa", default=PREVIA_PADRAO,
                        help=f"arquivo do mapa de prévia/desfazer (padrão: {PREVIA_PADRAO})")
    args = parser.parse_args(argv)

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    pasta = Path(args.input)
    previa = Path(args.previa)
    if not pasta.is_dir():
        print(f"Pasta não encontrada: {pasta}", file=sys.stderr)
        return 2

    if args.desfazer:
        n = desfazer(pasta, previa)
        print(f"Desfeito: {n} arquivo(s) revertido(s).")
        return 0

    total = sum(1 for _ in pasta.glob("*.pdf"))
    try:
        mudancas, sem_titulo = planejar(pasta)
    except ValueError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1

    _gravar_previa(previa, mudancas, total, sem_titulo)
    print(f"PDFs: {total} | a renomear: {len(mudancas)} | "
          f"já no padrão: {total - len(mudancas) - len(sem_titulo)} | "
          f"sem título: {len(sem_titulo)}")
    print(f"Mapa salvo em: {previa}")

    if not args.aplicar:
        for origem, novo in mudancas[:15]:
            print(f"  {origem.name}  ->  {novo}")
        if len(mudancas) > 15:
            print(f"  … (+{len(mudancas) - 15}; veja o mapa completo em {previa})")
        print("\nDry-run: nada foi renomeado. Rode com --aplicar para efetivar.")
        return 0

    aplicados = aplicar(mudancas)
    _gravar_previa(previa, [(pasta / a, n) for a, n in aplicados],
                   total, sem_titulo)
    print(f"Renomeados: {len(aplicados)} arquivo(s). "
          f"Use --desfazer para reverter (mapa: {previa}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Buscador de Palavras em PDF

Automação que varre PDFs (com texto selecionável), localiza termos ligados ao
contexto brasileiro, **destaca** cada ocorrência e adiciona um **comentário**
(palavra + página). Gera também um relatório consolidado em texto (`relatorio.txt`).

## Como funciona

Para cada PDF na pasta `PDFs/`:

- **Com ocorrência** → o original é movido para `FEITOS/` e uma cópia marcada
  (`<nome>_arquivo_marcado.pdf`) é gravada em `PDF_COM_COMENTARIO/`.
- **Sem ocorrência** → o original é movido para `SEM_PALAVRA/`.
- Ao final, é gerado `relatorio.txt`, agrupado por livro: uma linha `========`,
  o nome do arquivo e, em seguida, `termo: página N` por ocorrência.

A busca é **case-insensitive** e por **palavra inteira** (ex.: `Brasil` não casa
dentro de `Brasileiro`). Frases como `Tesouro Direto` são reconhecidas mesmo com
quebra de linha entre as palavras.

A **primeira**, a **segunda** e as **duas últimas** páginas não são pesquisadas
(capa, sumário, ficha catalográfica, referências, etc.). Em PDFs com **4 páginas
ou menos** a regra é ignorada e o documento é buscado por inteiro.

## Instalação

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Uso

Coloque os PDFs em `PDFs/` e rode, na raiz do projeto:

```powershell
python -m buscador
```

Opções:

| Flag | Descrição |
|------|-----------|
| `--config CAMINHO` | Usa outro arquivo de configuração (padrão: `config.json`) |
| `--input PASTA`    | Sobrepõe a pasta de entrada |
| `--base-dir DIR`   | Diretório base das pastas de saída (padrão: `.`) |
| `--dry-run`        | Mostra o que faria, sem mover arquivos nem gravar |
| `--verbose` / `-v` | Log detalhado |

## Configuração (`config.json`)

```json
{
  "termos": ["Brasil", "Brasileiro", "Brasileiros", "Tesouro Direto", "ABNT", "Anvisa"],
  "palavra_inteira": true,
  "contexto_chars": 80,
  "sufixo_saida": "_arquivo_marcado",
  "cor_destaque": [1.0, 1.0, 0.0]
}
```

Para adicionar/remover termos, basta editar a lista `termos` — sem mexer no código.

## Testes

```powershell
pytest
```

Os testes rodam com cobertura e falham se ficar abaixo de 80%
(`--cov-fail-under=80`, configurado em `pyproject.toml`).

## Estrutura

```
buscador/
  config.py         carga do config.json (com defaults)
  matcher.py        casamento de termos (puro, sem PDF)
  pdf_processor.py  destaque + comentário via PyMuPDF
  file_manager.py   pastas, nomes e movimentação
  report.py         relatório em texto (.txt)
  pipeline.py       orquestração
  cli.py            linha de comando
```

Dependência principal: [PyMuPDF](https://pymupdf.readthedocs.io/) (licença AGPL).

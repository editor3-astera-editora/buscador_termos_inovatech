"""Testes do casamento de termos (módulo puro, sem PDF)."""

from buscador.matcher import compile_patterns, find_matches


def tokens(s):
    return s.split()


def termos(*t, palavra_inteira=True):
    return compile_patterns(list(t), palavra_inteira)


def test_case_insensitive():
    res = find_matches(tokens("o BRASIL é grande"), termos("Brasil"))
    assert len(res) == 1
    assert res[0].termo == "Brasil"
    assert res[0].texto_encontrado == "BRASIL"


def test_palavra_inteira_nao_casa_substring():
    res = find_matches(tokens("um Brasileiro qualquer"), termos("Brasil"))
    assert res == []


def test_substring_quando_desligado():
    res = find_matches(tokens("um Brasileiro qualquer"), termos("Brasil", palavra_inteira=False))
    assert len(res) == 1


def test_frase_multipalavra():
    res = find_matches(tokens("investir no Tesouro Direto hoje"), termos("Tesouro Direto"))
    assert len(res) == 1
    assert res[0].word_indices == [2, 3]


def test_pontuacao_colada_nao_quebra():
    res = find_matches(tokens("amo o Brasil, muito"), termos("Brasil"))
    assert len(res) == 1


def test_contexto_inclui_termo():
    res = find_matches(tokens("norma da ABNT define algo"), termos("ABNT"), contexto_chars=5)
    assert "ABNT" in res[0].contexto


def test_multiplas_ocorrencias():
    res = find_matches(tokens("Brasil e Brasil de novo"), termos("Brasil"))
    assert len(res) == 2


def test_sem_match_lista_vazia():
    assert find_matches(tokens("nada relevante aqui"), termos("Anvisa")) == []


def test_termos_vazios_sao_ignorados():
    patterns = compile_patterns(["", "   ", None, "Brasil"], True)
    assert len(patterns) == 1
    assert patterns[0][0] == "Brasil"


def test_resultado_em_ordem_de_leitura():
    res = find_matches(tokens("primeiro Brasil depois Anvisa"), termos("Anvisa", "Brasil"))
    assert [r.termo for r in res] == ["Brasil", "Anvisa"]


def test_tokens_vazios():
    assert find_matches([], termos("Brasil")) == []

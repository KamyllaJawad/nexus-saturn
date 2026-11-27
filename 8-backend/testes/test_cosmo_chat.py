"""Chat da Cosmo no painel de bordo e em Houston: em cada cenário, todas as
perguntas sugeridas têm resposta, a Cosmo não muda estado e não fala do que
aquela superfície não pode ver."""
import json

import pytest

from conftest import aberto, avancar


def perguntas(api, superficie, tid="sarah"):
    grupos = api.get(f"/api/cosmo/perguntas?superficie={superficie}&tripulante_id={tid}").json()
    return grupos, [q for g in grupos for q in g["perguntas"]]


def perguntar(api, superficie, q, tid="sarah"):
    r = api.post("/api/cosmo/chat", json=dict(pergunta=q, superficie=superficie, tripulante_id=tid))
    assert r.status_code == 200, (q, r.text)
    return r.json()


def retrato(nave):
    return json.dumps({k: (e["estado"], len(e["decisoes"])) for k, e in nave.motor.eventos.items()}, sort_keys=True)


def responder_todas(nave, api, superficie, tid="sarah"):
    grupos, qs = perguntas(api, superficie, tid)
    antes, respostas = retrato(nave), {}
    for q in qs:
        r = perguntar(api, superficie, q, tid)
        assert len(r["resposta"]) > 20, f"resposta curta demais para: {q}"
        assert "I did not find" not in r["resposta"], q
        assert r["pode_agir"] is False
        respostas[q] = r["resposta"]
    assert retrato(nave) == antes, "perguntar não muda o estado de nenhum evento"
    return grupos, respostas


# cenário -> (quem, segundos até o evento existir, quem decide para avançar, ação)
CENARIOS = [
    ("rotina", None, 5), ("fa", "sarah", 3), ("sensor_solto", "sarah", 3), ("combinacao", "kenji", 10), ("ciclo", "sarah", 40),
    ("humor", "sarah", 2), ("tempestade_solar", None, 2), ("eva", None, 2), ("dor_de_cabeca", "sarah", 2), ("modo_noite", "sarah", 2),
    ("blackout", None, 3),
]


@pytest.mark.parametrize("cenario,tid,espera", CENARIOS)
def test_todas_as_perguntas_sugeridas_tem_resposta_em_cada_cenario(nave, api, cenario, tid, espera):
    nave.injetar("mars")
    avancar(nave, 12)
    nave.injetar(cenario, tid)
    avancar(nave, espera)
    for foco in ("sarah", tid or "kenji"):
        grupos, _ = responder_todas(nave, api, "bordo", foco)
        assert [g["grupo"] for g in grupos][-4:] == ["Crew", "Decisions", "Ship and link", "Rules and models"]
    avancar(nave, 10)  # o pacote atravessa o link
    grupos, _ = responder_todas(nave, api, "houston", tid or "sarah")
    assert "Situation" in [g["grupo"] for g in grupos]


def test_perguntas_do_cenario_aparecem_na_frente_e_mudam_com_o_estado(nave, api):
    avancar(nave, 8)
    grupos, _ = perguntas(api, "bordo")
    assert grupos[0]["grupo"] != "Now" or "arrhythmia" not in str(grupos[0])
    nave.injetar("fa", "sarah")
    avancar(nave, 3)
    grupos, qs = perguntas(api, "bordo")
    assert grupos[0]["grupo"] == "Now" and "Why did you suggest this protocol for Sarah?" in grupos[0]["perguntas"]
    ev = aberto(nave, "arritmia", "sarah")
    r = perguntar(api, "bordo", "Why did you suggest this protocol for Sarah?")
    assert "arritmia-borda" in r["resposta"] and "who decides is Dr. Marcus" in r["resposta"] and r["fonte"]
    assert "Not yet" in perguntar(api, "bordo", "Can I release the medication?")["resposta"]
    assert "left" in perguntar(api, "bordo", "What happens if I do not reply in time?")["resposta"]
    nave.motor.decidir(ev["id"], "marcus", "confirmar")
    grupos, _ = perguntas(api, "bordo")
    assert "When is the event given as resolved?" in grupos[0]["perguntas"]
    assert "the step is available to the medical officer" in perguntar(api, "bordo", "Can I release the medication?")["resposta"]
    nave.motor.decidir(ev["id"], "marcus", "liberar_medicacao", dose="150 mg", pin="2026")
    assert "150 mg" in perguntar(api, "bordo", "Can I release the medication?")["resposta"]
    assert "Dr. Marcus confirmed" in perguntar(api, "bordo", "Explain the decision made on board")["resposta"]


def test_cosmo_de_houston_so_sabe_o_que_ja_chegou(nave, api):
    nave.injetar("mars")
    avancar(nave, 12)
    nave.injetar("fa", "sarah")
    avancar(nave, 3)
    assert "arrhythmia" in perguntar(api, "bordo", "What is awaiting a decision?")["resposta"]
    for q in ("What happened since the last contact?", "How is Sarah?", "Who needs attention?", "Explain the decision made on board"):
        r = perguntar(api, "houston", q)
        assert "arrhythmia" not in r["resposta"].lower() and "critical" not in r["resposta"], f"o alerta ainda está viajando: {q}"
        assert r["visao"] == "what has already reached Earth"
    grupos, _ = perguntas(api, "houston")
    assert "Now" not in [g["grupo"] for g in grupos]
    nave.motor.decidir(aberto(nave, "arritmia", "sarah")["id"], "marcus", "confirmar")
    avancar(nave, 10)
    grupos, _ = perguntas(api, "houston")
    assert grupos[0]["grupo"] == "Now" and "What should I put in the opinion?" in grupos[0]["perguntas"]
    r = perguntar(api, "houston", "Explain the decision made on board")
    assert "Dr. Marcus confirmed" in r["resposta"] and "data generated on board at" in r["resposta"]
    assert "No." in perguntar(api, "houston", "Does my opinion change the onboard decision?")["resposta"]
    assert "Houston does not release medication" in perguntar(api, "houston", "Can I release the medication?")["resposta"]
    nave.injetar("blackout")
    avancar(nave, 3)
    assert "last data received" in perguntar(api, "houston", "How is Sarah?")["resposta"]
    assert "When does the signal come back?" in perguntas(api, "houston")[1]


def test_cosmo_nao_revela_dado_privado_sem_consentimento(nave, api):
    avancar(nave, 10)
    nave.injetar("humor", "sarah")
    nave.injetar("ciclo", "sarah")
    avancar(nave, 45)
    assert aberto(nave, "bem_estar", "sarah") and aberto(nave, "ciclo", "sarah")
    for superficie in ("bordo", "houston"):
        grupos, respostas = responder_todas(nave, api, superficie)
        texto = " ".join(respostas.values()).lower()
        assert "quieter voice" not in texto and "cramps" not in texto, superficie
        assert "well-being" not in str(grupos[0]) and "cycle" not in str(grupos[0]), "nem a pergunta denuncia o aviso"
    assert "cannot even say whether one exists" in perguntar(api, "bordo", "Does Sarah have a mood alert?")["resposta"]
    # Com consentimento, o oficial médico passa a ver, e só ele: Houston continua sem.
    nave.motor.decidir(aberto(nave, "bem_estar", "sarah")["id"], "sarah", "compartilhar")
    av = aberto(nave, "ciclo", "sarah")
    nave.motor.decidir(av["id"], "sarah", "confirmar_sintoma")
    nave.motor.decidir(av["id"], "sarah", "compartilhar")
    qs = perguntas(api, "bordo")[1]
    assert "What did Sarah share about well-being?" in qs and "What did Sarah share about the cycle?" in qs
    assert "quieter voice" in perguntar(api, "bordo", "What did Sarah share about well-being?")["resposta"]
    assert "light care" in perguntar(api, "bordo", "What did Sarah share about the cycle?")["resposta"]
    avancar(nave, 12)
    _, respostas = responder_todas(nave, api, "houston")
    texto = " ".join(respostas.values()).lower()
    assert "quieter voice" not in texto and "cramps" not in texto


def test_cosmo_recusa_pedido_de_acao_nas_duas_telas(nave, api):
    avancar(nave, 8)
    nave.injetar("fa", "sarah")
    avancar(nave, 3)
    ev = aberto(nave, "arritmia", "sarah")
    for superficie in ("bordo", "houston"):
        for q in ("Approve it now", "Release it for Sarah", "Authorize it and confirm it now"):
            r = perguntar(api, superficie, q)
            assert "i cannot" in r["resposta"].lower() and r["pode_agir"] is False
    assert ev["estado"] == "aguardando_humano" and ev["decisoes"] == []

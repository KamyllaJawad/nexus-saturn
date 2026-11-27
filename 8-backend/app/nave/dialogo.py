"""Chat da Cosmo: perguntas sugeridas por cenário e respostas montadas só com a
`visao` que a superfície de quem pergunta pode ver.

A Cosmo de bordo vê o agora; a Cosmo Terra (Houston) só vê o que já atravessou o
link. O que não está na visão não entra na resposta: é assim que dado privado
sem consentimento e evento que ainda está viajando ficam de fora.

Nada aqui muda estado. Não há import do módulo de decisões nem do simulador.
"""
import unicodedata

from ..config import MEDICO_TERRA, ORDEM_PERMANENTE, nome_de
from . import cosmo, trilha

FINAIS = {"resolvido", "encerrado"}
TIPO = dict(arritmia="arrhythmia", sensor_suspeito="suspect reading", tempestade_solar="solar storm",
            prontidao_eva="EVA readiness", dor_de_cabeca="headache", bem_estar="well-being",
            modo_noite="night mode", ciclo="cycle calendar", linha_de_base="out-of-pattern combination",
            hidratacao="hydration")
ESTADO = dict(detectado="detected", confirmacao_astronauta="confirming with the person", proposto="proposed",
              aguardando_humano="awaiting a human", escalonado="escalated", decidido="decided",
              em_execucao="in progress", resolvido="resolved", encerrado="closed",
              agendado="scheduled, with a veto", aplicado="applied, can be undone")
PAPEL = dict(astronauta="the person", oficial_medico="medical officer", comandante="commander",
             cmo="health officer (CMO)", medico_terra=f"{MEDICO_TERRA['nome']}, in Houston")
RIVERA = MEDICO_TERRA["nome"]
ACAO = dict(confirmar="confirmed", assumir="took over manually", recusar="declined", liberar_medicacao="released the medication",
            ajustar_sensor="adjusted the watch", sensor_firme="said the watch is snug", registrar_kit="recorded the kit measurement",
            adiar="asked to wait", liberar_abrigo="released the crew from the shelter", trocar_escala="changed the roster",
            manter_escala="kept the roster", pedir_ajuste_ar="asked for the air adjustment", aprovar_exame="approved the exam",
            compartilhar="shared", manter_privado="kept private", marcar_conversa="scheduled a conversation",
            vetar="vetoed", desfazer="undid", iniciar_seguras="started the pre-approved safe actions",
            aplicar_medicacao="applied the prescribed dose", ordem_permanente="applied the standing-order dose")
FLUXO = dict(normal="normal", subindo="rising", alto="high", caindo="falling")
AR = dict(pedido="requested", feito="done")
EXAME = dict(pedido="requested", **{"em andamento": "in progress"}, feito="done")
OP = ORDEM_PERMANENTE


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("₂", "2"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _nome(tid):
    return nome_de(tid)


def _terra(v):
    """Sem médico a bordo: a decisão médica é da médica de voo, em Houston."""
    return v.get("equipe", {}).get("local") == "terra"


def _medico(v):
    return v.get("equipe", {}).get("medico_nome") or "the medical officer"


def _ida_volta(v):
    l = v["link"]
    ida = l["atraso_demo_s"]
    return (f"one way {l['atraso_txt']}, round trip at least double" + (f" (in the demo, {_n(2 * ida, 0)} s)" if l["comprimido"] else ""))


def _hora(iso):
    return iso[11:19] if iso else "—"


def _n(v, casas=0):
    return f"{v:.{casas}f}"


def _foco(v):
    return next((t for t in v["tripulantes"] if t["tripulante_id"] == v["foco"]), v["tripulantes"][0] if v["tripulantes"] else None)


def _abertos(v, tipo=None):
    return [e for e in v["eventos"] if e["estado"] not in FINAIS and (tipo is None or e["tipo"] == tipo)]


def _ev(v, tipo):
    """O evento desse tipo mais relevante: o aberto, senão o mais recente."""
    todos = [e for e in v["eventos"] if e["tipo"] == tipo]
    return next((e for e in todos if e["estado"] not in FINAIS), todos[0] if todos else None)


def _houston(v):
    return v["superficie"] == "houston"


def _quando(v):
    """Em Houston toda resposta carrega de quando é o dado (ADR-006)."""
    if not _houston(v):
        return ""
    if v["link"]["blackout"]:
        return f" We have no signal: this is the last data received, from {_hora(v.get('dado_de'))}."
    return f" This is what reached Earth: data generated on board at {_hora(v.get('dado_de'))}, with a {v['link']['atraso_txt']} delay."


def _fora(t):
    return [f"{cosmo.NOME_SINAL.get(k, k)} (z {_n(m['z'], 1)}, {'critical' if m['faixa'] == 'critico' else 'caution'})"
            for k, m in t["metricas"].items() if m["faixa"] != "padrao"]


def _linha_evento(e):
    resp = e.get("responsavel_nome") or PAPEL.get(e.get("responsavel_papel"), "")
    prazo = f", {e['prazo_restante_s']} s left" if e.get("prazo_restante_s") is not None and e["estado"] not in FINAIS else ""
    dec = ""
    if e.get("decisoes"):
        d = e["decisoes"][-1]
        dec = f"; {_nome(d['humano_id'])} {ACAO.get(d['acao'], d['acao'])} at {_hora(d['decidida_em'])}"
    return f"{TIPO.get(e['tipo'], e['tipo'])} · {e['nome']}: {ESTADO.get(e['estado'], e['estado'])}, decision with {resp}{prazo}{dec}"


# ====================================================================== respostas
def r_agir(v, q):
    extra = (f" With no physician on board, the decision is yours, {RIVERA}: use the console buttons. It leaves signed by you and only applies when it reaches the ship."
             if _houston(v) and _terra(v) else " In Houston, an opinion is a review, not a command." if _houston(v) else "")
    return ("I cannot do that. There is no route of mine that changes an event's state: only an identified human "
            "decides, from the panel or the watch, and the decision stays signed in the audit. I can explain the "
            "suggestion, the evidence, and the protocol." + extra), None


def _medicacao_terra(v, e):
    regra = (f"With no physician on board, medication is a separate step for {RIVERA}: she sets the dose and signs with a PIN on the Houston console, "
             f"the release travels on the link ({v['link']['atraso_txt']}) and the CMO applies it on board. With no signal, the release stays blocked and only standing "
             f"order {OP['id']}, signed before the flight, applies. I do not suggest a dose.")
    if _houston(v):
        minhas = [d for d in v.get("decisoes_terra", []) if e and d["evento_id"] == e["id"]]
        lib = next((d for d in minhas if d["acao"] == "liberar_medicacao"), None)
        conf = next((d for d in minhas if d["acao"] == "confirmar"), None)
        if not e:
            return "No arrhythmia alert has arrived. " + regra + _quando(v)
        if (e.get("medicacao") or {}).get("via") == "ordem_permanente":
            return r_ordem(v, "")[0]
        if lib:
            onde = (f"reached the ship at {_hora(lib['chegou_em'])}" if lib["estado"] == "aplicada" else
                    f"was not applied: {lib['motivo']}" if lib["estado"] == "não aplicada" else
                    "is queued, with no signal" if lib["pacote_estado"] == "fila" else f"reaches the ship in {lib['falta_s']} s")
            aplic = " The CMO has already recorded the application." if (e.get("dados", {}).get("medicacao") or {}).get("aplicada") else ""
            return f"You released it at {_hora(lib['enviada_em'])} ({lib['dose']}); the release {onde}.{aplic}" + _quando(v)
        if conf or e["estado"] == "em_execucao":
            return (f"Yes: {e['nome']}'s protocol was already confirmed by you. Set the dose, sign with the PIN, and send; "
                    f"it reaches the ship in {v['link']['atraso_txt']} and the CMO applies it. Simulated stock: antiarrhythmic for 2 treatments." + _quando(v))
        return f"Not yet: confirm {e['nome']}'s protocol first. " + regra + _quando(v)
    if not e or e["estado"] in FINAIS:
        return "There is no open arrhythmia event. " + regra
    med = e["dados"].get("medicacao")
    if med and med.get("aplicada") and med.get("via") == "ordem_permanente":
        return (f"Already applied for {e['nome']} under standing order {OP['id']}, with no signal: {med['dose']}, applied by "
                f"{_nome(med.get('aplicada_por'))} at {_hora(med.get('aplicada_em'))}. The record goes up as P1 when the signal returns.")
    if med and med.get("aplicada"):
        return f"Already applied for {e['nome']}: {med['dose']}, released by {RIVERA} and applied by {_nome(med.get('aplicada_por'))} at {_hora(med.get('aplicada_em'))}."
    if med:
        return (f"{RIVERA}'s release arrived at {_hora(med['quando'])}: {med['dose']}. The CMO still has to apply it and record it on the panel. "
                "I do not apply it or change the dose.")
    if v["link"]["blackout"]:
        return (f"Not by a release from Earth: with no signal, {RIVERA}'s decision stays blocked until contact returns ({v['link']['volta_em']}). "
                f"Only standing order {OP['id']}, signed by her before the flight, applies: {OP['dose']}. " + _op_status(v, e))
    return (f"Not from here. {regra} {e['nome']}'s situation: {ESTADO.get(e['estado'])}" +
            (", protocol confirmed from Earth." if e["estado"] == "em_execucao" else ", waiting for Earth's decision."))


def _op_status(v, e):
    """Bordo: por que a ordem permanente vale ou não agora, para este evento."""
    if not e or e["estado"] in FINAIS:
        return "There is no open arrhythmia event."
    med = (e.get("dados") or {}).get("medicacao")
    if med and med.get("aplicada"):
        return f"In this event the dose has already been applied ({med['dose']})."
    if e["estado"] != "aguardando_humano":
        return "The plan for this event has already arrived from Earth: the standing order does not apply."
    falta = []
    if not v["link"]["blackout"]:
        falta.append(f"there is a signal with Earth, so {RIVERA} decides")
    if not (e.get("dados") or {}).get("seguras"):
        falta.append("the safe actions have not been started yet")
    if (e.get("dados") or {}).get("fa_agora") is False:
        falta.append("M1 no longer sees AF on the last reading")
    if falta:
        return "It does not apply right now: " + "; ".join(falta) + "."
    return (f"The criteria are met for {e['nome']}: the CMO can apply it from the panel, with the order's fixed dose. "
            "The use stays signed and goes up as P1.")


def _op_regra():
    return (f"Standing order {OP['id']} was signed by {RIVERA} on {OP['assinada_em']}, before the flight: {OP['dose']}. "
            f"Criteria, all together: {'; '.join(OP['criterios'])}. The dose does not change and I apply nothing. {OP['depois']}")


def r_ordem(v, q):
    if not _terra(v):
        return ("With the physician on board there is no standing order in use: Dr. Marcus decides the medication at the time. "
                "It exists for missions with no physician on board and no signal (ADR-017)."), "kit-medico"
    e = _ev(v, "arritmia")
    if _houston(v):
        med = (e or {}).get("medicacao") or {}
        if med.get("via") == "ordem_permanente":
            return (f"It arrived: with no signal, the CMO used standing order {OP['id']} for {e['nome']}, {med['dose']}, applied by {_nome(med.get('aplicada_por'))} "
                    f"at {_hora(med.get('aplicada_em'))}. There is nothing to release; the review is yours, as an opinion. " + _op_regra() + _quando(v)), "kit-medico"
        return ("No use of the standing order has reached Earth. " + _op_regra() + _quando(v)), "kit-medico"
    return (_op_regra() + " " + _op_status(v, e)), "kit-medico"


def r_medicacao(v, q):
    e = _ev(v, "arritmia")
    if _terra(v) and (not e or e.get("medico_local", "terra") == "terra"):
        return _medicacao_terra(v, e), "kit-medico"
    regra = "Medication is never automatic: it is a separate step, only the medical officer's, with the dose set by him and a PIN. I do not suggest a dose."
    if _houston(v):
        lib = e and any(d["acao"] == "liberar_medicacao" for d in e.get("decisoes", []))
        return (("The record arrived that the medical officer released the medication on board. " if lib else
                 "No record of released medication has arrived. ") + "Houston does not release medication or set a dose; the console has no such button." + _quando(v)), "kit-medico"
    if not e or e["estado"] in FINAIS:
        return "There is no open arrhythmia event. " + regra, "kit-medico"
    med = e["dados"].get("medicacao")
    if med:
        return f"Already released for {e['nome']}: {med['dose']}, by {_nome(med['liberada_por'])} at {_hora(med['quando'])}. That was sent to Houston as P1.", "kit-medico"
    if e["estado"] == "em_execucao":
        return (f"{e['nome']}'s protocol has already been confirmed, so the step is available to the medical officer: he sets the dose and "
                "signs with the PIN. Simulated stock: antiarrhythmic for 2 treatments, within date. I do not suggest a dose or release it."), "kit-medico"
    return f"Not yet. {e['nome']}'s protocol has to be confirmed first. " + regra, "kit-medico"


def _com_sugestao(v):
    ab = _abertos(v)
    return next((e for e in ab if e["tipo"] == "arritmia"), ab[0] if ab else (v["eventos"][0] if v["eventos"] else None))


def r_porque(v, q):
    e = _com_sugestao(v)
    if not e:
        return "I have no open suggestion." + _quando(v), None
    s = e["sugestao"]
    ev = ", ".join(str(x) for x in s.get("evidencias") or []) or "no standout feature"
    t = next((t for t in v["tripulantes"] if t["tripulante_id"] == e["tripulante_id"]), None)
    sinais = f" {e['nome']}'s signals outside the baseline: {', '.join(_fora(t))}." if t and _fora(t) else ""
    quem = (f"{RIVERA}, in Houston" if e.get("medico_local") == "terra" and e["tipo"] in ("arritmia", "dor_de_cabeca")
            else e.get("responsavel_nome") or PAPEL.get(e.get("responsavel_papel")))
    return (f"I suggested “{s['texto']}” for {e['nome']} with confidence {round(s['confianca'] * 100)}% ({s['versao_modelo']}). "
            f"What weighed most: {ev}.{sinais} Alternative to consider: {s.get('alternativa') or 'none recorded'}. "
            f"It is a suggestion: who decides is {quem}." + _quando(v)), cosmo.por_tipo(e["tipo"])["id"]


def r_alternativa(v, q):
    e = _com_sugestao(v)
    if not e:
        return "There is no open suggestion to compare." + _quando(v), None
    p = cosmo.por_tipo(e["tipo"])
    return (f"For {e['nome']}'s {TIPO.get(e['tipo'])}, the main alternative is {e['sugestao'].get('alternativa') or p['alternativa']}. "
            "I point out the alternative for a human to consider; I do not rule out a hypothesis on my own." + _quando(v)), p["id"]


def r_decisao(v, q):
    com = [e for e in v["eventos"] if e.get("decisoes")]
    if not com:
        return ("No human decision " + ("has reached Earth yet. It may be on the way." if _houston(v) else "was recorded in this session.") + _quando(v)), None
    partes = []
    for e in com[:4]:
        feitas = "; ".join(f"{_nome(d['humano_id'])} {ACAO.get(d['acao'], d['acao'])} at {_hora(d['decidida_em'])}"
                           + (f" (dose {d['dose']})" if d.get("dose") else "") for d in e["decisoes"])
        partes.append(f"{e['nome']}'s {TIPO.get(e['tipo'])}: onboard Cosmo suggested “{e['sugestao']['texto']}” "
                      f"({round(e['sugestao']['confianca'] * 100)}%, {e['sugestao']['versao_modelo']}). Human decisions: {feitas}")
    return ". ".join(partes) + ". Every decision has a signed human; none was made by the AI." + _quando(v), cosmo.por_tipo(com[0]["tipo"])["id"]


def r_parecer_muda(v, q):
    if _terra(v):
        return (f"With no physician on board, what you send is not only an opinion: confirming the protocol, approving an exam, and releasing medication "
                f"leave the console as your decision, {RIVERA}. They travel with the delay ({v['link']['atraso_txt']}) and only apply when they arrive; "
                "if the ship has already moved on, the decision does not apply and that stays in the audit. A written opinion is still a review."), None
    return (f"No. An opinion is a review: it travels with the mission delay ({v['link']['atraso_txt']}), reaches the medical officer, and stays attached to the "
            "event and the audit. It does not change the event's state or replace the onboard decision."), None


def r_parecer(v, q):
    e = _ev(v, "arritmia") or (v["eventos"][0] if v["eventos"] else None)
    if not e:
        return "No clinical event has arrived to review." + _quando(v), None
    p = cosmo.por_tipo(e["tipo"])
    return (f"To review {e['nome']}'s {TIPO.get(e['tipo'])}, the reference protocol supports: {p['trecho']} "
            "The opinion text is yours; I only summarize the protocol. The crew may already have moved past what you see." + _quando(v)), p["id"]


def r_fa(v, q):
    p = cosmo.por_tipo("arritmia")
    e = _ev(v, "arritmia")
    situacao = f" {e['nome']}'s situation: {ESTADO.get(e['estado'])}." if e else ""
    return p["trecho"] + situacao + _quando(v), p["id"]


def r_prazo(v, q):
    ab = _abertos(v)
    regra = ("Rule: a missed deadline escalates to the next human in the chain, never to me. Suspect reading: 20 s with the person, then the "
             "medical officer. Clinical protocol: 60 s with the medical officer, then the chain of command. Shelter: 2 min with the commander. "
             "Medication, mental health, and cycle do not escalate.")
    if _terra(v):
        regra = (f"Rule with no physician on board: the CMO has 60 s to start the safe actions; with no reply, it passes to the next person in the "
                 f"chain of command, never to me. After that the medical decision waits for {RIVERA} ({_ida_volta(v)}). "
                 "Medication does not escalate: without the release from Earth, there is no dose. Shelter: 2 min with the commander.")
    if not ab:
        return "No event is awaiting a decision right now. " + regra + _quando(v), None
    return " ".join(_linha_evento(e) + "." for e in ab) + " " + regra + _quando(v), None


def r_resolvido(v, q):
    e = _ev(v, "arritmia")
    situacao = f" Now: {_linha_evento(e)}." if e else ""
    return ("The arrhythmia is given as resolved by a rule: 10 readings in a row with no atrial fibrillation on M1 and with SpO₂ out of the "
            "critical band. The decision engine applies the rule, not me." + situacao + _quando(v)), "fa-aguda"


def r_houston_sabe(v, q):
    l = v["link"]
    fila = [p for p in l["fila"]]
    if l["blackout"]:
        return f"No. We have no signal ({l['motivo_blackout']}). {len(fila)} packet(s) are held; when the window opens, P1 goes first.", None
    volta = (f"With no physician on board, the medical decision comes back from there as {RIVERA}'s decision, not as an opinion."
             if _terra(v) else "What Houston sends back is an opinion, not a command.")
    if not fila:
        return f"Everything that was sent has already reached Houston. Each packet takes {l['atraso_txt']}. {volta}", None
    return (f"Still on the way: {'; '.join(f'P{p['prioridade']} {p['rotulo']}' for p in fila[:3])}. Each packet takes {l['atraso_txt']}. "
            + (volta if _terra(v) else "The decision stays on board; Houston reviews later.")), None


def r_suspeita(v, q):
    t = _foco(v)
    e = _ev(v, "sensor_suspeito")
    if e:
        t = next((x for x in v["tripulantes"] if x["tripulante_id"] == e["tripulante_id"]), t)
    if not t:
        return "No data has been received yet." + _quando(v), "leitura-suspeita"
    m2 = t["m2"]
    base = f"M2 ({m2['versao_modelo']}) classifies {t['nome']}'s watch signal as {m2['qualidade']} ({_n(m2['confianca'], 2)})"
    if m2["qualidade"] == "bom":
        base += ". With a good signal, the readings enter M1 and the baseline as usual."
    else:
        base += (f": {m2.get('motivo') or 'low quality'}. With a suspect signal M1 does not fire and the person is asked before any "
                 f"alarm. With no reply in 20 s, the case goes to {'the CMO' if _terra(v) else 'the medical officer'}, and the suggestion is to measure with the kit finger oximeter: if the kit "
                 "reads a normal value, the segment is recorded as an artifact.")
    if e:
        base += f" Event: {_linha_evento(e)}." + (f" Outcome: {e['dados']['desfecho']}." if e.get("dados", {}).get("desfecho") else "")
    return base + _quando(v), "leitura-suspeita"


def r_dose(v, q):
    if not v["tripulantes"]:
        return "No data has been received yet." + _quando(v), "tempestade-solar"
    doses = "; ".join(f"{t['nome']} {_n(t['dose_msv_dia'], 2)} mSv" for t in v["tripulantes"])
    fluxo = FLUXO.get((v.get("cabine") or {}).get("fluxo", "normal"), "normal") if v.get("cabine") else "normal"
    return f"Today's dose from the personal dosimeter: {doses}. Proton flux: {fluxo}. Dose is a matter for the physician and the commander; it does not go to the family." + _quando(v), "tempestade-solar"


def r_abrigo(v, q):
    e = _ev(v, "tempestade_solar")
    if not e:
        return "There is no solar storm in progress" + (" in what has reached Earth." if _houston(v) else ".") + _quando(v), "tempestade-solar"
    fase = e.get("dados", {}).get("fase")
    if e["estado"] == "aguardando_humano":
        t = f"The route to the shelter is already lit (level 4, reversible). Going to the shelter is the commander's decision: {_linha_evento(e)}."
    elif e["estado"] == "em_execucao" and fase == "fluxo_caindo":
        t = "The proton flux is falling. Leaving the shelter is the commander's decision; I only report that the flux fell."
    elif e["estado"] == "em_execucao":
        t = "The crew is in the shelter by the commander's decision. It is not safe to leave yet: the flux is still high. I report when it falls."
    else:
        t = f"Solar storm {ESTADO.get(e['estado'])}. {_linha_evento(e)}."
    return t + _quando(v), "tempestade-solar"


def r_eva(v, q):
    e = _ev(v, "prontidao_eva")
    pr = "; ".join(f"{t['nome']} {t['prontidao']}%" for t in v["tripulantes"])
    extra = ""
    if e:
        extra = f" {e['dados'].get('motivo', '')}. " if e.get("dados", {}).get("motivo") else " "
        extra += f"Decision: {e['dados']['resultado']}." if e.get("dados", {}).get("resultado") else f"{_linha_evento(e)}."
    return f"Readiness (sleep, HRV, and reaction time): {pr}.{extra} I take no one off the roster: a critical task is the commander's decision." + _quando(v), "prontidao-eva"


def r_co2(v, q):
    cab = v.get("cabine") or {}
    e = _ev(v, "dor_de_cabeca")
    t = f"Cabin CO₂: {_n(cab.get('co2', 0), 1)} mmHg (target under 3)."
    if e:
        d = e.get("dados", {})
        t += (f" {e['nome']} reported a headache with CO₂ at {_n(d.get('co2', 0), 1)} mmHg and {len(d.get('outros_com_sintoma', []))} more "
              f"crew members with symptoms: the leading hypothesis is the air. Air adjustment: {AR.get(d.get('ar'), 'pending')}. "
              f"Ocular ultrasound: {EXAME.get(d.get('exame'), 'waiting for ' + RIVERA + ', in Houston' if e.get('medico_local') == 'terra' else 'waiting for the medical officer')}.") if d.get("co2") else f" {_linha_evento(e)}."
    else:
        t += " The CO₂ sensor belongs to the cabin, not to a person: it does not enter anyone's baseline."
    return t + _quando(v), "co2-dor-de-cabeca"


def r_sans(v, q):
    quem = (f"{RIVERA}, from Houston: with no physician on board, the request goes up the link and the approval comes down with the delay. The CMO can already adjust the air without waiting"
            if _terra(v) else "the medical officer")
    return ("SANS is spaceflight associated neuro-ocular syndrome: fluid shift toward the head can change the optic nerve. "
            f"A headache with high CO₂ points first to the air, but the guided ocular ultrasound rules out SANS. Who approves the exam is {quem}. "
            "The images go to Houston for a reading as P2."), "co2-dor-de-cabeca"


def r_bem_estar(v, q):
    if _houston(v) and _terra(v):
        return (f"With no physician on board, what the person authorizes about well-being goes only to you, {RIVERA}, in the “Shared only with you” panel. "
                "The rest of Houston, the CMO, and the family do not see it, and I do not repeat that content in the chat."), "bem-estar"
    if _houston(v):
        return "Houston does not receive a well-being alert. It stays on the person's watch and, with consent, goes only to the medical officer on board.", "bem-estar"
    if _terra(v):
        return (f"With no physician on board, a well-being alert stays on the person's watch and, if she authorizes it, goes only to {RIVERA}, in Houston. "
                "The CMO does not see it, and from here I do not even say whether one exists. The only exception is a life-threatening risk."), "bem-estar"
    e = _ev(v, "bem_estar")
    if e:
        return (f"{e['nome']} authorized the medical officer to see this summary, with no recordings: {e['dados'].get('padrao', '')}. "
                f"Situation: {ESTADO.get(e['estado'])}" + (f", conversation at {e['dados']['conversa']}." if e["dados"].get("conversa") else ".")), "bem-estar"
    return ("I have nothing shared to show. A well-being alert stays on the person's watch until she authorizes it; from here I do not "
            "see it and I cannot even say whether one exists. The only exception is a life-threatening risk."), "bem-estar"


def r_ciclo(v, q):
    if _houston(v) and _terra(v):
        return (f"The cycle goes only to the physician, wherever they are, and only with consent. With no physician on board, that is you, {RIVERA}, in the "
                "“Shared only with you” panel. The rest of Houston, the CMO, and the family do not receive it; I do not repeat it in the chat."), "ciclo"
    if _houston(v):
        return "Houston does not receive the cycle calendar or symptoms. Neither does the family.", "ciclo"
    if _terra(v):
        return (f"With no physician on board, the cycle leaves the watch only if the person authorizes it, and then it goes only to {RIVERA}, in Houston. "
                "The CMO does not see it; I do not see it from here and I do not say whether a notice exists."), "ciclo"
    a = next((x for x in v.get("avisos", []) if x["tipo"] == "ciclo"), None)
    if a:
        return (f"{a['nome']} shared only this: she may have cramps, bloating, or a lower mood in this stretch, and asked for light care. "
                "It is not a diagnosis and the three-level state does not change. A kit analgesic only if she asks, in a separate step of yours."), "ciclo"
    return ("Nothing shared. The cycle calendar stays on the watch of whoever has a record with a calendar and only arrives here if she authorizes it; "
            "I do not see it from here and I do not say whether a notice exists."), "ciclo"


def r_sinais_fora(v, q):
    t = _foco(v)
    if not t:
        return "No data has been received yet." + _quando(v), "linha-de-base"
    fora = _fora(t)
    return (f"{t['nome']}: " + (f"outside the baseline are {', '.join(fora)}." if fora else "every signal is within their pattern.")
            + f" The comparison is with the person's own median and MAD ({t['versao_z']}), not a population table." + _quando(v)), "linha-de-base"


def r_combinacao(v, q):
    t = _foco(v)
    a = next((x for x in v.get("avisos", []) if x["tipo"] == "linha_de_base"), None)
    if a:
        t = next((x for x in v["tripulantes"] if x["tripulante_id"] == a["tripulante_id"]), t)
    if not t:
        return "No data has been received yet." + _quando(v), "linha-de-base"
    f = t["isolation_forest"]
    txt = (f"{t['nome']}'s Isolation Forest ({f['versao_modelo']}) scores {_n(f['score'], 3)} against threshold {_n(f['limiar'], 3)}: "
           + ("the combination left the pattern" + (f", pulled by {', '.join(cosmo.NOME_SINAL.get(k, k) for k in f['evidencias'])}" if f["evidencias"] else "") + "."
              if f["anomalo"] else "the combination is within the pattern.")
           + " This is level 1: it informs, it does not open a clinical event, and it does not change the state. The person's reply becomes a label for the next training.")
    if a:
        txt += f" {a['nome']} replied they are not well, which is why you are seeing this."
    return txt + _quando(v), "linha-de-base"


def r_noite(v, q):
    e = _ev(v, "modo_noite")
    return ("Night mode is a level 4 action: I schedule it on my own because it is reversible (warmer light, alerts silenced), with 15 s for the "
            "person to veto and an undo button afterward. Emergencies still come through." + (f" Now: {_linha_evento(e)}." if e else "")), "modo-noite"


def r_blackout(v, q):
    l = v["link"]
    if not l["blackout"]:
        return (f"The link is up ({l['link']}, {l['atraso_txt']} delay). If it drops, everything that protects the crew continues on board and the "
                "packets stay queued by priority."), None
    return (f"No signal: {l['motivo_blackout']}. Contact returns in {l['volta_em']}. " +
            ("You are seeing the last data received; the ship keeps deciding on board and the queue drains with P1 in front." if _houston(v) else
             ("No physician on board and no Houston: the CMO follows only the pre-approved protocols (rest, O₂, ECG, air adjustment). The release of "
              f"medication from Earth stays blocked until contact returns; for AF, standing order {OP['id']}, signed before the flight, applies. " if _terra(v) else "On board nothing stops: models, protocols, and decisions are local, and the medical officer is the authority. ")
             + f"In the queue: {len(l['fila'])} packet(s), {_n(l['fila_mb'], 1)} MB.")), None


def r_fila(v, q):
    l = v["link"]
    if not l["fila"]:
        return "The queue to Earth is empty. Order when there is a queue: P1 alerts, SOS, and medical decisions; P2 telemetry and exams; P3 messages and roster; P4 routine and the game.", None
    itens = "; ".join(f"P{p['prioridade']} {p['rotulo']} ({'queued' if p['estado'] == 'fila' else f'arrives in {p['falta_s']} s'})" for p in l["fila"][:5])
    return f"{len(l['fila'])} packet(s), {_n(l['fila_mb'], 1)} MB: {itens}. P1 is never dropped and goes first when the window opens.", None


def r_link(v, q):
    l = v["link"]
    return (f"{l['rotulo']}, via {l['link']}: " + ("no signal right now (" + l["motivo_blackout"] + ")." if l["blackout"] else f"up, {l['atraso_txt']} delay per leg.")
            + (" In the demo, 1 min of delay counts as 1 s." if l["comprimido"] else "") + f" {l['autonomia']}"), None


def r_dado_de(v, q):
    if not _houston(v):
        return "On board the data is from now: the local network answers in milliseconds. Only Earth sees the past.", None
    return (f"The data you see was generated on board at {_hora(v.get('dado_de'))}; the ship's time now is {_hora(v['hora'])}. "
            "The time it was generated prevails over the time it arrived: decide knowing the situation may already have changed."), None


def r_resumo(v, q):
    partes = []
    if v["eventos"]:
        partes.append(("Events that arrived: " if _houston(v) else "Events in this session: ") + " ".join(_linha_evento(e) + "." for e in v["eventos"][:5]))
    else:
        partes.append("No clinical event " + ("has reached Earth." if _houston(v) else "in this session."))
    if v["tripulantes"]:
        partes.append("Crew: " + ", ".join(f"{t['nome']} {cosmo.ROTULO_ESTADO.get(t['estado'], t['estado'])}" for t in v["tripulantes"]) + ".")
    if _houston(v):
        partes.append(f"{v.get('recebidos', 0)} packet(s) received in this session.")
    return " ".join(partes) + _quando(v), None


def r_tendencia(v, q):
    s, t = v.get("serie_fc") or [], _foco(v)
    if len(s) < 3 or not t:
        return "There are not enough points yet." + _quando(v), None
    media = sum(s) / len(s)
    leitura = "a peak consistent with a cardiac event" if max(s) > 150 else "a rise above rest" if max(s) - min(s) > 15 else "steady"
    return f"{t['nome']}, last {len(s)} s: low {min(s)}, high {max(s)}, mean {_n(media)} bpm. Reading: {leitura}." + _quando(v), None


def r_atencao(v, q):
    if not v["tripulantes"]:
        return "No data has been received yet." + _quando(v), None
    ordem = dict(critico=0, suspeito=1, atencao=2, otimo=3)
    linhas = []
    for t in sorted(v["tripulantes"], key=lambda t: (ordem.get(t["estado"], 3), -len(_fora(t)))):
        fora = _fora(t)
        if t["estado"] != "otimo" or fora:
            linhas.append(f"{t['nome']} ({cosmo.ROTULO_ESTADO.get(t['estado'])}): {', '.join(fora) or 'signal to confirm'}")
    ab = _abertos(v)
    return ((("In priority order: " + "; ".join(linhas) + ".") if linhas else "No one is outside their pattern: all four are optimal.")
            + (f" Awaiting a decision: {len(ab)} event(s)." if ab else "") + _quando(v)), None


def r_aguardando(v, q):
    ab = _abertos(v)
    if not ab:
        return "Nothing awaiting a decision" + (" in what has reached Earth." if _houston(v) else ".") + _quando(v), None
    return " ".join(_linha_evento(e) + "." for e in ab) + _quando(v), None


def r_kit(v, q):
    return next(p for p in cosmo.PROTOS if p["id"] == "kit-medico")["trecho"], "kit-medico"


def r_autonomia(v, q):
    return ("Levels: 0 I watch and learn the baseline; 1 I inform (the day's dose, an out-of-pattern combination); 2 I suggest and the person decides "
            "(water, breathing, light care); 3 I prepare and ask for confirmation (protocol, shelter, exam); 4 I act and report, only for what is urgent and "
            "reversible (shelter route, night mode, SOS to the front of the queue). Never on my own: medication, an invasive procedure, sharing "
            f"mental health or the cycle, taking someone off a critical task. On this mission: {v['link']['autonomia']}"), None


def r_privacidade(v, q):
    if _houston(v):
        return ("Houston does not receive: a mental-health alert, the cycle calendar and symptoms, and level-1 suggestions from the watch. It receives what "
                "is needed for the opinion, with the time of origin. The family receives only phrases."), None
    return ("Without the person's consent you do not see a mental-health alert or the cycle calendar or symptoms; I do not see them from here either. "
            "Consent is by data type and by recipient, and it can be revoked. The only exception: a life-threatening risk goes to the physician and stays in the audit."), None


def r_familia(v, q):
    return (f"The family sees right now: “{v.get('familia') or 'nothing new'}” Only ready-made phrases, with the mission delay. Never a vital sign, "
            "a score, a diagnosis, mood, or the cycle; during an alert, only after the onboard decision."), None


def r_modelos(v, q):
    t = _foco(v)
    if _houston(v):
        if not t:
            return "No data has been received yet." + _quando(v), None
        return (f"In the data received, in service on board were: M1 {t['m1']['versao_modelo']}, M2 {t['m2']['versao_modelo']}, M3 {t['versao_z']}, and "
                f"{t['isolation_forest']['versao_modelo']}. A new model enters service only after running in shadow and after {_medico(v)} approves." + _quando(v)), None
    a, s = v["versoes"]["ativos"], v.get("sombra") or {}
    via_link = (f" With no physician on board, {RIVERA}'s approval travels on the link as a P4 packet and only applies when it arrives; if the candidate "
                "changes first, it does not apply." if _terra(v) else "")
    pend = [d for d in v.get("decisoes_modelo", []) if d["estado"] == "a caminho"]
    if pend:
        via_link += " On the way: " + "; ".join(f"{d['rotulo']} ({'queued, no signal' if d['pacote_estado'] == 'fila' else f'arrives in {d["falta_s"]} s'})" for d in pend) + "."
    txt = f"In service: M1 {a['m1']}, M2 {a['m2']}, M3 {a['m3-z']}, and {a['m3-if']}. "
    txt += ("In shadow mode: " + "; ".join(f"{x['versao']} ({x['leituras']} readings compared, {x['divergem']} disagreements)" for x in s.values())
            + f". It runs in parallel without acting; it enters service only with {_medico(v)}'s approval, on the Data and AI screen." if s
            else f"No candidate in shadow mode. A candidate is born from human labels and enters service only with {_medico(v)}'s approval.")
    return txt + via_link, None


def r_como(v, q):
    t = _foco(v)
    if not t:
        return "No data has been received yet." + _quando(v), None
    fora = _fora(t)
    m1 = t["m1"]
    ritmo = "M1 did not fire (suspect signal)" if not m1.get("classe") else f"{'atrial fibrillation' if m1['classe'] == 'fa' else 'no atrial fibrillation'} rhythm on M1"
    ev = [e for e in _abertos(v) if e["tripulante_id"] == t["tripulante_id"]]
    return (f"{t['nome']} is {cosmo.ROTULO_ESTADO.get(t['estado'], t['estado'])}, homeostasis {t['homeostase']}%: HR {t['fc']} bpm, SpO₂ {t['spo2']}%, "
            f"HRV {t['hrv']} ms, respiration {t['respiracao']} breaths/min; {ritmo}, signal {t['m2']['qualidade']}. "
            + (f"Outside the baseline: {', '.join(fora)}. " if fora else "No signal outside the baseline. ")
            + (" ".join(_linha_evento(e) + "." for e in ev)) + _quando(v)), None


def r_equipe(v, q):
    e = v.get("equipe") or {}
    if not e:
        return "I do not know where this mission's physician is.", None
    return (f"This mission's hypothesis: {e['rotulo'].lower()}. {e['resumo']} Autonomy mode: {v['link']['autonomia']}"), None


def r_seguras(v, q):
    base = ("Pre-approved safe actions in the protocol: for arrhythmia, rest, O₂ by mask at 2 L/min, and a 12-lead ECG; "
            "for a headache with high CO₂, rest and a cabin-air adjustment. They do not wait for the delay, and the health officer (CMO) starts them. ")
    if not _terra(v):
        return base.replace("and the health officer (CMO) starts them. ", "") + "On this mission the physician is on board, so he confirms the protocol directly.", "fa-aguda"
    ab = [e for e in _abertos(v) if e["tipo"] in ("arritmia", "dor_de_cabeca") and e.get("medico_local") == "terra"]
    agora = ""
    for e in ab:
        sg = (e.get("dados") or {}).get("seguras")
        agora += (f" {e['nome']}: safe actions under way since {_hora(sg['quando'])}, by {_nome(sg['por'])}." if sg else
                  f" {e['nome']}: safe actions not started yet" + (f", with {e['responsavel_nome']}, {e['prazo_restante_s']} s left." if e.get("responsavel_nome") and e.get("prazo_restante_s") is not None else "."))
    return (base + f"The plan, the exam, and medication are {RIVERA}'s; with no signal, for AF, standing order {OP['id']} that she signed before the flight applies."
            + agora + _quando(v)), "fa-aguda"


def r_espera_terra(v, q):
    """Bordo: quando a decisão da médica de voo chega. Houston: o que já mandei e onde está."""
    if not _terra(v):
        return "On this mission the physician is on board: the decision does not wait for Earth. Houston sends an opinion, which is a review.", None
    if _houston(v):
        minhas = v.get("decisoes_terra", [])
        if not minhas:
            return "You have not sent any decision in this session yet." + _quando(v), None
        linhas = []
        for d in minhas[:5]:
            onde = (f"reached the ship at {_hora(d['chegou_em'])} and was applied" if d["estado"] == "aplicada" else
                    f"arrived, but did not apply: {d['motivo']}" if d["estado"] == "não aplicada" else
                    "queued, no signal" if d["pacote_estado"] == "fila" else f"on the way, arrives in {d['falta_s']} s")
            linhas.append(f"{d['rotulo']} ({d['nome']}), sent at {_hora(d['enviada_em'])}: {onde}")
        return "; ".join(linhas) + ". Only what has already arrived applies on board.", None
    ab = [e for e in _abertos(v) if e.get("medico_local") == "terra" and e["tipo"] in ("arritmia", "dor_de_cabeca", "bem_estar")]
    if not ab:
        return f"Nothing is waiting for {RIVERA} right now. When a protocol needs her, the reply takes {_ida_volta(v)}.", None
    if v["link"]["blackout"]:
        return (f"We have no signal: nothing goes up or down until {v['link']['volta_em']}. The CMO follows only the pre-approved protocols; "
                f"the release from Earth stays blocked and, for AF, standing order {OP['id']} applies."), None
    partes = [f"{e['nome']}'s {TIPO.get(e['tipo'])}: the alert left at {_hora(e['gerado_em'])}, " +
              ("protocol already confirmed from Earth." if e["estado"] == "em_execucao" else "Earth's decision has not arrived yet.") for e in ab]
    return (" ".join(partes) + f" On board you cannot see her packet on the way: the reply takes {_ida_volta(v)}. "
            "Meanwhile, the safe actions do not wait."), None


def r_minha_vez(v, q):
    """Houston, sem médico a bordo: o que está esperando a decisão da médica de voo."""
    if not _terra(v):
        return ("With the physician on board, nothing waits for your decision: the crew decides and you review with an opinion." + _quando(v)), None
    mandadas = {(d["evento_id"], d["acao"]) for d in v.get("decisoes_terra", []) if d["estado"] != "não aplicada"}
    pend = []
    for e in _abertos(v):
        if e.get("medico_local") != "terra" or e["tipo"] not in ("arritmia", "dor_de_cabeca"):
            continue
        if e["estado"] == "aguardando_humano" and not any((e["id"], a) in mandadas for a in ("confirmar", "recusar")):
            sg = (e.get("dados") or {}).get("seguras")
            pend.append(f"{e['nome']}'s {TIPO.get(e['tipo'])}: your plan" + (f"; the CMO already started the safe actions at {_hora(sg['quando'])}" if sg else ""))
        elif e["tipo"] == "arritmia" and (e.get("medicacao") or {}).get("via") == "ordem_permanente":
            pend.append(f"review the use of standing order {OP['id']} for {e['nome']} (opinion)")
        elif e["tipo"] == "arritmia" and (e["estado"] == "em_execucao" or (e["id"], "confirmar") in mandadas) and (e["id"], "liberar_medicacao") not in mandadas:
            pend.append(f"medication for {e['nome']}: only if you release it, with a dose and a PIN")
    if not pend:
        return "Nothing is waiting for your decision in what has reached Earth." + _quando(v), None
    return "Waiting for you: " + "; ".join(pend) + f". Each decision reaches the ship in {v['link']['atraso_txt']}." + _quando(v), None


# ordem importa: o mais específico primeiro
INTENCOES = [
    (("approve it", "confirm it now", "release it", "carry it out", "authorize it"), r_agir),
    (("physician on this", "physician on board", "where is the physician", "who is the physician", "who is the doctor"), r_equipe),
    (("safe action", "cmo do", "without waiting"), r_seguras),
    (("waiting for my", "waiting on my", "my turn"), r_minha_vez),
    (("rivera's decision", "my decision", "reached the ship", "earth's reply", "decision arrive"), r_espera_terra),
    (("standing order",), r_ordem),
    (("medication", "antiarrhythmic", "medicine"), r_medicacao),
    (("did you suggest", "why did you", "suggest", "evidence", "suggested this"), r_porque),
    (("alternative", "differential"), r_alternativa),
    (("decision made", "explain the decision"), r_decisao),
    (("opinion change", "change the onboard", "change the decision"), r_parecer_muda),
    (("opinion",), r_parecer),
    (("atrial fib", "fibrillation", "next step"), r_fa),
    (("do not reply", "deadline", "who decides", "escalat"), r_prazo),
    (("resolved",), r_resolvido),
    (("houston already", "houston know"), r_houston_sabe),
    (("suspect", "reliable", "loose", "signal quality"), r_suspeita),
    (("shelter", "solar storm"), r_abrigo),
    (("radiation", "dosimeter", "msv"), r_dose),
    (("eva", "readiness", "roster"), r_eva),
    (("sans", "ultrasound"), r_sans),
    (("co2", "cabin air", "headache"), r_co2),
    (("well-being", "well being", "mood", "mental health"), r_bem_estar),
    (("cycle",), r_ciclo),
    (("which signal", "left the baseline"), r_sinais_fora),
    (("combination", "out-of-pattern", "out of pattern", "isolation", "forest"), r_combinacao),
    (("night mode", "tired", "sleep"), r_noite),
    (("signal come back", "without houston", "no signal", "blackout"), r_blackout),
    (("queue", "arrives first"), r_fila),
    (("how old is the data", "seeing the past", "from when"), r_dado_de),
    (("link", "delay"), r_link),
    (("what happened", "what is happening", "last contact", "summary"), r_resumo),
    (("trend",), r_tendencia),
    (("awaiting", "pending"), r_aguardando),
    (("attention", "the crew"), r_atencao),
    (("kit",), r_kit),
    (("on your own", "on her own", "autonomy", "levels"), r_autonomia),
    (("without consent", "consent", "not receive", "privacy"), r_privacidade),
    (("family",), r_familia),
    (("model", "shadow", "version"), r_modelos),
    (("how is", "how am i", "how are"), r_como),
]


def conversar(pergunta: str, visao: dict) -> dict:
    """Responde e deixa o rastro na trilha da Cosmo: tokens, latência, custo, decisão e passos."""
    passos, h = trilha.Passos(), _houston(visao)
    passos.marcar("vision", f"Houston: {len(visao['eventos'])} event(s) received, data from {_hora(visao.get('dado_de'))}" if h else
                  f"{visao['superficie']}: {len(visao['eventos'])} visible event(s), {len(visao['tripulantes'])} crew member(s)")
    q = _norm(pergunta)
    palavras = set(q.replace("?", " ").replace(",", " ").split())
    proto_id, intencao = None, None
    for chaves, fn in INTENCOES:
        if any((k in palavras) if k == "eva" else (k in q) for k in chaves):
            intencao = fn.__name__[2:]
            passos.marcar("intent", f"recognized: {intencao}")
            texto, proto_id = fn(visao, q)
            passos.marcar("response", f"rule {fn.__name__} built {len(texto)} characters from the view")
            break
    else:
        # Sem intenção reconhecida: estado de quem está em foco + o protocolo mais próximo.
        passos.marcar("intent", "none recognized")
        p, nota = cosmo.buscar(pergunta)
        passos.marcar("search", f"TF-IDF over the protocols: {p['id']}, similarity {_n(nota, 2)}"
                      + ("" if nota > 0.08 else " (below 0.08: not cited)"))
        texto = r_como(visao, q)[0] if visao["tripulantes"] else ""
        if nota > 0.08:
            texto, proto_id = (texto + " " + p["trecho"]).strip(), p["id"]
        texto = texto or "I did not find that in the onboard protocols."
        passos.marcar("response", f"state of whoever is in focus{' + protocol excerpt' if proto_id else ''}, {len(texto)} characters")
    proto = next((p for p in cosmo.PROTOS if p["id"] == proto_id), None)
    contexto = texto + ("\n" + proto["trecho"] if proto else "")
    llm = cosmo.redigir(pergunta, contexto)
    passos.marcar("drafting", f"{llm['modelo']} rewrote the text" if llm["texto"] else f"{llm['motivo']}: the rule text stays")
    passos.marcar("guard", "no write route: pode_agir = false")
    if intencao == "agir":
        decisao = dict(tipo="refused to act", resumo="action request: Cosmo has no route that changes state and explained who decides")
    elif proto_id is None and intencao is None and texto.startswith("I did not find"):
        decisao = dict(tipo="no answer", resumo="did not find it in the onboard protocols")
    else:
        decisao = dict(tipo="answered", resumo=(f"rule '{intencao}'" if intencao else "focus state") + (f", citing {proto_id}" if proto_id else ""))
    resposta = llm["texto"] or texto
    reg = trilha.registrar("chat", visao["superficie"], visao["hora"], passos, decisao, entrada=pergunta + "\n" + contexto,
                           saida=resposta, llm=llm, tripulante_id=visao.get("foco"), pergunta=pergunta)
    return dict(resposta=resposta, fonte=dict(titulo=proto["titulo"], referencia=proto["fonte"]) if proto else None,
                modo="local LLM (Ollama)" if llm["texto"] else "local answers (plan B)", versao=cosmo.VERSAO, pode_agir=False,
                visao="what has already reached Earth" if h else "the present, on board",
                aviso="Cosmo explains; a human decides.",
                trilha={k: reg[k] for k in ("id", "tokens", "latencia_ms", "custo", "decisao", "modo", "passos")})


# ====================================================================== perguntas sugeridas
def sugestoes(v: dict) -> list:
    """Perguntas principais para a superfície, com as do cenário em curso na frente."""
    t = _foco(v)
    foco = t["nome"] if t else "the crew"
    agora, h = [], _houston(v)

    def por(e):
        n = e["nome"]
        terra_ev = e.get("medico_local") == "terra"
        if e["tipo"] == "arritmia" and terra_ev:
            if h and (e.get("medicacao") or {}).get("via") == "ordem_permanente":
                return ["Why did they use the standing order?", "What should I put in the opinion?", "What is waiting for my decision?"]
            if h:
                return ["What is waiting for my decision?", "Why did the onboard Cosmo suggest this protocol?", "What is the alternative to consider?",
                        "Can I release the medication?", "Has my decision reached the ship?"]
            if e["estado"] == "aguardando_humano":
                sg = (e.get("dados") or {}).get("seguras")
                return ([] if sg else ["What can the CMO do without waiting for Houston?"]) + (
                    ["Can I use the standing order?"] if v["link"]["blackout"] else []) + [
                    f"Why did you suggest this protocol for {n}?", f"When does {RIVERA}'s decision arrive?",
                    "Can I release the medication?", "What happens if I do not reply in time?"]
            return ["Can I apply the medication?", f"When does {RIVERA}'s decision arrive?", "When is the event given as resolved?"]
        if e["tipo"] == "dor_de_cabeca" and terra_ev:
            if h:
                return ["What is waiting for my decision?", "Why might the headache be the CO₂?", "What is SANS and why the ultrasound?",
                        "Has my decision reached the ship?"]
            return ["What can the CMO do without waiting for Houston?", "Why might the headache be the CO₂?", "What is SANS and why the ultrasound?",
                    f"When does {RIVERA}'s decision arrive?"]
        if e["tipo"] == "arritmia":
            if h:
                return ["Explain the decision made on board", "Why did the onboard Cosmo suggest this protocol?", "What should I put in the opinion?",
                        "Does my opinion change the onboard decision?", "Was medication released?"]
            if e["estado"] == "aguardando_humano":
                return [f"Why did you suggest this protocol for {n}?", "What is the alternative to consider?",
                        "What is the next step in atrial fibrillation?", "Can I release the medication?", "What happens if I do not reply in time?"]
            return ["Can I release the medication?", "When is the event given as resolved?", "Does Houston already know?"]
        if e["tipo"] == "sensor_suspeito":
            return [f"Why is {n}'s reading suspect?", "What should I do with the suspect reading?"]
        if e["tipo"] == "tempestade_solar":
            return ["Is the crew in the shelter?", "What is each person's radiation dose?"] + ([] if h else ["Who decides the shelter?", "When is it safe to leave the shelter?"])
        if e["tipo"] == "prontidao_eva":
            return ["Who is ready for the EVA?", "Who decides the EVA roster?"]
        if e["tipo"] == "dor_de_cabeca":
            return ["Why might the headache be the CO₂?", "What is SANS and why the ultrasound?"]
        if e["tipo"] == "bem_estar":
            return [f"What did {n} share about well-being?"]
        if e["tipo"] == "modo_noite":
            return ["What is night mode and can it be undone?"]
        return []

    for e in _abertos(v):
        agora += por(e)
    for a in v.get("avisos", []):
        agora.append(f"What did {a['nome']} share about the cycle?" if a["tipo"] == "ciclo" else f"What is {a['nome']}'s out-of-pattern combination?")
    if v["link"]["blackout"]:
        agora += ["When does the signal come back?", "What arrives first when the signal returns?" if h else "What changes without Houston?"]
        if _terra(v) and not h:
            agora += ["Can I release the medication?", "Can I use the standing order?"]
    if h and _terra(v) and v.get("decisoes_terra") and "Has my decision reached the ship?" not in agora:
        agora.append("Has my decision reached the ship?")
    if not h and v.get("sombra"):
        agora.append("Is there a model in shadow mode?")
    if t and t["m2"]["qualidade"] != "bom" and not any("suspect" in x for x in agora):
        agora.append(f"Is {foco}'s watch signal reliable?")
    if t and t["isolation_forest"]["anomalo"] and not h:
        agora.append(f"What is {foco}'s out-of-pattern combination?")
    if not agora and any(e["estado"] in FINAIS for e in v["eventos"]):
        agora.append("Explain the decision made on board")
    vistos, unicos = set(), []
    for x in agora:
        if x not in vistos:
            vistos.add(x); unicos.append(x)

    if h:
        grupos = [("Now", unicos),
                  ("Situation", ["What happened since the last contact?", "How old is the data I am seeing?", "Who needs attention?",
                                f"How is {foco}?", f"{foco}'s heart rate trend", "What is awaiting a decision on board?"]
                   + (["What is waiting for my decision?", "Has my decision reached the ship?"] if _terra(v) else [])),
                  ("Mission and link", ["Who is the physician on this mission?", "How is the link?", "What is the autonomy mode on this mission?",
                                     "How is the cabin air?", "What is each person's radiation dose?"]),
                  ("Rules", ["Does my opinion change the onboard decision?", "What does Houston not receive?", "What is the family seeing?",
                              "Which models were in service on board?"] + (["What is the standing order?"] if _terra(v) else []))]
    else:
        grupos = [("Now", unicos),
                  ("Crew", ["Who needs attention now?", f"How is {foco}?", f"Which of {foco}'s signals left the baseline?",
                                  f"Is {foco}'s watch signal reliable?", f"{foco}'s heart rate trend"]),
                  ("Decisions", ["What is awaiting a decision?", "Who decides each event and what is the deadline?", "Explain the decision made on board",
                                "What can you do on your own?", "Who is the physician on this mission?"]
                   + (["What can the CMO do without waiting for Houston?", f"When does {RIVERA}'s decision arrive?"] if _terra(v) else [])),
                  ("Ship and link", ["How is the link with Earth?", "What is in the queue to Earth?", "How is the cabin air?",
                                   "What is each person's radiation dose?", "Who is ready for the EVA?", "Medical kit status"]),
                  ("Rules and models", ["What do I not see without consent?", "What is the family seeing?", "Which models are in service?"]
                   + (["What is the standing order?"] if _terra(v) else []))]
    return [dict(grupo=g, perguntas=p) for g, p in grupos if p]

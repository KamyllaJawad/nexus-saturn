"""Cosmo nave: busca nos protocolos de bordo e responde citando a fonte.

A Cosmo conversa, explica e resume. Não importa o motor e não tem nenhuma função
que mude o estado de um evento (ADR-002): recebe o estado pronto, só para leitura.

A busca é TF-IDF local (scikit-learn). Se houver um Ollama em 127.0.0.1:11434, a
redação passa por ele; se não houver, valem as respostas locais (plano B do pitch).
"""
import json
import os
import urllib.request

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..config import PROTOCOLOS, TRIPULACAO

_base = json.loads(PROTOCOLOS.read_text(encoding="utf-8"))
PROTOS = _base["protocolos"]
AVISO = _base["aviso"]
_vet = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
_matriz = _vet.fit_transform([f"{p['titulo']} {p['palavras']} {p['trecho']}" for p in PROTOS])
VERSAO = "cosmo-rag-local-0.1"
ROTULO_ESTADO = dict(otimo="optimal", atencao="caution", critico="critical", suspeito="signal to confirm")
NOME_SINAL = dict(fc="heart rate", hrv="HRV", spo2="SpO₂", temperatura="skin temperature",
                  respiracao="respiration", sono="sleep", hidratacao="hydration")


def buscar(texto: str) -> tuple:
    sim = cosine_similarity(_vet.transform([texto]), _matriz)[0]
    i = int(sim.argmax())
    return PROTOS[i], float(sim[i])


def por_tipo(tipo: str) -> dict:
    return next((p for p in PROTOS if tipo in p["tipos"]), PROTOS[0])


def sugerir(tipo: str, analise: dict | None = None, passos=None) -> dict:
    """Sugestão anexada a um evento. É texto com evidência; nunca é decisão.
    Com `passos` (trilha.Passos), marca o caminho para a trilha da Cosmo."""
    marcar = passos.marcar if passos else (lambda *a: None)
    p = por_tipo(tipo)
    s = dict(texto=p["conduta"], confianca=0.8, alternativa=p["alternativa"], evidencias=[],
             versao_modelo=VERSAO, protocolo=dict(id=p["id"], titulo=p["titulo"], trecho=p["trecho"], fonte=p["fonte"]))
    if not analise:
        marcar("entrada", f"event injected by the scenario ({tipo}), with no model output")
        marcar("protocolo", f"{p['id']}, chosen by the event type")
        marcar("entrega", "suggestion attached with default confidence 0.8; a human decides")
        return s
    m1, m2, m3 = analise.get("m1"), analise.get("m2"), analise["m3"]
    if tipo == "arritmia" and m1:
        s.update(confianca=m1["confianca"], evidencias=m1["atributos"], versao_modelo=m1["versao_modelo"])
        marcar("entrada", f"M1 {m1['versao_modelo']}: probability of AF {m1['prob_fa']}")
    elif tipo == "sensor_suspeito" and m2:
        s.update(confianca=m2["confianca"], evidencias=[m2["motivo"] or "low-quality signal"], versao_modelo=m2["versao_modelo"])
        marcar("entrada", f"M2 {m2['versao_modelo']}: signal {m2['qualidade']}")
    elif tipo == "linha_de_base":
        f = m3["isolation_forest"]
        s.update(confianca=min(0.99, round(f["score"], 2)), evidencias=f["evidencias"], versao_modelo=f["versao_modelo"])
        marcar("entrada", f"Isolation Forest {f['versao_modelo']}: score {f['score']} against threshold {f['limiar']}")
    elif tipo == "ciclo" and analise.get("ciclo"):
        s.update(evidencias=analise["ciclo"]["sinais_leves"], versao_modelo=analise["ciclo"]["versao"])
        marcar("entrada", f"calendar {analise['ciclo']['versao']} and mild signals")
    else:
        marcar("entrada", f"reading analysis ({tipo})")
    marcar("protocolo", f"{p['id']}, chosen by the event type")
    marcar("entrega", f"suggestion attached with {len(s['evidencias'])} piece(s) of evidence and confidence {s['confianca']}; a human decides")
    return s


def explicar(evento: dict, analise: dict | None) -> dict:
    """O card "Por que a Cosmo sugeriu isso?": conduta, confiança e versão,
    evidências, trecho do protocolo e alternativa."""
    s = evento.get("sugestao") or {}
    modelos = []
    if analise:
        m1, m2, f = analise.get("m1"), analise.get("m2"), analise["m3"]["isolation_forest"]
        if m1 and m1.get("classe"):
            modelos.append(f"M1 {m1['versao_modelo']}: class {m1['classe']}, probability of AF {m1['prob_fa']}")
        if m2:
            modelos.append(f"M2 {m2['versao_modelo']}: signal {m2['qualidade']} ({m2['confianca']})")
        fora = [f"{NOME_SINAL.get(k, k)} z {v['z']}" for k, v in analise["m3"]["metricas"].items() if v["faixa"] != "padrao"]
        modelos.append(f"M3 {analise['m3']['versao_z']}: " + (", ".join(fora) if fora else "every signal within the person's pattern"))
        modelos.append(f"Isolation Forest {f['versao_modelo']}: score {f['score']} against threshold {f['limiar']}"
                       + (" (out-of-pattern combination)" if f["anomalo"] else ""))
    return dict(conduta=s.get("texto"), confianca=s.get("confianca"), versao_modelo=s.get("versao_modelo"),
                evidencias=s.get("evidencias", []), alternativa=s.get("alternativa"),
                protocolo=s.get("protocolo"), modelos=modelos, aviso=AVISO)


def redigir(pergunta: str, contexto: str) -> dict:
    """Passa a resposta pelo LLM local, se houver. Devolve o texto (ou None), os tokens
    contados pelo Ollama e o motivo quando fica o texto das regras."""
    modelo = os.environ.get("COSMO_MODELO", "llama3.2:3b")
    if os.environ.get("COSMO_OLLAMA", "1") == "0":
        return dict(texto=None, modelo=modelo, motivo="Ollama off (COSMO_OLLAMA=0)")
    corpo = json.dumps(dict(model=modelo, stream=False,
                            prompt=("You are Cosmo, the onboard health assistant. Answer in English, in up to 3 sentences, "
                                    "using only the context. You decide nothing: a human decides.\n\n"
                                    f"Context:\n{contexto}\n\nQuestion: {pergunta}\nAnswer:"))).encode()
    limite = float(os.environ.get("COSMO_TIMEOUT", "1.5"))
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=corpo, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=limite) as r:
            j = json.loads(r.read())
        return dict(texto=j["response"].strip(), modelo=modelo, tokens_entrada=j.get("prompt_eval_count"),
                    tokens_saida=j.get("eval_count"), motivo=None)
    except Exception as e:
        motivo = "Ollama did not reply" + (f" within {limite:g} s" if "timed out" in str(e) else " (it is not running)")
        return dict(texto=None, modelo=modelo, motivo=motivo)

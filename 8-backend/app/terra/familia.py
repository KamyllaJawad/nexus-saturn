"""Filtro de privacidade da família: um dicionário de estado para frase.

A família recebe frases prontas e nunca um número. Nenhuma frase daqui tem
dígito, sinal vital, escore, faixa, diagnóstico, humor ou ciclo (ADR-007, ADR-013).
"""
from ..config import TRIPULACAO

FRASES = {
    ("arritmia", "em_execucao"): "{nome} is resting and being looked after by the medical officer.",
    ("arritmia", "resolvido"): "{nome} is well and stays at rest as a precaution.",
    ("tempestade_solar", "em_execucao"): "The crew went to the ship's shelter as a precaution against a solar storm. It is routine.",
    ("tempestade_solar", "resolvido"): "The solar storm passed and the crew has left the shelter. Everyone is well.",
}
ESTADO_PALAVRA = dict(otimo="well", atencao="well", critico="with the medical team", suspeito="well")


def frase_do_evento(tipo: str, estado: str, tripulante_id: str):
    modelo = FRASES.get((tipo, estado))
    return modelo.format(nome=TRIPULACAO[tripulante_id]["nome"]) if modelo else None


def feed(link, retrato_terra, missao: dict) -> dict:
    """Só o que já atravessou o link: frases de pacotes entregues e o estado em
    uma palavra, tirado do retrato atrasado que a Terra tem."""
    itens = [dict(frase=p["frase_familia"], gerado_em=p["gerado_em"], recebido_em=p["entregue_em"])
             for p in link.entregues("familia") if p["frase_familia"]][-6:][::-1]
    if retrato_terra is None or missao["blackout"]:
        principal = "No signal from the ship for now. This is expected, and the crew keeps the routine. Your messages stay saved and go through when the signal returns."
        estados = {}
    else:
        estados = {tid: ESTADO_PALAVRA.get(v["estado"], "well") for tid, v in retrato_terra["tripulantes"].items()}
        s = estados.get("sarah", "well")
        principal = "Sarah is well." if s == "well" else "Sarah is being looked after by the medical team. Health details stay between the crew and the physicians."
    return dict(frase=principal, tripulacao=estados, ultimas=itens, atraso=missao["atraso_txt"],
                sem_sinal=missao["blackout"], dado_de=None if retrato_terra is None else retrato_terra["gerada_em"])

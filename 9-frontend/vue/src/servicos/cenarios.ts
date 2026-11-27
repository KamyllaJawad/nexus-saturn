// Gatilhos de cenário (POST /api/simulador/cenario), usados na sala de simulação e
// fora do relógio. O cenário só muda o sinal; quem detecta são os modelos.

export type Gatilho = [rotulo: string, cenario: string, tripulante: string | null]

export const SINAIS_RELOGIO: Gatilho[] = [
  ['Atrial fibrillation · Sarah', 'fa', 'sarah'],
  ['Loose watch · Sarah', 'sensor_solto', 'sarah'],
  ['Out-of-pattern combination · Kenji', 'combinacao', 'kenji'],
  ['Cycle · Sarah (suppression)', 'ciclo', 'sarah'],
  ['Cycle · Elena (no method)', 'ciclo', 'elena'],
  ['Same deviation · Kenji (no calendar)', 'ciclo', 'kenji'],
  ['Return to routine', 'rotina', null],
]

export const EVENTOS_BORDO: Gatilho[] = [
  ['Solar storm', 'tempestade_solar', null],
  ['Mood drop', 'humor', 'sarah'],
  ['EVA readiness', 'eva', null],
  ['Headache + CO₂', 'dor_de_cabeca', 'sarah'],
  ['Bedtime', 'modo_noite', 'sarah'],
]

// A família na Terra (app Terra-Órbita): cada ação viaja pelo link até o relógio.
export const ACOES_FAMILIA: [rotulo: string, tipo: 'brinde' | 'corrida' | 'mensagem'][] = [
  ["Ana's hydration toast", 'brinde'],
  ["Lucas's run · 5 km", 'corrida'],
  ["Lucas's audio", 'mensagem'],
]

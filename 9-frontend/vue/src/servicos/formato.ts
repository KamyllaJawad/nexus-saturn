// Formatação e nomes usados em todas as telas (o mesmo que compartilhado/api.js fazia
// nas telas em JS puro).

import { reactive } from 'vue'

export const TRIPULACAO = [
  { id: 'sarah', nome: 'Sarah', papel: 'Commander' },
  { id: 'marcus', nome: 'Dr. Marcus', papel: 'Medical officer' },
  { id: 'elena', nome: 'Elena', papel: 'Flight engineer' },
  { id: 'kenji', nome: 'Kenji', papel: 'Mission specialist' },
]
export const MEDICA_TERRA = { id: 'rivera', nome: 'Dra. Rivera', papel: 'Flight surgeon · Houston' }

// Sem médico a bordo o Marcus vira oficial de saúde (CMO). A API manda em `equipe`.
const marcus = reactive({ nome: 'Dr. Marcus', papel: 'Medical officer' })
export function ajustarEquipe(eq?: { marcus?: { nome: string; papel: string } } | null) {
  if (eq?.marcus) Object.assign(marcus, eq.marcus)
}
export function nome(id: string | null | undefined): string {
  if (!id) return '—'
  if (id === 'marcus') return marcus.nome
  return [...TRIPULACAO, MEDICA_TERRA].find((p) => p.id === id)?.nome ?? id
}
export function papel(id: string): string {
  if (id === 'marcus') return marcus.papel
  return TRIPULACAO.find((p) => p.id === id)?.papel ?? ''
}

export const ESTADO: Record<string, string> = { otimo: 'Optimal', atencao: 'Caution', critico: 'Critical', suspeito: 'Signal to confirm' }
export const classe = (e: string) => (e === 'critico' ? 'crit' : e === 'atencao' || e === 'suspeito' ? 'warn' : 'ok')
export const classeFaixa = (f?: string) => (f === 'critico' ? 'crit' : f === 'atencao' ? 'warn' : 'ok')

export const TIPO: Record<string, string> = {
  arritmia: 'Arrhythmia',
  sensor_suspeito: 'Suspect reading',
  tempestade_solar: 'Solar storm',
  prontidao_eva: 'EVA readiness',
  dor_de_cabeca: 'Headache',
  bem_estar: 'Well-being',
  modo_noite: 'Night mode',
  ciclo: 'Cycle calendar',
  linha_de_base: 'Out-of-pattern combination',
  hidratacao: 'Hydration',
}
export const ESTADO_EVENTO: Record<string, string> = {
  detectado: 'detected',
  confirmacao_astronauta: 'confirming with the astronaut',
  proposto: 'proposed',
  aguardando_humano: 'awaiting a human',
  escalonado: 'escalated',
  decidido: 'decided',
  em_execucao: 'in progress',
  resolvido: 'resolved',
  encerrado: 'closed',
  agendado: 'scheduled, with veto',
  aplicado: 'applied',
}
export const SINAL: Record<string, string> = {
  fc: 'HR',
  hrv: 'HRV',
  spo2: 'SpO₂',
  temperatura: 'temperature',
  respiracao: 'respiration',
  sono: 'sleep',
  hidratacao: 'hydration',
}
export const FINAIS = ['resolvido', 'encerrado']

export const num = (v: unknown, casas = 0) =>
  v === null || v === undefined || v === '' || Number.isNaN(Number(v))
    ? '—'
    : Number(v).toLocaleString('en-US', { minimumFractionDigits: casas, maximumFractionDigits: casas })
export const hora = (iso?: string | null, seg = false) => (iso ? iso.slice(11, seg ? 19 : 16) : '—')
export const sono = (min?: number | null) =>
  min == null ? '—' : `${Math.floor(min / 60)}h${String(Math.round(min % 60)).padStart(2, '0')}`
export const pct = (v: number) => `${Math.round(v * 100)}%`

// A tela está dentro de um iframe da sala de simulação?
export const embutida = (() => {
  try {
    return window.self !== window.top
  } catch {
    return true
  }
})()

export const RODAPE = 'Experimental prototype with simulated data. Not a medical device.'

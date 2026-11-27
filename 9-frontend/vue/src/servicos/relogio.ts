// Relógio em Vue ligado à API: GET /api/tripulantes/{id}/relogio.
// O mostrador (RelogioPrototipo) recebe o estado da pessoa; o que espera uma resposta
// dela vira uma notificação com os mesmos botões do relógio atual (9-frontend/relogio).

import { onUnmounted, ref, shallowRef, watch, type Ref } from 'vue'
import type { NivelSaude } from '@/mocks/tripulacao'
import type { CicloNoRelogio, EstadoRelogio } from '@/mocks/relogio'
import { conexao, enviarDecisao, nivelDoEstado, pedir, type ApiEvento, type ApiTripulante, type Faixa } from './api'

export interface ApiRelogio {
  eu: Pick<
    ApiTripulante,
    'tripulante_id' | 'nome' | 'papel' | 'gerada_em' | 'estado' | 'homeostase' | 'qualidade' | 'fc' | 'spo2' | 'hrv'
    | 'agua_ml_dia' | 'agua_meta' | 'dose_msv_dia' | 'metricas' | 'sexo'
  > &
    Partial<Pick<ApiTripulante, 'temp_pele' | 'respiracao' | 'sono_min_noite' | 'estresse'>>
  contagem: { otimos: number; atencao: number; criticos: number }
  pendencias: ApiEvento[]
  acompanhando: ApiEvento[]
  emergencia: boolean
  ciclo: { na_janela: boolean; aviso_dias: number; privado: true } | null
  link: {
    missao: string
    rotulo: string
    blackout: boolean
    atraso_txt: string
    link?: string
    comprimido?: boolean
    volta_em?: string
    motivo_blackout?: string
    fila?: { prioridade: number; estado: string; falta_s?: number; rotulo?: string }[]
    fila_mb?: number
  }
  jogo?: {
    nivel: number
    pct: number
    xp: number
    missoes: { treino: boolean; agua: boolean; respiracao: boolean }
    corrida_km: number
    corrida_meta: number
    brinde: string | null
  } | null
  mensagens?: { texto: string; enviado_em: string; recebido_em: string }[]
  avisos?: { texto: string }[]
  equipe: { local: 'bordo' | 'terra'; medico_nome: string; marcus: { nome: string; papel: string } }
}

export const buscarRelogio = (tid: string) => pedir<ApiRelogio>(`/tripulantes/${encodeURIComponent(tid)}/relogio`)
export const beberAgua = (tid: string) => pedir('/habitos/agua', { tripulante_id: tid })
export const registrarRespiracao = (tid: string) => pedir('/habitos/respiracao', { tripulante_id: tid })
// Elo, sincronia e SOS: recado à família, incentivo, sincronizar o link, SOS prioritário.
export const enviarDoRelogio = (tid: string, tipo: string) => pedir('/relogio/enviar', { tripulante_id: tid, tipo })

// ---------------------------------------------------------------- mostrador
const MISSAO_CURTA: Record<string, string> = { leo: 'LEO', gateway: 'Gateway', mars: 'Mars', marsSurf: 'Mars' }
const NOME_SINAL: Record<string, [string, string, string]> = {
  // [nome, quando sobe, quando desce]
  fc: ['HR', 'high', 'low'],
  spo2: ['SpO₂', 'high', 'low'],
  hrv: ['HRV', 'high', 'low'],
  temperatura: ['Skin', 'warm', 'cool'],
  respiracao: ['Respiration', 'fast', 'slow'],
  sono: ['Sleep', 'long', 'short'],
  hidratacao: ['Water', 'high', 'low'],
}

export function motivo(r: ApiRelogio): string {
  if (r.emergencia) return 'Medical alert'
  if (r.eu.qualidade !== 'bom') return 'Signal to confirm'
  const fora = Object.entries(r.eu.metricas)
    .filter(([, m]) => m.faixa !== 'padrao')
    .sort(([, a], [, b]) => peso(b.faixa) - peso(a.faixa))
    .slice(0, 2)
    .map(([k, m]) => {
      const [n, sobe, desce] = NOME_SINAL[k] ?? [k, 'high', 'low']
      return `${n} ${m.z >= 0 ? sobe : desce}`
    })
  return fora.length ? fora.join(' and ') : 'Within your pattern'
}
const peso = (f: Faixa) => (f === 'critico' ? 2 : f === 'atencao' ? 1 : 0)

export function paraMostrador(r: ApiRelogio): {
  nivel: NivelSaude
  estado: EstadoRelogio
  ciclo?: CicloNoRelogio
  missao: string
} {
  return {
    nivel: r.emergencia ? 2 : nivelDoEstado(r.eu.estado),
    estado: { fc: r.eu.fc, spo2: r.eu.spo2, homeostase: r.eu.homeostase, motivo: motivo(r) },
    // ADR-013: só o trecho do calendário, sem método nem fase, e só quando ele chega.
    ciclo: r.ciclo?.na_janela ? { aviso: r.ciclo.aviso_dias ? `${r.ciclo.aviso_dias}d` : 'today' } : undefined,
    missao: MISSAO_CURTA[r.link.missao] ?? r.link.missao,
  }
}

// ---------------------------------------------------------------- notificações
export type BotaoRelogio =
  | { rotulo: string; variante?: string; tipo: 'decidir'; acao: string }
  | { rotulo: string; variante?: string; tipo: 'respirar' | 'agua' }

export interface Notificacao {
  id: string
  etiqueta: string
  variante: '' | 'ok' | 'warn' | 'crit' | 'roxo' | 'agua'
  titulo?: string
  texto: string
  nota?: string
  botoes: BotaoRelogio[]
}

const n0 = (v: unknown, casas = 0) =>
  typeof v === 'number' ? v.toLocaleString('en-US', { minimumFractionDigits: casas, maximumFractionDigits: casas }) : '—'
const prazo = (e: ApiEvento) => (e.prazo_restante_s == null ? '' : ` · ${e.prazo_restante_s} s`)
const dec = (rotulo: string, acao: string, variante = ''): BotaoRelogio => ({ rotulo, acao, variante, tipo: 'decidir' })
const SINAL_CURTO: Record<string, string> = { fc: 'HR', hrv: 'HRV', spo2: 'SpO₂', temperatura: 'temperature', respiracao: 'respiration', sono: 'sleep', hidratacao: 'hydration' }

// Mesma lógica de `pendencia()` e `evento()` em 9-frontend/relogio/app.js.
export function notificacao(r: ApiRelogio): Notificacao | null {
  const marcus = r.equipe.marcus.nome
  // O alerta médico da própria pessoa vem antes de qualquer outra pendência
  // (uma pergunta do ciclo em aberto não pode esconder a FA).
  const pendArritmia = r.pendencias.find((x) => x.tipo === 'arritmia')
  const minhaArritmia = r.acompanhando.find((x) => x.tipo === 'arritmia')
  const e = pendArritmia ?? (minhaArritmia ? undefined : r.pendencias[0])
  if (!e) {
    const a = minhaArritmia
    if (!a) return null
    const terra = a.medico_local === 'terra'
    const seguras = a.dados.seguras as { por?: string } | undefined
    const fase = terra
      ? a.estado === 'em_execucao'
        ? `${a.medico_nome} confirmed from Houston · O₂ 2 L/min`
        : seguras
          ? `${marcus} is with you · O₂ 2 L/min. The physician on Earth is deciding.`
          : `Physician on Earth notified. ${marcus} is coming to help.`
      : a.estado === 'em_execucao'
        ? `${marcus} is on the way · O₂ 2 L/min`
        : 'Medical officer notified. Breathe slowly.'
    return {
      id: a.id,
      etiqueta: 'Medical alert',
      variante: 'crit',
      titulo: 'Stop and sit down',
      texto: `${n0(r.eu.fc)} bpm · SpO₂ ${n0(r.eu.spo2)}%. ${fase}`,
      nota: 'Saying "I am fine" does not cancel this alert: the physician assesses it.',
      botoes: [],
    }
  }

  const d = e.dados
  const contar = e.medico_local === 'terra' ? `Tell only ${e.medico_nome}` : `Tell ${marcus}`
  const base = { id: e.id }
  switch (e.tipo) {
    case 'sensor_suspeito':
      if (e.estado === 'confirmacao_astronauta')
        return {
          ...base,
          etiqueta: `Odd reading${prazo(e)}`,
          variante: 'warn',
          titulo: `SpO₂ ${n0(d.spo2)}%?`,
          texto: `The signal is weak (${String(d.motivo ?? 'low quality')}). Before alerting the physician: is your watch loose?`,
          botoes: [dec('I adjusted the watch', 'ajustar_sensor', 'principal'), dec('It is snug', 'sensor_firme')],
        }
      return { ...base, etiqueta: 'Suspect reading', variante: 'warn', texto: 'Waiting for the kit pulse-ox measurement on the onboard panel.', botoes: [] }
    case 'tempestade_solar':
      if (e.estado === 'aguardando_humano')
        return {
          ...base,
          etiqueta: `Solar storm${prazo(e)}`,
          variante: 'warn',
          titulo: 'Proton flux rising',
          texto: 'The route to the shelter is already lit (reversible). Take the crew now?',
          nota: d.adiado ? 'Waiting. I will ask again shortly.' : undefined,
          botoes: d.adiado ? [] : [dec('Shelter for everyone', 'confirmar', 'warn'), dec('Wait', 'adiar')],
        }
      if (d.fase === 'fluxo_caindo')
        return {
          ...base,
          etiqueta: 'Flux falling',
          variante: 'ok',
          titulo: 'Release the crew?',
          texto: `Your dose today: ${n0(r.eu.dose_msv_dia, 2)} mSv`,
          botoes: [dec('Release from shelter', 'liberar_abrigo', 'principal')],
        }
      return { ...base, etiqueta: 'In the shelter', variante: 'warn', texto: `Dose today: ${n0(r.eu.dose_msv_dia, 2)} mSv. Crew protected; I will say when it is safe to leave.`, botoes: [] }
    case 'prontidao_eva': {
      const p = (d.prontidao ?? {}) as Record<string, number>
      return {
        ...base,
        etiqueta: `Roster · ${String(d.tarefa ?? 'EVA')}`,
        variante: '',
        texto: `Elena's readiness: ${p.elena ?? '—'}% (short sleep, slower reaction). Kenji: ${p.kenji ?? '—'}%.`,
        nota: 'Cosmo does not take anyone off the roster. The decision is yours.',
        botoes: [dec('Swap in Kenji', 'trocar_escala', 'principal'), dec('Keep Elena', 'manter_escala')],
      }
    }
    case 'bem_estar':
      return {
        ...base,
        etiqueta: 'Only you see this',
        variante: 'roxo',
        texto: `I noticed ${String(d.padrao ?? 'a change in your pattern')}. Want to talk?`,
        botoes: [{ rotulo: 'Breathe 1 min', tipo: 'respirar' }, dec(contar, 'compartilhar'), dec('Just me', 'manter_privado')],
      }
    case 'ciclo':
      if (d.sintoma !== true)
        return {
          ...base,
          etiqueta: 'Only you see this',
          variante: 'roxo',
          texto: `${d.aviso_dias ? `In ${d.aviso_dias} day(s)` : 'In this window'}: cramps, bloating, or a lower mood. Are you feeling that?`,
          botoes: [dec('I am feeling it', 'confirmar_sintoma', 'principal'), dec('I am fine', 'falso_alarme')],
        }
      return {
        ...base,
        etiqueta: 'Only you see this',
        variante: 'roxo',
        texto:
          e.medico_local === 'terra'
            ? `No physician on board: if you share, only ${e.medico_nome}, in Houston, sees these symptoms and the request for light care. The CMO and the family do not.`
            : `If you tell ${marcus}, he sees only this: these symptoms and the request for light care. No alarm. The family does not see it.`,
        botoes: [{ rotulo: 'Breathe 1 min', tipo: 'respirar' }, dec(contar, 'compartilhar'), dec('Just me', 'manter_privado')],
      }
    case 'linha_de_base': {
      const ev = e.sugestao?.evidencias ?? []
      return {
        ...base,
        etiqueta: 'Outside your pattern · level 1',
        variante: '',
        texto: `The combination of your signals left your pattern${ev.length ? ` (${ev.map((k) => SINAL_CURTO[k] ?? k).join(', ')})` : ''}. No signal is critical on its own. How are you?`,
        nota: 'Your answer becomes a label for the next model training run.',
        botoes: [dec('This is my normal today', 'falso_alarme', 'principal'), dec('I am not well', 'confirmar_sintoma')],
      }
    }
    case 'hidratacao':
      return {
        ...base,
        etiqueta: 'Hydration',
        variante: 'agua',
        texto: `${n0(r.eu.agua_meta - r.eu.agua_ml_dia)} ml left to today's target. Drink 250 ml now?`,
        botoes: [dec('+250 ml', 'aceitar_cuidado', 'agua'), dec('Not now', 'dispensar')],
      }
    case 'modo_noite':
      if (e.estado === 'agendado')
        return {
          ...base,
          etiqueta: `Night mode${prazo(e)}`,
          variante: 'roxo',
          texto: 'I will warm the light and mute notices. It is reversible: you can veto it.',
          botoes: [dec('Veto', 'vetar')],
        }
      return { ...base, etiqueta: 'Night mode on', variante: 'ok', texto: 'Light at 2700 K and notices muted. Emergencies still come through.', botoes: [dec('Undo', 'desfazer')] }
    case 'arritmia':
      if (e.medico_local === 'terra')
        return {
          ...base,
          etiqueta: `${e.nome} needs you${prazo(e)}`,
          variante: 'crit',
          texto: 'No physician on board: start the safe actions (rest, O₂ 2 L/min, 12-lead ECG).',
          nota: `Protocol and medication: only with ${e.medico_nome}, in Houston.`,
          botoes: [dec('Start safe actions', 'iniciar_seguras', 'crit')],
        }
      return {
        ...base,
        etiqueta: `${e.nome} needs you${prazo(e)}`,
        variante: 'crit',
        texto: "Cosmo's protocol is waiting for a human.",
        nota: 'Medication stays with the medical officer.',
        botoes: [dec('Confirm protocol', 'confirmar', 'crit'), dec('Take over manually', 'assumir')],
      }
    default:
      return { ...base, etiqueta: e.tipo, variante: '', texto: 'Decide on the onboard panel.', botoes: [] }
  }
}

// ---------------------------------------------------------------- estado da tela
export function usarRelogio(quem: Ref<string>, intervaloMs = 1000) {
  const dados = shallowRef<ApiRelogio | null>(null)
  const erro = ref<string | null>(null)
  let emCurso = false

  async function carregar() {
    if (emCurso) return
    emCurso = true
    const tid = quem.value
    try {
      const r = await buscarRelogio(tid)
      if (tid === quem.value) dados.value = r
      conexao.value = 'api'
    } catch {
      dados.value = null
      conexao.value = 'offline'
    } finally {
      emCurso = false
    }
  }

  async function executar(f: () => Promise<unknown>) {
    try {
      erro.value = null
      await f()
    } catch (e) {
      erro.value = (e as Error).message
    } finally {
      await carregar()
    }
  }

  const decidir = (evento_id: string, acao: string) => executar(() => enviarDecisao(evento_id, acao, undefined, quem.value))
  const beber = () => executar(() => beberAgua(quem.value))
  const enviar = (tipo: string) => executar(() => enviarDoRelogio(quem.value, tipo))
  const respirou = () => executar(() => registrarRespiracao(quem.value))

  watch(quem, () => {
    dados.value = null
    carregar()
  })
  carregar()
  const id = setInterval(carregar, intervaloMs)
  onUnmounted(() => clearInterval(id))

  return { dados, erro, conexao, carregar, decidir, beber, respirou, enviar }
}

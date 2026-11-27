// Com a API no ar, a pergunta vai para POST /api/cosmo/chat (Cosmo do 8-backend, com a
// visão da superfície e a trilha de auditoria). Offline, responde com o mock abaixo.

import { tripulacaoMock, type Tripulante } from '@/mocks/tripulacao'
import { conexao, perguntarApi } from './api'
import type { RegistroTrilha } from './trilha'
import { statusNaveMock } from '@/mocks/nave'
import { DECISOES, KIT_MEDICO } from '@/mocks/decisoes'

export interface PerguntaCosmo {
  origem: 'painel' | 'relogio' | 'houston'
  tripulante_id?: string
  mensagem: string
}

export interface Fonte {
  titulo: string
  trecho?: string
}

export interface RespostaCosmo {
  resposta: string
  fontes: Fonte[]
  gerada_em: string
  // Só com a API: como a Cosmo respondeu, o que ela vê nesta superfície e a trilha.
  modo?: string
  visao?: string
  trilha?: RegistroTrilha
}

export async function perguntarCosmo(
  pergunta: PerguntaCosmo,
  opcoes: { signal?: AbortSignal; atrasoMs?: number } = {},
): Promise<RespostaCosmo> {
  if (conexao.value === 'api') {
    const superficie = pergunta.origem === 'painel' ? 'bordo' : pergunta.origem
    const r = await perguntarApi(pergunta.mensagem, superficie, pergunta.tripulante_id, opcoes.signal)
    return {
      resposta: r.resposta,
      fontes: r.fonte ? [{ titulo: r.fonte.titulo, trecho: r.fonte.referencia }] : [],
      gerada_em: new Date().toISOString(),
      modo: r.modo,
      visao: r.visao,
      trilha: r.trilha,
    }
  }

  await esperar(opcoes.atrasoMs ?? 900, opcoes.signal)
  return { ...responderMock(pergunta), gerada_em: new Date().toISOString() }
}

function esperar(ms: number, signal?: AbortSignal) {
  return new Promise<void>((ok, erro) => {
    const t = setTimeout(ok, ms)
    signal?.addEventListener('abort', () => {
      clearTimeout(t)
      erro(new DOMException('Question cancelled', 'AbortError'))
    })
  })
}

const NIVEL = ['optimal', 'caution', 'critical']

function resumo(t: Tripulante): string {
  const v = t.vitais
  return (
    `${t.nome}: ${NIVEL[t.nivel]}, HR ${v.fc} bpm, SpO₂ ${v.spo2}%, BP ${v.paSis}/${v.paDia}, ` +
    `homeostase ${t.homeostase}%. ${DECISOES[t.id]?.acompanhamento.itens[0] ?? ''}`
  ).trim()
}

function hormonal(t: Tripulante): Omit<RespostaCosmo, 'gerada_em'> {
  const h = t.hormonal
  if (!h) return { resposta: `${t.nome}'s profile has no hormonal context on record.`, fontes: [] }
  if (!h.compartilhado)
    return {
      resposta:
        `${t.nome} has not shared anything about the cycle with you. The calendar stays on her watch; ` +
        'method and phase do not appear on the panel, and nothing leaves without her consent.',
      fontes: [{ titulo: 'ADR-013 · cycle calendar on the watch' }],
    }
  return {
    resposta:
      `${t.nome} shared: ${h.resumo}. The state stays as it is and this is not a diagnosis. ` +
      'Method and phase do not appear on the panel. A kit analgesic only if she asks.',
    fontes: [{ titulo: 'ADR-014 · hormonal cycle, private by default' }],
  }
}

export function responderMock(p: PerguntaCosmo): Omit<RespostaCosmo, 'gerada_em'> {
  const texto = p.mensagem.toLowerCase()
  const citado = tripulacaoMock.find(
    (t) => texto.includes(t.id) || texto.includes(t.nome.toLowerCase()),
  )
  const alvo = citado ?? tripulacaoMock.find((t) => t.id === p.tripulante_id) ?? tripulacaoMock[0]!

  if (/kit|med(icine|ication)|stock|drug/.test(texto))
    return { resposta: KIT_MEDICO, fontes: [{ titulo: 'Medical kit inventory' }] }

  if (/cycle|hormon|menstru|pill|\biud\b|ovulat|estrog/.test(texto)) return hormonal(alvo)

  if (/houston|terra|sinal/.test(texto)) {
    const s = statusNaveMock
    return {
      resposta: s.houstonOnline
        ? `Houston is ${s.atrasoHouston} of signal away. What you decide here arrives there with that delay.`
        : 'Houston is out of range. I keep running on the ship’s local models.',
      fontes: [],
    }
  }

  if (citado || /summary|how (is|are)/.test(texto))
    return { resposta: resumo(alvo), fontes: [{ titulo: 'Vital signs from the watch and the medical kit' }] }

  if (/caution|attention|who|priority|today/.test(texto)) {
    const atencao = tripulacaoMock.filter((t) => t.nivel > 0)
    const estaveis = tripulacaoMock.filter((t) => t.nivel === 0).map((t) => t.nome)
    return {
      resposta:
        atencao.map((t) => `${t.nome}: ${t.destaque ?? NIVEL[t.nivel]}; worth a conversation today.`).join(' ') +
        ` Stable: ${estaveis.join(', ')}.`,
      fontes: [{ titulo: 'Crew status' }],
    }
  }

  return {
    resposta:
      'In this prototype I answer about the crew, the medical kit, Houston, and hormonal health. ' +
      'Try naming someone, as in "How is Elena?".',
    fontes: [],
  }
}

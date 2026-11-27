export interface Acao {
  chave: string
  rotulo: string
  feito: string
  // Com a API no ar: a decisão vira POST /api/decisoes { evento_id, acao, detalhe }.
  evento_id?: string
  acao_api?: string
  detalhe?: Record<string, unknown>
}

export interface Decisao {
  titulo: string
  texto: string
  acao?: Acao
  // Fluxo que o painel novo ainda não cobre (medicação com PIN, médico na Terra, ordem
  // permanente): o card manda para o painel completo em vez de decidir aqui.
  painelCompleto?: boolean
  urgente?: boolean
}

export interface Acompanhamento {
  titulo: string
  itens: string[]
  acao?: Acao
}

export interface CardDoTripulante {
  decisao?: Decisao
  acompanhamento: Acompanhamento
}

export const DECISOES: Record<string, CardDoTripulante> = {
  sarah: {
    acompanhamento: {
      titulo: 'No decision pending',
      itens: [
        'Routine ECG · Sarah · 14:00',
        'Bone density (DXA) · Kenji · Friday',
        "Elena's hydration is below target · tap her name to see",
      ],
    },
  },
  marcus: {
    acompanhamento: {
      titulo: 'Medical officer self-check',
      itens: [
        'Signals stable: you are fit to treat.',
        '7h05 of sleep and a 30 min workout done.',
        'Next self-check on Sunday.',
      ],
    },
  },
  elena: {
    acompanhamento: {
      titulo: 'Follow-up · Elena',
      itens: [
        'Hydration about halfway to target; the 08:30 reminder went unanswered.',
        'Two nights in a row with about 6h10 of sleep.',
        'Moderate stress with a full cupola maintenance schedule.',
      ],
      acao: {
        chave: 'elena-lembrete-agua',
        rotulo: "Send a water reminder to Elena's watch",
        feito: 'Reminder sent',
      },
    },
  },
  kenji: {
    decisao: {
      titulo: 'Resistive exercise · Kenji',
      texto:
        'Current load at 85% of plan. Cosmo suggests +5% this week to slow bone and muscle loss.',
      acao: { chave: 'kenji-carga', rotulo: "Approve this week's load", feito: 'Load approved' },
    },
    acompanhamento: {
      titulo: 'Follow-up · Kenji',
      itens: [
        'DXA (bone density) scheduled for Friday.',
        'Bone density −1.2% in 3 months, within what the mission expects.',
        'Every signal in the optimal range.',
      ],
    },
  },
}

export const KIT_MEDICO =
  'Portable O₂ at 92%, 18 ECG electrodes, 6 saline bags, defibrillator tested yesterday. Antiarrhythmics: stock for 2 full treatments.'

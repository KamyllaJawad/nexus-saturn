<script setup lang="ts">
// Console de Houston: a Terra vê o passado (o retrato que já atravessou o link).
// Com médico a bordo, parecer é revisão; sem médico a bordo, a médica de voo decide daqui.
import { computed, ref, watch } from 'vue'
import ListaTripulacao from '../components/ListaTripulacao.vue'
import PacienteHeader from '../components/PacienteHeader.vue'
import GradeSinais from '../components/GradeSinais.vue'
import CardSilhueta from '../components/CardSilhueta.vue'
import ChatCosmo from '../components/ChatCosmo.vue'
import TrilhaCosmo from '../components/TrilhaCosmo.vue'
import EventoHouston from '../components/EventoHouston.vue'
import StatusChip from '../components/StatusChip.vue'
import { pedir, paraTripulante, type ApiTripulante } from '@/servicos/api'
import { usarConsulta } from '@/servicos/consulta'
import { ajustarEquipe, hora, num, sono } from '@/servicos/formato'
import type { Trilha } from '@/servicos/trilha'
import type { Tripulante } from '@/mocks/tripulacao'

/* eslint-disable @typescript-eslint/no-explicit-any */
interface Console {
  missao: Record<string, any>
  dado_de: string | null
  tripulantes: ApiTripulante[]
  eventos: Record<string, any>[]
  compartilhados: Record<string, any>[]
  recebidos: Record<string, any>[]
  enviados: Record<string, any>[]
  trilha_cosmo: Trilha
}

const atual = ref('sarah')
const consola = usarConsulta<Console>(() => '/houston/console')
const serie = usarConsulta<{ gerada_em: string; fc: number }[]>(() => `/houston/serie/${atual.value}?segundos=60`)
const d = computed(() => consola.dados.value)
const m = computed(() => d.value?.missao ?? {})
const terra = computed(() => m.value.equipe?.local === 'terra')
watch(() => d.value?.missao.equipe, (eq) => ajustarEquipe(eq))

// Os componentes do painel recebem o retrato atrasado no mesmo formato. Houston não vê
// saúde hormonal: ela chega só no quadro "Compartilhado só com você", com consentimento.
const tripulantes = computed<Tripulante[]>(() =>
  (d.value?.tripulantes ?? []).map((t) => ({
    ...paraTripulante(t, { missao: m.value as any, avisos_compartilhados: [] }),
    destaque: `data from ${hora(t.gerada_em, true)}`,
    hormonal: undefined,
  })),
)
const tripulante = computed(() => tripulantes.value.find((t) => t.id === atual.value) ?? tripulantes.value[0])
const bruto = computed(() => d.value?.tripulantes.find((t) => t.tripulante_id === atual.value))

const alerta = computed(() => d.value?.eventos.find((e) => e.tipo === 'arritmia' && !['resolvido', 'encerrado'].includes(e.estado)))
const banner = computed(() => {
  if (!d.value) return null
  const mm = m.value
  if (mm.blackout)
    return {
      classe: 'semsinal',
      texto:
        `No signal since ${hora(d.value.dado_de, true)}. ${mm.motivo_blackout}. Showing the last data received; contact returns in ` +
        `${mm.volta_em}. ` +
        (terra.value
          ? `No physician on board: the CMO follows only the pre-approved protocols. Nothing leaves from here; for AF, standing order ${mm.ordem_permanente?.id} that you signed before the flight applies.`
          : 'The ship keeps deciding on board.'),
    }
  const a = alerta.value
  if (a)
    return {
      classe: 'alerta',
      texto:
        `Medical alert for ${a.nome}. This happened on board at ${hora(a.gerado_em, true)} and arrived here at ${hora(a.recebido_em, true)}: ` +
        (a.medico_local !== 'terra'
          ? 'the crew is already acting.'
          : a.medicacao?.via === 'ordem_permanente'
            ? 'with no signal, the CMO used the standing order; the review is yours, as an opinion.'
            : 'there is no physician on board, and the decision is yours.'),
    }
  if (mm.atraso_real_s >= 1)
    return {
      classe: '',
      texto: `You are seeing the past: this data left the ship ${mm.atraso_txt} ago${mm.comprimido ? ' (in the demo, 1 min of delay = 1 s)' : ''}. Link: ${mm.link}.`,
    }
  return { classe: '', texto: `Data nearly in real time via ${mm.link}.` }
})

// Frequência cardíaca recebida nos últimos 60 s
const spark = computed(() => {
  const pts = serie.dados.value ?? []
  if (pts.length < 2) return null
  const v = pts.map((p) => p.fc)
  const lo = Math.min(...v) - 2
  const hi = Math.max(...v) + 2
  const d = v.map((x, i) => `${i ? 'L' : 'M'}${((i / (v.length - 1)) * 600).toFixed(1)} ${(66 - ((x - lo) / (hi - lo)) * 62).toFixed(1)}`).join(' ')
  return { d, min: Math.min(...v), max: Math.max(...v) }
})

function enviarParecer(evento_id: string, texto: string) {
  return consola.executar(() => pedir('/houston/parecer', { evento_id, texto }))
}
function decidirTerra(corpo: { evento_id: string; acao: string; dose?: string; pin?: string; detalhe?: Record<string, unknown> }) {
  return consola.executar(() => pedir('/houston/decisao', corpo))
}
function marcarConversa(evento_id: string) {
  return decidirTerra({ evento_id, acao: 'marcar_conversa', detalhe: { hora: '19:00' } })
}
function situacao(x: any): { texto: string; classe: string } {
  if (x.estado === 'aplicada') return { texto: `arrived on board at ${hora(x.chegou_em, true)} and was applied`, classe: 'c-ok' }
  if (x.estado === 'não aplicada') return { texto: `arrived, but did not apply: ${x.motivo}`, classe: 'c-warn' }
  if (x.pacote_estado === 'fila') return { texto: 'queued: no signal', classe: 'c-warn' }
  return { texto: `on the way · arrives on board in ${x.falta_s} s`, classe: '' }
}
const tempoPacote = (p: any) =>
  p.estado === 'entregue'
    ? `generated ${hora(p.gerado_em, true)} · received ${hora(p.entregue_em, true)}`
    : p.estado === 'fila'
      ? 'queued: no signal'
      : `on the way · arrives in ${p.falta_s} s`
</script>

<template>
  <header class="topo">
    <div>
      <h1>{{ terra ? `Mission Control · ${m.equipe?.medico_nome}` : 'Mission Control · Houston' }}</h1>
      <p class="subtitulo">{{ terra ? 'Physician in charge · no physician on board' : 'Flight surgeon console' }}</p>
    </div>
    <div class="selos">
      <StatusChip :variante="m.blackout ? 'warn' : 'normal'">{{ m.blackout ? 'No signal' : `Delay ${m.atraso_txt ?? '—'}` }}</StatusChip>
      <StatusChip>Ship time {{ hora(m.hora_nave, true) }}</StatusChip>
      <StatusChip>Data from {{ hora(d?.dado_de, true) }}</StatusChip>
    </div>
  </header>
  <p v-if="banner" class="banner" :class="banner.classe">{{ banner.texto }}</p>
  <p v-if="!d" class="aviso-faixa offline">Waiting for the API. Houston needs it to receive what the ship sends.</p>
  <p v-if="consola.erro.value" class="aviso-faixa erro" role="alert">{{ consola.erro.value }}</p>

  <div v-if="d" class="layout">
    <div class="esquerda pilha">
      <ListaTripulacao v-if="tripulantes.length" v-model="atual" :tripulantes="tripulantes" />
      <p v-else class="nota">No data received yet.</p>
      <section class="cartao">
        <h3>Autonomy mode</h3>
        <p class="nota">{{ m.autonomia }}</p>
        <div v-if="m.ordem_permanente?.em_vigor" class="caixa ordem">
          <h5>Standing order {{ m.ordem_permanente.id }} · in effect</h5>
          <p class="nota">
            Signed by you on {{ m.ordem_permanente.assinada_em }}: {{ m.ordem_permanente.dose }} for AF, only with no signal, after the safe
            actions, and while AF is still present.
            <b v-if="m.blackout">It applies now: the ship has no signal.</b>
            <template v-else>With signal, you decide, from this console.</template>
          </p>
        </div>
      </section>
    </div>

    <main class="pilha centro">
      <template v-if="tripulante && bruto">
        <PacienteHeader :tripulante="tripulante" />
        <p class="meta">
          Generated on board at {{ hora(bruto.gerada_em, true) }}. The generation time takes precedence over when Earth received it.
        </p>
        <section class="cartao">
          <span class="etiqueta">Heart rate · last 60 s received</span>
          <template v-if="spark">
            <svg class="spark" viewBox="0 0 600 70" preserveAspectRatio="none" role="img" :aria-label="`HR received, from ${spark.min} to ${spark.max} bpm`">
              <path :d="spark.d" />
            </svg>
            <p class="meta">minimum {{ spark.min }} · maximum {{ spark.max }} bpm</p>
          </template>
          <p v-else class="nota">Not enough points yet.</p>
        </section>
        <div class="sinais-e-corpo">
          <GradeSinais :tripulante="tripulante" />
          <CardSilhueta :tripulante="tripulante" />
        </div>
        <div class="kv">
          <div><span>Skin</span><b>{{ num(bruto.temp_pele, 1) }} °C</b></div>
          <div><span>Sleep</span><b>{{ sono(bruto.sono_min_noite) }}</b></div>
          <div><span>Dose today</span><b>{{ num(bruto.dose_msv_dia, 2) }} mSv</b></div>
        </div>
        <p class="nota">
          Models on board at that instant: M1 {{ bruto.m1?.versao_modelo }}
          <template v-if="bruto.m1?.classe">({{ bruto.m1.classe === 'fa' ? 'atrial fibrillation' : bruto.m1.classe }}, P(AF) {{ num(bruto.m1.prob_fa, 2) }})</template>
          <template v-else>(did not fire: suspect signal)</template>
          · M2 {{ bruto.m2?.versao_modelo }} ({{ bruto.m2?.qualidade === 'bom' ? 'good' : bruto.m2?.qualidade === 'suspeito' ? 'suspect' : bruto.m2?.qualidade }}) · M3 {{ bruto.isolation_forest?.versao_modelo }}.
        </p>
      </template>

      <h2 class="secao">Events that have arrived</h2>
      <EventoHouston
        v-for="e in d.eventos"
        :key="e.id"
        :evento="e"
        :missao="m"
        @parecer="enviarParecer"
        @decidir="decidirTerra"
      />
      <p v-if="!d.eventos.length" class="cartao nota">No clinical event has arrived yet.</p>

      <template v-if="terra || d.compartilhados.length">
        <h2 class="secao c-roxo">Shared only with you</h2>
        <article v-for="c in d.compartilhados" :key="c.evento_id" class="cartao roxo">
          <h4>{{ c.nome }} · {{ c.tipo === 'bem_estar' ? 'well-being' : c.tipo === 'ciclo' ? 'cycle' : 'not well' }}</h4>
          <p>{{ c.resumo }}</p>
          <template v-if="c.tipo === 'bem_estar'">
            <p v-for="x in (c.minhas_decisoes ?? []).filter((y: any) => y.acao === 'marcar_conversa')" :key="x.enviada_em">
              You sent at {{ hora(x.enviada_em, true) }}: <b>{{ x.rotulo }}</b> · <span :class="situacao(x).classe">{{ situacao(x).texto }}</span>.
            </p>
            <div v-if="!(c.minhas_decisoes ?? []).some((y: any) => y.acao === 'marcar_conversa')" class="acoes">
              <button type="button" class="btn sm" :disabled="m.blackout" @click="marcarConversa(c.evento_id)">Schedule a private conversation at 19:00</button>
            </div>
          </template>
          <p class="meta">
            the person's own consent · generated {{ hora(c.gerado_em, true) }} · received {{ hora(c.recebido_em, true) }} · the CMO, the rest of
            Houston, and the family do not see this
          </p>
        </article>
        <p v-if="!d.compartilhados.length" class="cartao nota">
          Nothing shared with you. Without consent, mental health and cycle do not leave the watch.
        </p>
      </template>

      <h2 class="secao">Received from the ship</h2>
      <section class="cartao">
        <ul v-if="d.recebidos.length" class="pacotes">
          <li v-for="(p, i) in d.recebidos" :key="i" :class="`p${p.prioridade}`">
            <time>{{ tempoPacote(p) }} · P{{ p.prioridade }}</time>{{ p.rotulo }}
          </li>
        </ul>
        <p v-else class="nota">Nothing received yet this session.</p>
        <template v-if="d.enviados.length">
          <p class="etiqueta enviado">Sent to the ship</p>
          <ul class="pacotes">
            <li v-for="(p, i) in d.enviados" :key="i" :class="`p${p.prioridade}`">
              <time>{{ tempoPacote(p) }} · P{{ p.prioridade }}</time>{{ p.rotulo }}
            </li>
          </ul>
        </template>
      </section>

      <h2 class="secao">Cosmo trail · audit</h2>
      <div class="cartao"><TrilhaCosmo :trilha="d.trilha_cosmo" superficie="houston" /></div>

      <section class="cartao">
        <h3>What does not arrive here</h3>
        <p class="nota">
          {{
            terra
              ? `With no physician on board, mental health and cycle reach only ${m.equipe?.medico_nome}, with consent, in the “Shared only with you” panel. The rest of Houston and the family do not see them. Level 1 suggestions from the watch stay on the ship.`
              : 'Mental-health and cycle notices stay on the ship. Houston has no protocol or medication button: an opinion is a review, not a command.'
          }}
        </p>
      </section>
    </main>

    <ChatCosmo
      v-if="tripulante"
      class="chat"
      :tripulante="tripulante"
      superficie="houston"
      titulo="Cosmo Earth · copilot"
      saudacao="I am Cosmo Earth. I only know what has already crossed the link: every answer says when the data is from. With a physician on board, an opinion is a review; with no physician on board, the medical decision is yours."
    />
  </div>
</template>

<style scoped>
.topo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 24px 24px 16px;
}
.topo h1 {
  font-size: 20px;
}
.subtitulo {
  margin-top: 4px;
  font-size: 13px;
  color: #c4b5fd;
}
.banner {
  margin: 0 24px 12px;
  padding: 10px 14px;
  border-radius: 12px;
  border: 1px solid rgba(196, 181, 253, 0.35);
  background: rgba(139, 92, 246, 0.08);
  font-size: 13px;
  line-height: 1.5;
}
.banner.alerta {
  border-color: rgba(239, 68, 68, 0.55);
  background: rgba(239, 68, 68, 0.1);
}
.banner.semsinal {
  border-color: rgba(245, 158, 11, 0.55);
  background: rgba(245, 158, 11, 0.08);
}
.aviso-faixa {
  margin: 0 24px 12px;
}
.layout {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr) 360px;
  min-width: 0;
  border-top: 1px solid var(--linha);
}
.esquerda {
  min-width: 0;
  padding-bottom: 16px;
  border-right: 1px solid var(--linha);
}
.esquerda :deep(.lista) {
  border-right: 0;
}
.esquerda > .cartao {
  margin: 0 10px;
}
.centro {
  min-width: 0;
  padding: 16px 24px;
}
.sinais-e-corpo {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  align-items: start;
  gap: 12px;
}
.spark {
  display: block;
  width: 100%;
  height: 70px;
  margin-top: 6px;
}
.spark path {
  fill: none;
  stroke: #c4b5fd;
  stroke-width: 2;
  vector-effect: non-scaling-stroke;
}
.secao {
  margin-top: 6px;
  font-size: 15px;
  font-weight: 600;
}
.enviado {
  display: block;
  margin: 12px 0 6px;
}
.chat {
  align-self: start;
  position: sticky !important;
  top: 52px;
  height: calc(100vh - 64px);
  min-height: 520px;
}
@media (max-width: 1180px) {
  .layout {
    grid-template-columns: 200px minmax(0, 1fr);
  }
  .chat {
    grid-column: 1 / -1;
    position: relative !important;
    height: 460px;
    border-left: 0;
    border-top: 1px solid var(--linha);
  }
}
@media (max-width: 820px) {
  .topo {
    padding: 16px;
  }
  .banner,
  .aviso-faixa {
    margin: 0 16px 12px;
  }
  .layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .esquerda {
    border-right: 0;
    border-bottom: 1px solid var(--linha);
  }
  .esquerda :deep(.lista) {
    flex-direction: row;
    flex-wrap: wrap;
  }
  .esquerda :deep(.item) {
    width: auto;
    flex: 1 1 140px;
  }
  .centro {
    padding: 14px 16px;
  }
  .sinais-e-corpo {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

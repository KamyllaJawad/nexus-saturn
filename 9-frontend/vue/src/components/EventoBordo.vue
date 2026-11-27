<script setup lang="ts">
// Um evento no painel de bordo, com todos os fluxos do painel em JS puro: protocolo
// de FA, medicação com dose e PIN, médico só na Terra (ações seguras do CMO e espera
// pelo link), ordem permanente sem sinal, explicação da Cosmo e parecer de Houston.
import { computed, ref } from 'vue'
import { EU, pedir, type ApiEvento, type ApiMissao, type ApiTripulante } from '@/servicos/api'
import { ESTADO_EVENTO, FINAIS, hora, nome, num, TIPO } from '@/servicos/formato'

/* eslint-disable @typescript-eslint/no-explicit-any */
const props = defineProps<{ evento: ApiEvento; missao: ApiMissao; tripulantes: ApiTripulante[] }>()
const emit = defineEmits<{
  decidir: [corpo: { evento_id: string; acao: string; dose?: string; pin?: string; detalhe?: Record<string, unknown> }]
}>()

const e = computed(() => props.evento)
const d = computed(() => e.value.dados as Record<string, any>)
const m = computed(() => props.missao)
const fim = computed(() => FINAIS.includes(e.value.estado))
const meu = computed(() => e.value.responsavel_id === EU)
const terra = computed(() => e.value.medico_local === 'terra')
const med = computed(() => d.value.medicacao as Record<string, any> | undefined)
const sugestao = computed(() => (e.value.sugestao ?? {}) as Record<string, any>)

const classe = computed(() => {
  if (e.value.tipo === 'bem_estar') return 'roxo'
  if (e.value.tipo === 'arritmia' && !fim.value) return 'crit'
  return fim.value ? 'fim' : ''
})

// Campos digitados (dose, PIN, medição do kit)
const dose = ref('')
const pin = ref('')
const kit = ref(97)

function decidir(acao: string, extra: { dose?: string; pin?: string; detalhe?: Record<string, unknown> } = {}) {
  emit('decidir', { evento_id: e.value.id, acao, ...extra })
}
function liberarMedicacao() {
  decidir('liberar_medicacao', { dose: dose.value.trim(), pin: pin.value.trim() })
}
function aplicarOrdem() {
  const op = m.value.ordem_permanente
  if (!op) return
  if (!window.confirm(`Apply ${op.dose} under standing order ${op.id}? It is signed by you and goes up as P1.`)) return
  decidir('ordem_permanente')
}

// "Por que a Cosmo sugeriu isso?"
const explicacao = ref<Record<string, any> | null>(null)
async function alternarExplicacao() {
  explicacao.value = explicacao.value ? null : await pedir<Record<string, any>>(`/eventos/${e.value.id}/explicacao`)
}

const ordem = computed(() => {
  const op = m.value.ordem_permanente
  if (!op || !op.em_vigor || !m.value.blackout) return null
  const criterios: [string, boolean][] = [
    ['No physician on board', true],
    ['No signal with Earth', !!m.value.blackout],
    ['Safe actions started', !!d.value.seguras],
    ['M1 still sees AF on the last reading', !!d.value.fa_agora],
    ['No dose applied in this event', !d.value.medicacao],
  ]
  return { op, criterios, ok: criterios.every(([, v]) => v) }
})

const esperaTerra = computed(() => {
  if (m.value.blackout)
    return {
      aviso: true,
      texto:
        `No signal and no physician on board: only the pre-approved protocols. ${e.value.medico_nome}'s decision stays blocked until ` +
        `contact returns (${m.value.volta_em ?? '—'})${e.value.tipo === 'arritmia' ? '; for AF, the standing order she signed before the flight applies' : ''}.`,
    }
  const total = m.value.comprimido && m.value.atraso_demo_s ? ` (in the demo, about ${Math.round(2 * m.value.atraso_demo_s)} s in total)` : ''
  return {
    aviso: false,
    texto:
      `The alert left for Houston at ${hora(e.value.gerado_em, true)}. ${e.value.medico_nome}'s reply takes a round trip: ` +
      `${m.value.atraso_txt} each way${total}. From here you cannot see her packet on the way.`,
  }
})

const confirmacaoTerra = computed(() => e.value.decisoes.find((x) => x.acao === 'confirmar'))
const primeiraDecisao = computed(() => e.value.decisoes[0])
const ultimaDecisao = computed(() => e.value.decisoes[e.value.decisoes.length - 1])

const faseTempestade = computed(() =>
  e.value.estado === 'aguardando_humano'
    ? 'waiting for the commander'
    : d.value.fase === 'fluxo_caindo'
      ? 'flux falling, the commander decides the exit'
      : fim.value
        ? 'closed'
        : 'crew in the shelter',
)
</script>

<template>
  <article class="cartao evento" :class="classe">
    <h4>
      {{ TIPO[e.tipo] ?? e.tipo }} · {{ e.nome }}
      <span class="selo">{{ ESTADO_EVENTO[e.estado] ?? e.estado }}</span>
      <span v-if="!fim && e.prazo_restante_s != null" class="selo warn">{{ e.prazo_restante_s }} s</span>
    </h4>

    <!-- ============ Arritmia sem médico a bordo ============ -->
    <template v-if="e.tipo === 'arritmia' && terra">
      <template v-if="e.estado === 'aguardando_humano'">
        <p><b>Cosmo proposes a protocol · confidence {{ Math.round((sugestao.confianca ?? 0) * 100) }}%</b> ({{ sugestao.versao_modelo }})</p>
        <ol>
          <li>Stop the effort; {{ e.nome }} seated at rest.</li>
          <li>O₂ by mask at 2 L/min.</li>
          <li>12-lead ECG with the kit.</li>
          <li>Defibrillator on standby; reassess in 10 min.</li>
          <li>Kit antiarrhythmic: only with {{ e.medico_nome }}'s release.</li>
        </ol>
        <div class="caixa terra">
          <h5>Medical decision on Earth · {{ e.medico_nome }}</h5>
          <p>
            There is no physician on board: confirming the protocol and releasing the antiarrhythmic is hers, on the Houston console. You start only the
            safe actions.
          </p>
          <p v-if="d.seguras" class="c-ok">
            ✓ Safe actions in progress since {{ hora(d.seguras.quando, true) }}, by {{ nome(d.seguras.por) }}: {{ d.seguras.acoes }}.
          </p>
          <template v-else-if="meu">
            <div class="acoes"><button type="button" class="btn crit sm" @click="decidir('iniciar_seguras')">Start safe actions (rest, O₂, ECG)</button></div>
            <p class="meta">Pre-approved in the protocol: they do not wait for the delay.</p>
          </template>
          <p v-else class="c-warn">Deadline passed: the safe actions moved to {{ e.responsavel_nome }}.</p>
          <p :class="{ 'c-warn': esperaTerra.aviso }">{{ esperaTerra.texto }}</p>
        </div>
      </template>
      <template v-else-if="med && med.via === 'ordem_permanente'">
        <p>
          Plan with no signal: <b>standing order {{ med.ordem }}</b>, signed by {{ nome(med.liberada_por) }} on {{ med.quando }}, before the
          flight.
        </p>
        <ul>
          <li>{{ d.seguras ? `Rest and O₂ since ${hora(d.seguras.quando, true)} (CMO safe actions)` : 'Rest and O₂ 2 L/min' }}</li>
          <li>12-lead ECG</li>
          <li>{{ med.dose }}: applied by {{ nome(med.aplicada_por) }} at {{ hora(med.aplicada_em, true) }}</li>
        </ul>
        <p class="meta">The use went up as P1{{ m.blackout ? ' and is queued until the signal returns' : '' }}; {{ e.medico_nome }} reviews it as an opinion.</p>
      </template>
      <template v-else-if="e.estado === 'em_execucao' || e.estado === 'resolvido'">
        <p v-if="confirmacaoTerra">
          Protocol confirmed by {{ e.medico_nome }}, in Houston: the decision arrived on board at {{ hora(confirmacaoTerra.decidida_em, true) }}.
        </p>
        <ul>
          <li>{{ d.seguras ? `Rest and O₂ since ${hora(d.seguras.quando, true)} (CMO safe actions)` : 'Rest and O₂ 2 L/min' }}</li>
          <li>12-lead ECG</li>
          <li v-if="!med">Antiarrhythmic: only if {{ e.medico_nome }} releases it, from Houston</li>
          <li v-else-if="med.aplicada">
            Antiarrhythmic {{ med.dose }}: released by {{ nome(med.liberada_por) }}, applied by {{ nome(med.aplicada_por) }} at
            {{ hora(med.aplicada_em, true) }}
          </li>
          <li v-else>{{ nome(med.liberada_por) }}'s release arrived at {{ hora(med.quando, true) }}: {{ med.dose }}</li>
        </ul>
        <template v-if="med && !med.aplicada && e.estado === 'em_execucao'">
          <div class="acoes"><button type="button" class="btn warn sm" @click="decidir('aplicar_medicacao')">Apply the prescribed dose</button></div>
          <p class="meta">You apply the dose the physician set. The dose does not change here.</p>
        </template>
        <p v-if="!med && e.estado === 'em_execucao' && m.blackout" class="c-warn">{{ esperaTerra.texto }}</p>
      </template>
      <p v-else-if="ultimaDecisao">
        Declined by {{ nome(ultimaDecisao.humano_id) }}, in Houston: false alarm. The decline became a label for the next M1 training run.
      </p>

      <div v-if="ordem" class="caixa ordem">
        <h5>Standing order {{ ordem.op.id }} · signed by {{ ordem.op.assinada_por_nome }} on {{ ordem.op.assinada_em }}</h5>
        <p>{{ ordem.op.titulo }}: <b>{{ ordem.op.dose }}</b>. The dose does not change here.</p>
        <ul class="criterios">
          <li v-for="[t, v] in ordem.criterios" :key="t" :class="v ? 'c-ok' : 'c-warn'">{{ v ? '✓' : '✗' }} {{ t }}</li>
        </ul>
        <div class="acoes">
          <button type="button" class="btn warn sm" :disabled="!ordem.ok" @click="aplicarOrdem">Apply the standing-order dose</button>
        </div>
        <p class="meta">{{ ordem.op.depois }}</p>
      </div>
    </template>

    <!-- ============ Arritmia com médico a bordo ============ -->
    <template v-else-if="e.tipo === 'arritmia'">
      <template v-if="e.estado === 'aguardando_humano'">
        <p><b>Cosmo proposes a protocol · confidence {{ Math.round((sugestao.confianca ?? 0) * 100) }}%</b> ({{ sugestao.versao_modelo }})</p>
        <ol>
          <li>Stop the effort; {{ e.nome }} seated at rest.</li>
          <li>O₂ by mask at 2 L/min.</li>
          <li>12-lead ECG with the kit.</li>
          <li>Defibrillator on standby; reassess in 10 min.</li>
          <li>Kit antiarrhythmic: only with your release, as a separate step.</li>
        </ol>
        <p>
          Nothing is applied without a human confirmation.
          <b v-if="!meu" class="c-warn">Deadline passed: escalated to {{ e.responsavel_nome }}.</b>
        </p>
        <div v-if="meu" class="acoes">
          <button type="button" class="btn crit sm" @click="decidir('confirmar')">Confirm protocol</button>
          <button type="button" class="btn sm" @click="decidir('assumir')">Take over manually</button>
          <button
            type="button"
            class="btn sm"
            @click="decidir('recusar', { detalhe: { motivo: 'false alarm, assessed by the medical officer' } })"
          >
            Decline: false alarm
          </button>
        </div>
      </template>
      <template v-else-if="(e.estado === 'em_execucao' || e.estado === 'resolvido') && primeiraDecisao">
        <p>
          {{ d.conduta === 'manual care' || d.conduta === 'atendimento manual' ? 'Manual care' : "Cosmo's protocol" }} confirmed by
          {{ nome(primeiraDecisao.humano_id) }} at {{ hora(primeiraDecisao.decidida_em, true) }}.
        </p>
        <ul>
          <li>Rest and O₂ 2 L/min</li>
          <li>12-lead ECG</li>
          <li>
            {{ med ? `Antiarrhythmic released: ${med.dose}, by ${nome(med.liberada_por)} at ${hora(med.quando, true)}` : 'Antiarrhythmic: waiting for your release' }}
          </li>
        </ul>
        <template v-if="!med && e.estado === 'em_execucao'">
          <form class="acoes" @submit.prevent="liberarMedicacao">
            <input v-model="dose" class="entrada" placeholder="Dose (you set it)" size="16" aria-label="Dose" />
            <input v-model="pin" class="entrada" placeholder="PIN" size="5" type="password" aria-label="PIN" />
            <button type="submit" class="btn warn sm">Release medication</button>
          </form>
          <p class="meta">Demo PIN: 2026. Medication is never automatic.</p>
        </template>
        <p v-if="!d.parecer" class="meta">Houston receives it with the mission delay and reviews later. The decision is onboard.</p>
      </template>
      <p v-else-if="primeiraDecisao">
        Declined by {{ nome(primeiraDecisao.humano_id) }}: false alarm. The decline became a label for the next M1 training run.
      </p>
    </template>

    <!-- ============ Leitura suspeita ============ -->
    <template v-else-if="e.tipo === 'sensor_suspeito'">
      <p v-if="e.estado === 'confirmacao_astronauta'">
        SpO₂ of {{ num(d.spo2) }}% with a suspect signal. Cosmo asked {{ e.nome }} whether the watch is loose. Not an alarm yet.
      </p>
      <template v-else-if="e.estado === 'aguardando_humano'">
        <p>
          SpO₂ of {{ num(d.spo2) }}% on the watch with a low-quality signal ({{ d.motivo ?? '' }}). It arrived here because {{ d.escalou_por }}.
          Cosmo's suggestion: measure with the kit finger oximeter.
        </p>
        <form class="acoes" @submit.prevent="decidir('registrar_kit', { detalhe: { spo2_kit: Number(kit) } })">
          <input v-model="kit" class="entrada" size="4" inputmode="numeric" aria-label="SpO₂ measured with the kit" />
          <button type="submit" class="btn principal sm">Record kit measurement</button>
        </form>
      </template>
      <p v-else>{{ d.desfecho ?? '' }}. It became a label for M2.</p>
    </template>

    <!-- ============ Tempestade solar ============ -->
    <template v-else-if="e.tipo === 'tempestade_solar'">
      <p>Route to the shelter lit automatically (level 4, reversible). Status: {{ faseTempestade }}.</p>
      <div class="kv">
        <div v-for="t in tripulantes" :key="t.tripulante_id"><span>{{ t.nome }}</span><b>{{ num(t.dose_msv_dia, 2) }} mSv</b></div>
      </div>
      <p class="meta">The shelter decision is the commander's; you follow the dose.</p>
    </template>

    <!-- ============ Prontidão para a EVA ============ -->
    <template v-else-if="e.tipo === 'prontidao_eva'">
      <div class="kv">
        <div v-for="(v, k) in d.prontidao ?? {}" :key="k">
          <span>{{ nome(String(k)) }}</span><b :class="{ 'c-warn': Number(v) < 70 }">{{ v }}%</b>
        </div>
      </div>
      <p>{{ d.resultado ? `Commander's decision: ${d.resultado}.` : `${d.motivo}. The roster decision is the commander's.` }}</p>
    </template>

    <!-- ============ Dor de cabeça e CO₂ ============ -->
    <template v-else-if="e.tipo === 'dor_de_cabeca'">
      <p>
        Cosmo matched {{ e.nome }}'s complaint with cabin air: CO₂ at {{ num(d.co2, 1) }} mmHg at the time of the complaint (target under 3) and
        {{ (d.outros_com_sintoma ?? []).length }} more crew members with symptoms. Leading hypothesis: elevated CO₂. To rule out:
        {{ sugestao.alternativa }}.
      </p>
      <ul>
        <li>
          {{ d.ar === 'feito' ? `✓ Air adjusted by Elena: ${num(m.cabine.co2, 1)} mmHg` : d.ar ? '… Elena adjusting the CO₂ filters' : 'Air adjustment: pending' }}
        </li>
        <li>
          {{
            d.exame === 'feito'
              ? '✓ Ocular ultrasound done; images sent to Houston for a reading'
              : d.exame
                ? '… Guided ultrasound in progress'
                : terra
                  ? `Ocular ultrasound: waiting for ${e.medico_nome}'s approval`
                  : 'Ocular ultrasound: waiting for your approval'
          }}
        </li>
      </ul>
      <template v-if="!fim">
        <div v-if="terra && e.estado === 'aguardando_humano'" class="caixa terra">
          <h5>Medical decision on Earth · {{ e.medico_nome }}</h5>
          <p>With no physician on board, the ocular ultrasound (SANS) is approved from Houston. The air adjustment does not wait.</p>
          <p v-if="d.seguras" class="c-ok">✓ Safe actions in progress since {{ hora(d.seguras.quando, true) }}: {{ d.seguras.acoes }}.</p>
          <div v-else-if="meu" class="acoes">
            <button type="button" class="btn crit sm" @click="decidir('iniciar_seguras')">Start safe actions (rest and air adjustment)</button>
          </div>
          <p :class="{ 'c-warn': esperaTerra.aviso }">{{ esperaTerra.texto }}</p>
        </div>
        <div v-else-if="!terra" class="acoes">
          <button v-if="!d.ar" type="button" class="btn sm" @click="decidir('pedir_ajuste_ar')">Ask Elena to adjust the air</button>
          <button v-if="!d.exame" type="button" class="btn principal sm" @click="decidir('aprovar_exame')">Approve guided ultrasound</button>
        </div>
      </template>
    </template>

    <!-- ============ Bem-estar (compartilhado com consentimento) ============ -->
    <template v-else-if="e.tipo === 'bem_estar'">
      <p>{{ e.nome }} authorized only you to see this summary, with no recordings: {{ d.padrao }}.</p>
      <div v-if="e.estado === 'em_execucao'" class="acoes">
        <button type="button" class="btn sm" @click="decidir('marcar_conversa', { detalhe: { hora: '19:00' } })">Schedule a conversation at 19:00</button>
      </div>
      <p v-else-if="d.conversa">Conversation scheduled at {{ d.conversa }}.</p>
    </template>

    <!-- ============ Modo noite ============ -->
    <p v-else-if="e.tipo === 'modo_noite'">
      Level 4 action, reversible:
      {{ e.estado === 'agendado' ? 'scheduled, with a veto window' : e.estado === 'aplicado' ? 'applied, can be undone' : d.desfecho || 'closed' }}.
    </p>

    <!-- Explicação e parecer (arritmia) -->
    <template v-if="e.tipo === 'arritmia'">
      <div v-if="e.estado === 'aguardando_humano'" class="acoes">
        <button type="button" class="btn sm" @click="alternarExplicacao">
          {{ explicacao ? 'Hide explanation' : 'Why did Cosmo suggest this?' }}
        </button>
      </div>
      <div v-if="explicacao" class="caixa explica">
        <b>Evidence that weighed most</b><br />{{ (explicacao.evidencias ?? []).join(' · ') }}<br />
        <b>Alternative to consider</b><br />{{ explicacao.alternativa }}<br />
        <b>Protocol cited</b><br />{{ explicacao.protocolo?.titulo }}: {{ explicacao.protocolo?.trecho }}<br /><i>{{ explicacao.protocolo?.fonte }}</i><br />
        <b>Models</b><br />
        <template v-for="x in explicacao.modelos ?? []" :key="x">{{ x }}<br /></template>
      </div>
      <div v-if="d.parecer" class="caixa explica">
        <b>Houston opinion</b> (a review, not a command)<br />{{ d.parecer.texto }}<br />
        <i>Sent {{ hora(d.parecer.enviado_em, true) }} · arrived on board {{ hora(d.parecer.recebido_em, true) }}</i>
      </div>
      <p v-if="e.estado === 'resolvido'" class="c-ok">
        Case resolved: no AF on M1 and SpO₂ out of the critical band for 10 readings in a row.
      </p>
    </template>

    <p class="meta rodape-evento">
      level {{ e.nivel_autonomia }} · owner: {{ e.responsavel_nome }} · opened {{ hora(e.gerado_em, true) }}
      <template v-if="e.escalonamentos"> · {{ e.escalonamentos }} escalation(s)</template>
    </p>
  </article>
</template>

<style scoped>
.evento ol,
.evento ul {
  margin-top: 6px;
}
.criterios {
  list-style: none;
  padding-left: 0 !important;
}
.rodape-evento {
  margin-top: 10px;
}
</style>

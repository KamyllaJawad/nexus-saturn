<script setup lang="ts">
// Um evento que já chegou a Houston. Com médico a bordo, Houston só revisa por
// parecer. Sem médico a bordo, a decisão médica sai daqui, assinada pela médica de
// voo, e só vale quando o pacote chega à nave.
import { computed, ref } from 'vue'
import { ESTADO_EVENTO, FINAIS, hora, nome, TIPO } from '@/servicos/formato'

/* eslint-disable @typescript-eslint/no-explicit-any */
const props = defineProps<{ evento: Record<string, any>; missao: Record<string, any> }>()
const emit = defineEmits<{
  parecer: [evento_id: string, texto: string]
  decidir: [corpo: { evento_id: string; acao: string; dose?: string; pin?: string; detalhe?: Record<string, unknown> }]
}>()

const e = computed(() => props.evento)
const m = computed(() => props.missao)
const fim = computed(() => FINAIS.includes(e.value.estado))
const deTerra = computed(() => e.value.medico_local === 'terra')
const bloqueado = computed(() => !!m.value.blackout)
const minhas = computed<any[]>(() => e.value.minhas_decisoes ?? [])
const tem = (a: string) => minhas.value.find((x) => x.acao === a && x.estado !== 'não aplicada')
const conduta = computed(() => tem('confirmar') || tem('recusar'))
const sg = computed(() => e.value.acoes_seguras)
const med = computed(() => e.value.medicacao)

const ACAO: Record<string, string> = {
  iniciar_seguras: 'safe actions started by the CMO',
  aplicar_medicacao: 'dose applied by the CMO',
  liberar_medicacao: 'medication released',
  confirmar: 'protocol confirmed',
  assumir: 'manual care',
  recusar: 'declined',
  aprovar_exame: 'exam approved',
  ordem_permanente: 'standing order applied by the CMO, with no signal',
}

const parecer = ref(
  'Agrees with the plan. Keep O₂ for 20 min, repeat a 12-lead ECG in 1 h, and hold exercise for 24 h.',
)
const dose = ref('')
const pin = ref('')

function situacao(x: any): { texto: string; classe: string } {
  if (x.estado === 'aplicada') return { texto: `arrived on board at ${hora(x.chegou_em, true)} and was applied`, classe: 'c-ok' }
  if (x.estado === 'não aplicada') return { texto: `arrived, but did not apply: ${x.motivo}`, classe: 'c-warn' }
  if (x.pacote_estado === 'fila') return { texto: 'queued: no signal', classe: 'c-warn' }
  return { texto: `on the way · arrives on board in ${x.falta_s} s`, classe: '' }
}
const decidir = (acao: string, extra: { dose?: string; pin?: string; detalhe?: Record<string, unknown> } = {}) =>
  emit('decidir', { evento_id: e.value.id, acao, ...extra })
</script>

<template>
  <article class="cartao" :class="[{ crit: e.tipo === 'arritmia' && !fim, fim }]">
    <h4>
      {{ TIPO[e.tipo] ?? e.tipo }} · {{ e.nome }} <span class="selo">{{ ESTADO_EVENTO[e.estado] ?? e.estado }}</span>
    </h4>
    <p v-if="e.sugestao">
      Suggestion from Cosmo on board: {{ e.sugestao.texto }} (confidence {{ Math.round((e.sugestao.confianca ?? 0) * 100) }}%,
      {{ e.sugestao.versao_modelo }}).
    </p>

    <!-- Sem médico a bordo: a decisão médica é daqui -->
    <div v-if="deTerra && ['arritmia', 'dor_de_cabeca'].includes(e.tipo)" class="caixa" :class="med?.via === 'ordem_permanente' ? 'ordem' : 'terra'">
      <template v-if="med && med.via === 'ordem_permanente'">
        <h5>Standing order {{ med.ordem }} was used</h5>
        <p>
          With no signal, {{ nome(med.aplicada_por) }} (CMO) applied {{ med.dose }} at {{ hora(med.aplicada_em, true) }}, after the safe
          actions<template v-if="sg"> ({{ hora(sg.quando, true) }})</template>. There is nothing to release from here: the review is yours, as an opinion.
        </p>
      </template>
      <template v-else>
        <h5>{{ fim ? 'Medical decision on Earth' : 'You decide: there is no physician on board' }}</h5>
        <p>
          {{ sg ? `The CMO started the safe actions at ${hora(sg.quando, true)}: ${sg.acoes}.` : 'The CMO safe actions are not in what has arrived yet.' }}
          {{
            e.tipo === 'arritmia'
              ? 'Cosmo proposes rest, O₂ 2 L/min, a 12-lead ECG, and a kit antiarrhythmic.'
              : 'Cosmo suggests a guided ocular ultrasound to rule out SANS.'
          }}
        </p>
        <p v-for="(x, i) in minhas" :key="i">
          You sent at {{ hora(x.enviada_em, true) }}: <b>{{ x.rotulo }}</b><template v-if="x.dose"> ({{ x.dose }})</template> ·
          <span :class="situacao(x).classe">{{ situacao(x).texto }}</span>.
        </p>

        <div v-if="!fim && e.estado === 'aguardando_humano' && !conduta" class="acoes">
          <template v-if="e.tipo === 'arritmia'">
            <button type="button" class="btn crit sm" :disabled="bloqueado" @click="decidir('confirmar')">Confirm protocol</button>
            <button type="button" class="btn sm" :disabled="bloqueado" @click="decidir('recusar')">Decline: false alarm</button>
          </template>
          <template v-else-if="!tem('aprovar_exame')">
            <button type="button" class="btn principal sm" :disabled="bloqueado" @click="decidir('aprovar_exame')">Approve ocular ultrasound</button>
            <button type="button" class="btn sm" :disabled="bloqueado" @click="decidir('recusar')">Decline</button>
          </template>
        </div>

        <template v-if="e.tipo === 'arritmia' && !fim && (tem('confirmar') || e.estado === 'em_execucao')">
          <p v-if="tem('liberar_medicacao') && med?.aplicada" class="c-ok">
            The CMO recorded the dose application at {{ hora(med.aplicada_em, true) }}.
          </p>
          <template v-else-if="!tem('liberar_medicacao')">
            <form class="acoes" @submit.prevent="decidir('liberar_medicacao', { dose: dose.trim(), pin: pin.trim() })">
              <input v-model="dose" class="entrada" placeholder="Dose (you set it)" size="16" aria-label="Dose" />
              <input v-model="pin" class="entrada" placeholder="PIN" size="5" type="password" aria-label="PIN" />
              <button type="submit" class="btn warn sm" :disabled="bloqueado">Release antiarrhythmic</button>
            </form>
            <p class="meta">Medication is always a separate step. Demo PIN: 2026. The CMO applies it when the release arrives.</p>
          </template>
        </template>

        <p v-if="bloqueado" class="c-warn">No signal: nothing leaves here until contact returns. On board, only pre-approved protocols.</p>
        <p v-else-if="!fim" class="meta">
          Each decision arrives on board in {{ m.atraso_txt }}{{ m.comprimido ? ' (in the demo, 1 min = 1 s)' : '' }} and only applies when it arrives.
        </p>
      </template>
    </div>

    <p v-if="e.decisao">
      {{ e.decisao.humano_id === 'rivera' ? 'Your decision, applied on board' : 'Onboard decision' }}:
      <b>{{ ACAO[e.decisao.acao] ?? String(e.decisao.acao).replace(/_/g, ' ') }}</b> by {{ nome(e.decisao.humano_id) }} at
      {{ hora(e.decisao.decidida_em, true) }}<template v-if="e.decisao.dose"> · dose {{ e.decisao.dose }}</template>.
    </p>
    <p v-else-if="!deTerra">The onboard human's decision has not arrived yet.</p>

    <p class="meta">
      generated {{ hora(e.gerado_em, true) }} · last packet sent {{ hora(e.enviado_em, true) }} · received {{ hora(e.recebido_em, true) }}
    </p>

    <p v-if="e.parecer_entregue" class="c-ok">Opinion delivered on board.</p>
    <form v-else class="parecer" @submit.prevent="parecer.trim() && emit('parecer', e.id, parecer.trim())">
      <textarea v-model="parecer" class="entrada" aria-label="Opinion for the ship"></textarea>
      <div class="acoes">
        <button type="submit" class="btn principal sm" :disabled="bloqueado">Send opinion to the ship</button>
        <span class="meta">arrives on board in {{ m.atraso_txt }}</span>
      </div>
    </form>
  </article>
</template>

<style scoped>
.parecer {
  margin-top: 8px;
}
</style>

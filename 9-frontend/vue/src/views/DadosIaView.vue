<script setup lang="ts">
// Dados e IA: do sensor ao modelo, com o humano no circuito. Lakehouse, métricas
// medidas, rótulo → retreino → modo sombra → aprovação médica e auditoria encadeada.
import { computed, ref, watch } from 'vue'
import { pedir } from '@/servicos/api'
import { usarConsulta } from '@/servicos/consulta'
import { ajustarEquipe, hora, nome, num, TRIPULACAO } from '@/servicos/formato'

/* eslint-disable @typescript-eslint/no-explicit-any */
const painel = usarConsulta<Record<string, any>>(() => '/ia/painel', 2500)
const quem = ref('sarah')
const analise = usarConsulta<Record<string, any>>(() => `/ia/analise/${quem.value}`, 1500)
const auditoria = usarConsulta<Record<string, any>>(() => '/auditoria?limite=14', 1500)
const missao = usarConsulta<Record<string, any>>(() => '/missao', 1500)

const p = computed(() => painel.dados.value)
watch(() => p.value?.equipe, (eq) => ajustarEquipe(eq))
// Quem aprova é o médico da missão: o Dr. Marcus a bordo ou, sem médico a bordo, a Dra. Rivera.
const medico = computed(() => p.value?.equipe?.medico_id ?? 'marcus')
const outro = computed(() => (medico.value === 'marcus' ? 'kenji' : 'marcus'))

const ocupado = ref<string | null>(null)
async function retreinar(peca: string) {
  ocupado.value = peca
  try {
    await painel.executar(() => pedir('/ia/retreinar', { peca, humano_id: medico.value }))
  } finally {
    ocupado.value = null
  }
}
const modelo = (peca: string, acao: 'aprovar' | 'rejeitar', humano_id = medico.value) =>
  painel.executar(() => pedir(`/ia/modelos/${peca}/${acao}`, { peca, humano_id }))

const linhas = (itens: any[] = []) => itens

const ROTULO: Record<string, string> = {
  sintetico: 'synthetic',
  fa: 'atrial fibrillation',
  outro: 'other',
  ruidoso: 'noisy',
  bom: 'good',
  suspeito: 'suspect',
  normal: 'normal',
  anomalia: 'anomaly',
  ativo: 'in service',
  sombra: 'shadow',
  rejeitado: 'rejected',
  regressao_logistica: 'logistic regression',
  random_forest: 'random forest',
  confirmar: 'confirm',
  recusar: 'decline',
  assumir: 'take over',
  registrar_kit: 'record the kit',
  sensor_firme: 'watch is snug',
  ajustar_sensor: 'adjust the watch',
  evento: 'event',
  rotulo: 'label',
  modelo: 'model',
  consentimento: 'consent',
  decisao: 'decision',
  detectado: 'detected',
  confirmacao_astronauta: 'confirming with the person',
  proposto: 'proposed',
  aguardando_humano: 'awaiting a human',
  escalonado: 'escalated',
  decidido: 'decided',
  em_execucao: 'in progress',
  resolvido: 'resolved',
  encerrado: 'closed',
  agendado: 'scheduled, with a veto',
  aplicado: 'applied',
  'a caminho': 'on the way',
  aplicada: 'applied',
  'não aplicada': 'not applied',
  apresentador: 'presenter',
  sugestao: 'suggestion',
  sugeriu: 'suggested',
}
const ARQUIVO: Record<string, string> = {
  'sintetico/vitais_minuto.csv': 'synthetic/vitals_per_minute.csv',
  'sintetico/ficha.csv': 'synthetic/crew_record.csv',
  'vitais.csv': 'vitals.csv',
  'ecg_atributos.csv': 'ecg_features.csv',
  'm2_qualidade.csv': 'm2_signal_quality.csv',
  'm3_vitais_normais.csv': 'm3_normal_vitals.csv',
}
const TRACO: Record<string, string> = {
  razao_sd: 'SD1/SD2 ratio',
  fc_media: 'mean heart rate',
  entropia_amostral: 'sample entropy',
  entropia_delta_rr: 'delta-RR entropy',
  fracao_viradas: 'turning-point fraction',
  fracao_fora_da_mediana: 'fraction away from the median',
  rr_irregular_limpo: 'irregularity of clean RR intervals',
  fracao_achatada: 'flat-stretch fraction',
  fracao_saturada: 'saturated fraction',
  potencia_baixa_freq: 'low-frequency power',
  potencia_alta_freq: 'high-frequency power',
  curtose: 'kurtosis',
  picos_r_por_s: 'R peaks per second',
  regularidade_picos: 'peak regularity',
}
const CHAVE: Record<string, string> = {
  tripulante_id: 'crew_member',
  gerada_em: 'generated_at',
  ficha: 'record',
  sexo: 'sex',
  calendario: 'cycle_calendar',
  versao_ficha: 'record_version',
  metodo: 'method',
  ultima_menstruacao: 'last_menstruation',
  duracao_tipica_dias: 'typical_cycle_days',
  trecho_intenso: 'intense_window',
  qualidade: 'quality',
  classe: 'rhythm_class',
  confianca: 'confidence',
  atributos: 'features',
  versao_modelo: 'model_version',
  motivo: 'reason',
  fc_ecg: 'heart_rate_from_ecg',
  estado: 'state',
  homeostase: 'homeostasis',
  versao_z: 'robust_z_version',
  metricas: 'metrics',
  faixa: 'band',
  anomalo: 'out_of_pattern',
  limiar: 'threshold',
  acima_do_limiar: 'above_threshold',
  seguidas: 'consecutive_readings',
  persistencia: 'persistence',
  evidencias: 'evidence',
  ciclo: 'cycle',
  na_janela: 'in_calendar_window',
  aviso_dias: 'days_until_notice',
  dia_do_calendario: 'calendar_day',
  sinais_leves: 'mild_signals',
  janela_ajustada: 'window_shifted',
  perguntar: 'ask_the_person',
  sugestoes: 'suggestions',
  compartilhado: 'shared',
  sombra: 'shadow',
  versao: 'version',
  fc: 'heart_rate',
  temperatura: 'skin_temperature',
  respiracao: 'respiration',
  hidratacao: 'hydration',
  sono: 'sleep',
}
const VALOR: Record<string, string> = {
  feminino: 'female',
  masculino: 'male',
  otimo: 'optimal',
  atencao: 'caution',
  critico: 'critical',
  padrao: 'within pattern',
  suspeito: 'suspect',
  bom: 'good',
  fa: 'atrial fibrillation',
  outro: 'other',
  normal: 'normal',
  nenhum: 'none',
  pilula_combinada_continua: 'continuous combined pill',
  segunda_quinzena: 'second half of the cycle',
  respirar: 'breathing',
  treino_leve: 'light training',
  modo_noite: 'night mode',
  agua: 'hydration',
  fc: 'heart rate',
  temperatura: 'skin temperature',
  respiracao: 'respiration',
  hidratacao: 'hydration',
  sono: 'sleep',
  hrv: 'HRV',
  spo2: 'SpO₂',
}
const rotulo = (k: string) => ROTULO[k] ?? k.replace(/_/g, ' ')
const arquivo = (nome: string) => ARQUIVO[nome] ?? nome
const traco = (k: string) => TRACO[k] ?? k
function versao(v?: string) {
  if (!v) return ''
  return String(v)
    .replace(/arritmia-borda/g, 'arrhythmia-edge')
    .replace(/ciclo-calendario/g, 'cycle-calendar')
    .replace(/pre-voo/g, 'pre-flight')
    .replace(/^lote-/, 'batch-')
    .replace(/qualidade(?=-\d)/g, 'signal-quality')
}
function texto(s: string) {
  if (VALOR[s]) return VALOR[s]
  if (TRACO[s]) return TRACO[s]
  if (ROTULO[s]) return ROTULO[s]
  return versao(s)
}
function origemTexto(s: string) {
  const i = s.lastIndexOf(':')
  if (i < 0) return texto(s)
  return `${s.slice(0, i)}: ${rotulo(s.slice(i + 1))}`
}
function exibir(v: unknown): unknown {
  if (Array.isArray(v)) return v.map(exibir)
  if (v && typeof v === 'object') {
    const o: Record<string, unknown> = {}
    for (const [k, val] of Object.entries(v as Record<string, unknown>)) o[CHAVE[k] ?? k] = exibir(val)
    return o
  }
  return typeof v === 'string' ? texto(v) : v
}

const AJUDA: Record<string, string> = {
  m1: 'It starts when the physician confirms or declines an arrhythmia alert.',
  m2: 'It starts when the person adjusts the watch or the kit confirms the reading.',
  'm3-if': 'It starts when the person answers the out-of-pattern combination notice.',
}
function resumo(peca: string, x: any): string {
  if (!x) return ''
  if (peca === 'm1')
    return `F1 AF ${num(x.f1_fa, 3)} · recall ${num(x.recall_fa, 2)} · precision ${num(x.precisao_fa, 2)} · ${x.rotulos_humanos} human label(s)`
  if (peca === 'm2') return `suspect recall ${num(x.recall_suspeito, 3)} · precision ${num(x.precisao_suspeito, 3)} · ${x.rotulos_humanos} human label(s)`
  return Object.entries(x.por_tripulante ?? {})
    .map(([t, v]: [string, any]) => {
      const r = (v.rotulos_humanos?.normal ?? 0) + (v.rotulos_humanos?.anomalia ?? 0)
      return `${nome(t)}: threshold ${num(v.limiar, 3)}, 3-signal recall ${num(v.recall_desvio_em_3_sinais, 2)}${r ? `, ${r} labeled readings` : ''}`
    })
    .join(' · ')
}
function situacaoTerra(x: any): { texto: string; classe: string } {
  if (x.estado === 'aplicada') return { texto: `arrived at ${hora(x.chegou_em, true)} and was applied`, classe: 'c-ok' }
  if (x.estado === 'não aplicada') return { texto: `arrived, but did not apply: ${x.motivo}`, classe: 'c-warn' }
  if (x.pacote_estado === 'fila') return { texto: 'queued: no signal', classe: 'c-warn' }
  return { texto: `on the way · arrives on board in ${x.falta_s} s`, classe: '' }
}
const pecas = computed(() =>
  Object.entries(p.value?.pecas ?? {}).map(([peca, rotulo]) => {
    const daTerra = (p.value?.decisoes_modelo ?? []).filter((x: any) => x.peca === peca)
    return {
      peca,
      rotulo: rotulo as string,
      rt: p.value?.rotulos[peca],
      cand: p.value?.candidatos[peca],
      sb: p.value?.sombra[peca],
      at: p.value?.ativos[peca],
      daTerra,
      aCaminho: daTerra.some((x: any) => x.estado === 'a caminho'),
    }
  }),
)
</script>

<template>
  <main class="dados">
    <header class="topo">
      <div>
        <h1>Data and AI</h1>
        <p class="subtitulo">From sensor to model · a human in the loop</p>
      </div>
      <p v-if="missao.dados.value" class="onde">Ship time {{ hora(missao.dados.value.hora_nave, true) }}</p>
    </header>
    <p v-if="!p" class="aviso-faixa offline">Waiting for the API: this screen shows the data and the models running on it.</p>
    <p v-if="painel.erro.value" class="aviso-faixa erro" role="alert">{{ painel.erro.value }}</p>

    <template v-if="p">
      <!-- 1 · Caminho do dado -->
      <section class="cartao">
        <h3>1 · Data path</h3>
        <div class="zonas">
          <div class="zona bronze">
            <h4>Bronze · raw, append-only</h4>
            <ul>
              <li v-for="i in linhas(p.zonas.bronze)" :key="i.nome">
                <span class="mono">{{ arquivo(i.nome) }}</span> · {{ num(i.linhas) }}<template v-if="i.origem"> · source {{ rotulo(i.origem) }}</template>
              </li>
            </ul>
          </div>
          <div class="zona prata">
            <h4>Silver · cleaned</h4>
            <ul>
              <li v-for="i in linhas(p.zonas.prata)" :key="i.nome"><span class="mono">{{ arquivo(i.nome) }}</span> · {{ num(i.linhas) }}</li>
            </ul>
            <p class="nota">
              Unit and physical range, R peaks, features, and a {{ p.lote.ecg.split.treino }}/{{ p.lote.ecg.split.validacao }}/{{
                p.lote.ecg.split.teste
              }}
              split by recording. {{ p.lote.vitais.suspeitas }} readings were held out as suspect.
            </p>
          </div>
          <div class="zona ouro">
            <h4>Gold · one table per model</h4>
            <ul>
              <li v-for="i in linhas(p.zonas.ouro)" :key="i.nome"><span class="mono">{{ arquivo(i.nome) }}</span> · {{ num(i.linhas) }}</li>
            </ul>
            <p class="nota">Suspect samples, AF, and a loose watch do not train the forest. Cycle and symptom are not features.</p>
          </div>
          <div class="zona art">
            <h4>Artifacts · go up to the ship</h4>
            <ul>
              <li v-for="(v, k) in p.versoes.ativos" :key="k"><span class="mono">{{ versao(v) }}</span></li>
            </ul>
            <p class="nota">Batch {{ versao(p.lote.id) }}. Training is in batches; a 1 Hz reading updates no weight.</p>
          </div>
        </div>
        <p class="nota espaco">
          ECG:
          <template v-if="p.lote.ecg.origem === 'cinc'">
            PhysioNet/CinC 2017, {{ num(p.lote.ecg.gravacoes) }} real recordings ({{
              Object.entries(p.lote.ecg.classes)
                .map(([k, v]) => `${rotulo(k)} ${num(v)}`)
                .join(', ')
            }})</template
          >
          <template v-else>synthetic (the CinC zip was not available)</template>. Crew vital signs: synthetic, and declared as such.
          For the simulator, {{ p.lote.ecg.banco_simulador.normal + p.lote.ecg.banco_simulador.fa }} recordings were held out from the
          test set, which no model saw in training.
        </p>
      </section>

      <!-- 2 · Modelos com a métrica medida -->
      <section class="cartao">
        <h3>2 · Models in service, with the measured metric</h3>
        <div class="duas">
          <article class="cartao interno">
            <h4>
              M1 · {{ versao(p.versoes.ativos.m1) }}
              <span class="selo" :class="p.relatorio.m1.metricas.bateu_meta ? 'ok' : 'warn'">{{
                p.relatorio.m1.metricas.bateu_meta ? 'target met' : 'target missed'
              }}</span>
            </h4>
            <p>{{ p.relatorio.m1.algoritmo }} on {{ Object.keys(p.relatorio.m1.metricas.importancias).length }} RR features.</p>
            <div class="kv">
              <div><span>AF F1 on the test set</span><b>{{ num(p.relatorio.m1.metricas.f1_fa, 3) }}</b></div>
              <div>
                <span>95% CI</span><b>{{ p.relatorio.m1.metricas.f1_fa_ic95.map((x: number) => num(x, 2)).join(' to ') }}</b>
              </div>
              <div><span>F1 on validation</span><b>{{ num(p.relatorio.m1.metricas.f1_fa_validacao, 3) }}</b></div>
              <div>
                <span>Recall / precision</span><b>{{ num(p.relatorio.m1.metricas.recall_fa, 2) }} / {{ num(p.relatorio.m1.metricas.precisao_fa, 2) }}</b>
              </div>
            </div>
            <div class="rolagem">
              <table class="tabela">
                <tr>
                  <th>truth \ predicted</th>
                  <th v-for="r in p.relatorio.m1.metricas.matriz_confusao.rotulos" :key="r">{{ rotulo(r) }}</th>
                </tr>
                <tr v-for="(l, i) in p.relatorio.m1.metricas.matriz_confusao.valores" :key="i">
                  <td>{{ rotulo(p.relatorio.m1.metricas.matriz_confusao.rotulos[i]) }}</td>
                  <td v-for="(v, j) in l" :key="j" class="n" :class="{ 'c-ok': i === j }">{{ v }}</td>
                </tr>
              </table>
            </div>
            <p class="meta">
              Target: {{ p.relatorio.m1.metricas.meta }}. The threshold ({{ p.relatorio.m1.metricas.limiar_fa }}) was chosen on validation, never on
              the test set. Heaviest features: {{ Object.keys(p.relatorio.m1.metricas.importancias).slice(0, 3).map(traco).join(', ') }}.
            </p>
          </article>

          <article class="cartao interno">
            <h4>
              M2 · {{ versao(p.versoes.ativos.m2) }}
              <span class="selo" :class="p.relatorio.m2.metricas.bateu_meta ? 'ok' : 'warn'">{{
                p.relatorio.m2.metricas.bateu_meta ? 'target met' : 'target missed'
              }}</span>
            </h4>
            <p>
              Estimator chosen by measurement: {{ rotulo(String(p.relatorio.m2.metricas.estimador_escolhido)) }} (precision on validation:
              {{
                Object.entries(p.relatorio.m2.metricas.comparacao)
                  .map(([k, v]: [string, any]) => `${rotulo(k)} ${num(v.precisao_validacao, 2)}`)
                  .join(' · ')
              }}).
            </p>
            <div class="kv">
              <div><span>Suspect recall</span><b>{{ num(p.relatorio.m2.metricas.recall_suspeito, 3) }}</b></div>
              <div><span>Precision</span><b>{{ num(p.relatorio.m2.metricas.precisao_suspeito, 3) }}</b></div>
              <div><span>Good marked suspect</span><b>{{ num(p.relatorio.m2.metricas.falso_suspeito_em_bom * 100, 1) }}%</b></div>
              <div><span>Threshold</span><b>{{ p.relatorio.m2.metricas.limiar }}</b></div>
            </div>
            <div class="rolagem">
              <table class="tabela">
                <tr>
                  <th>truth \ predicted</th>
                  <th v-for="r in p.relatorio.m2.metricas.matriz_confusao.rotulos" :key="r">{{ rotulo(r) }}</th>
                </tr>
                <tr v-for="(l, i) in p.relatorio.m2.metricas.matriz_confusao.valores" :key="i">
                  <td>{{ rotulo(p.relatorio.m2.metricas.matriz_confusao.rotulos[i]) }}</td>
                  <td v-for="(v, j) in l" :key="j" class="n" :class="{ 'c-ok': i === j }">{{ v }}</td>
                </tr>
              </table>
            </div>
            <p class="meta">Target: {{ p.relatorio.m2.metricas.meta }}. We would rather ask too often than alarm wrongly.</p>
          </article>

          <article class="cartao interno">
            <h4>
              M3 forest · {{ p.versoes.ativos['m3-if'] }}
              <span class="selo" :class="p.relatorio['m3-if'].metricas.bateu_meta ? 'ok' : 'warn'">{{
                p.relatorio['m3-if'].metricas.bateu_meta ? 'target met' : 'target missed'
              }}</span>
            </h4>
            <p>{{ p.relatorio['m3-if'].algoritmo }}.</p>
            <div class="rolagem">
              <table class="tabela">
                <tr>
                  <th>person</th>
                  <th>threshold</th>
                  <th>alarms/day</th>
                  <th>recall 2 / 3 / 4 signals</th>
                </tr>
                <tr v-for="(v, t) in p.relatorio['m3-if'].metricas.por_tripulante" :key="t">
                  <td>{{ nome(String(t)) }}</td>
                  <td class="n">{{ num(v.limiar, 3) }}</td>
                  <td class="n">{{ num(v.alarmes_fora_da_amostra_por_dia, 2) }}</td>
                  <td class="n">
                    {{ num(v.recall_desvio_em_2_sinais, 2) }} / {{ num(v.recall_desvio_em_3_sinais, 2) }} /
                    {{ num(v.recall_desvio_em_4_sinais, 2) }}
                  </td>
                </tr>
              </table>
            </div>
            <p class="meta">
              Target: {{ p.relatorio['m3-if'].metricas.meta }}. {{ p.relatorio['m3-if'].metricas.limitacao }} Episodes left out of training
              above the threshold: {{ p.relatorio['m3-if'].metricas.episodios_excluidos.acima_do_limiar }} of
              {{ p.relatorio['m3-if'].metricas.episodios_excluidos.total }}.
            </p>
          </article>

          <article class="cartao interno">
            <h4>M3 z · {{ p.versoes.ativos['m3-z'] }} and the cycle calendar</h4>
            <p>
              Median and MAD for each crew member, per signal: it paints a three-level state. The calendar counts days from the ground record; it is a rule, not a
              trained model.
            </p>
            <p class="meta">Cosmo is a local search over the protocols and does not learn from the readings. The engine, the hash, and the queue do not learn either.</p>
          </article>
        </div>
      </section>

      <!-- 3 · Human-in-the-loop -->
      <section class="cartao">
        <h3>3 · Human-in-the-loop: label → retrain → shadow mode → physician approval</h3>
        <p class="nota">
          The clinical decision stays with a human, and so does the learning: the model changes only after a human labels, asks for a retrain, and the mission
          physician approves (ADR-010).
        </p>
        <article v-for="x in pecas" :key="x.peca" class="cartao interno hitl">
          <h4>
            {{ x.rotulo }} <span class="selo">in service: {{ versao(x.at?.versao) }}</span>
            <span v-if="x.cand" class="selo warn">in shadow: {{ versao(x.cand.versao) }}</span>
          </h4>
          <div class="passo">
            <span class="n">1</span>
            <div>
              <b>Human labels: {{ x.rt?.total ?? 0 }}</b>
              <span v-for="(v, k) in x.rt?.por_rotulo ?? {}" :key="k" class="selo">{{ rotulo(String(k)) }}: {{ v }}</span>
              <p class="nota">
                <template v-if="x.rt?.ultimos?.length">
                  <template v-for="(u, i) in x.rt.ultimos" :key="i"
                    >{{ hora(u.criado_em, true) }} · {{ nome(u.humano_id) }} labeled "{{ rotulo(u.rotulo) }}" ({{ origemTexto(u.origem) }}, on
                    {{ versao(u.versao_modelo) }})<br
                  /></template>
                </template>
                <template v-else>{{ AJUDA[x.peca] }}</template>
              </p>
            </div>
          </div>
          <div class="passo">
            <span class="n">2</span>
            <div>
              <button type="button" class="btn principal sm" :disabled="!x.rt?.total || !!ocupado" @click="retreinar(x.peca)">
                {{ ocupado === x.peca ? 'Training…' : 'Retrain with the human labels' }}
              </button>
              <p class="nota">Gold + onboard labels → a candidate with a new version. It does not enter service.</p>
            </div>
          </div>
          <div class="passo">
            <span class="n">3</span>
            <div>
              <b>Shadow mode</b>
              <template v-if="x.cand">
                <p class="nota">In service · {{ resumo(x.peca, x.at) }}</p>
                <p class="nota c-acento">Candidate {{ versao(x.cand.versao) }} · {{ resumo(x.peca, x.cand) }}</p>
                <p v-if="x.sb" class="nota">
                  {{ x.sb.leituras }} readings compared: {{ x.sb.concordam }} the same,
                  <b :class="{ 'c-warn': x.sb.divergem }">{{ x.sb.divergem }} divergent</b>.
                </p>
                <p v-else class="nota">Waiting for readings.</p>
              </template>
              <p v-else class="nota">
                No candidate. A candidate runs on every reading, without acting, and is compared with the model in service.
              </p>
            </div>
          </div>
          <div class="passo ultimo">
            <span class="n">4</span>
            <div>
              <b>Mission physician approval</b>
              <p v-if="p.equipe.local === 'terra'" class="nota">
                With no physician on board, the flight surgeon in Houston approves. Her decision travels the link as P4 and only applies when it arrives,
                for the version she saw (ADR-017).
              </p>
              <p v-for="(t, i) in x.daTerra.slice(0, 3)" :key="i" class="nota">
                Decision by {{ nome('rivera') }} at {{ hora(t.enviada_em, true) }}: <b>{{ t.rotulo }}</b> ·
                <span :class="situacaoTerra(t).classe">{{ situacaoTerra(t).texto }}</span>
              </p>
              <div class="acoes">
                <button type="button" class="btn principal sm" :disabled="!x.cand || x.aCaminho" @click="modelo(x.peca, 'aprovar')">
                  Approve as {{ p.equipe.medico_nome }}
                </button>
                <button type="button" class="btn sm" :disabled="!x.cand || x.aCaminho" @click="modelo(x.peca, 'rejeitar')">Reject</button>
                <button type="button" class="btn sm" :disabled="!x.cand" @click="modelo(x.peca, 'aprovar', outro)">
                  Try to approve as {{ nome(outro) }}
                </button>
              </div>
            </div>
          </div>
        </article>

        <p class="etiqueta espaco">Version history</p>
        <div class="rolagem">
          <table class="tabela">
            <tr>
              <th>version</th>
              <th>state</th>
              <th>batch</th>
              <th>trained</th>
              <th>who</th>
            </tr>
            <tr v-for="h in p.historico" :key="h.versao">
              <td class="mono">{{ versao(h.versao) }}</td>
              <td>
                <span class="selo" :class="h.estado === 'ativo' ? 'ok' : h.estado === 'sombra' ? 'warn' : ''">{{ rotulo(h.estado) }}</span>
              </td>
              <td class="mono">{{ versao(h.lote) }}</td>
              <td>{{ String(h.treinado_em ?? '').replace('T', ' ').replace('Z', '') }}</td>
              <td>
                {{
                  h.decidido_por
                    ? `decided by ${nome(h.decidido_por)}`
                    : h.pedido_por
                      ? `requested by ${nome(h.pedido_por)}`
                      : h.aprovado_por === 'lote inicial (pré-voo)'
                        ? 'initial batch (pre-flight)'
                        : (h.aprovado_por ?? '')
                }}
              </td>
            </tr>
          </table>
        </div>
      </section>

      <!-- 4 e 5 · Ao vivo -->
      <div class="duas">
        <section class="cartao">
          <h3>4 · Live output of <span class="mono">ia.analisar(reading)</span></h3>
          <div class="selos espaco-baixo">
            <button v-for="t in TRIPULACAO" :key="t.id" type="button" class="selecao" :aria-pressed="t.id === quem" @click="quem = t.id">
              {{ nome(t.id) }}
            </button>
          </div>
          <pre class="json">{{ analise.dados.value ? JSON.stringify(exibir(analise.dados.value), null, 1) : '…' }}</pre>
        </section>
        <section v-if="auditoria.dados.value" class="cartao">
          <h3>5 · Audit trail with a chained hash</h3>
          <p :class="auditoria.dados.value.cadeia.integra ? 'c-ok' : 'c-crit'">
            {{
              auditoria.dados.value.cadeia.integra
                ? `Chain intact: ${auditoria.dados.value.cadeia.registros} records, last hash ${String(auditoria.dados.value.cadeia.ultimo_hash ?? '').slice(0, 16)}…`
                : `Chain broken at record ${auditoria.dados.value.cadeia.quebrou_em}`
            }}
          </p>
          <p class="nota">Append-only. Each record stores the previous hash; changing one breaks the ones after it.</p>
          <div class="rolagem">
            <table class="tabela">
              <tr>
                <th>#</th>
                <th>when</th>
                <th>actor</th>
                <th>what</th>
                <th>hash</th>
              </tr>
              <tr v-for="r in auditoria.dados.value.registros" :key="r.seq">
                <td class="n">{{ r.seq }}</td>
                <td>{{ hora(r.quando, true) }}</td>
                <td>
                  <b :class="{ 'c-acento': !['motor', 'cosmo', 'apresentador'].includes(r.ator) }">{{ rotulo(r.ator) }}</b>
                </td>
                <td>{{ rotulo(r.entidade) }} {{ origemTexto(String(r.entidade_id ?? '')) }}<template v-if="r.para_estado"> → {{ texto(r.para_estado) }}</template></td>
                <td class="mono">{{ String(r.hash).slice(0, 8) }}</td>
              </tr>
            </table>
          </div>
          <p class="meta">Highlighted actors are humans. "motor" is a deterministic rule; "cosmo" only appears in a suggestion.</p>
        </section>
      </div>
    </template>
    <p class="meta credito">ECG: PhysioNet/CinC Challenge 2017 (Clifford et al., 2017), ODC-By license.</p>
  </main>
</template>

<style scoped>
.dados {
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px 16px;
}
.topo {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.topo h1 {
  font-size: 22px;
}
.subtitulo {
  margin-top: 4px;
  font-size: 13px;
  color: var(--texto-medio);
}
.onde {
  font: 500 11px var(--mono);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--acento);
}
.zonas {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
}
.zona {
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid var(--linha);
  border-top-width: 3px;
  background: rgba(255, 255, 255, 0.02);
}
.zona h4 {
  margin-bottom: 6px;
  font-size: 13px;
}
.zona ul {
  padding-left: 16px;
  font-size: 12.5px;
}
.zona .nota {
  margin-top: 6px;
}
.bronze {
  border-top-color: #b45309;
}
.prata {
  border-top-color: #94a3b8;
}
.ouro {
  border-top-color: #eab308;
}
.art {
  border-top-color: var(--acento);
}
.duas {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 12px;
}
.interno {
  background: rgba(255, 255, 255, 0.02);
}
.hitl {
  margin-top: 10px;
}
.passo {
  display: grid;
  grid-template-columns: 26px minmax(0, 1fr);
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--linha);
}
.passo.ultimo {
  border-bottom: 0;
}
.passo .n {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid var(--acento);
  color: var(--acento);
  font: 600 12px var(--mono);
}
.passo b {
  margin-right: 6px;
  font-size: 13px;
}
.passo .nota {
  margin-top: 4px;
}
.json {
  max-height: 420px;
  overflow: auto;
  margin: 0;
  padding: 10px;
  border-radius: 10px;
  background: #070b14;
  border: 1px solid var(--linha);
  font: 11px/1.45 var(--mono);
  color: var(--texto-medio);
}
.espaco {
  margin-top: 10px;
}
.espaco-baixo {
  margin-bottom: 8px;
}
.credito {
  text-align: center;
}
@media (max-width: 560px) {
  .duas {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

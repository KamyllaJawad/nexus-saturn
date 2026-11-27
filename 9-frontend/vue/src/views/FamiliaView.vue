<script setup lang="ts">
// App Terra-Órbita no celular da família, no formato do celular da demo
// (1-demo-mvp): ilha, barra de status, cabeçalho do app e três abas (Início, Elo
// e Mensagens). A família recebe frases com o atraso da missão e nunca um número
// de saúde, diagnóstico, humor ou ciclo (ADR-007 e ADR-013): onde a demo mostrava
// sono e hidratação, aqui ficam o estado em palavras de cada tripulante.
import { computed, onUnmounted, ref } from 'vue'
import {
  BatteryFull,
  Check,
  Droplet,
  Footprints,
  House,
  Leaf,
  MessageCircle,
  Mic,
  Orbit,
  Radiation,
  ShieldCheck,
  Signal,
  UserRound,
  WifiOff,
} from 'lucide-vue-next'
import AstronautaAvatar from '../components/AstronautaAvatar.vue'
import { pedir } from '@/servicos/api'
import { usarConsulta } from '@/servicos/consulta'
import { embutida, hora, nome } from '@/servicos/formato'

interface Pacote {
  id: string
  rotulo: string
  estado: string
  gerado_em: string
  entregue_em?: string | null
  falta_s?: number | null
}
interface Feed {
  frase: string
  tripulacao: Record<string, string>
  ultimas: { frase: string; gerado_em: string; recebido_em: string }[]
  atraso: string
  sem_sinal: boolean
  dado_de: string | null
  elo: {
    estufa_nivel: number
    estufa_pct: number
    // Como a família vê o brinde, pelos pacotes do link: fila, enviado, chegou, feito.
    brinde: 'fila' | 'enviado' | 'chegou' | 'feito' | null
    brinde_falta_s?: number | null
    corrida: string
  }
  enviadas: Pacote[]
}

const feed = usarConsulta<Feed>(() => '/familia/feed')
const d = computed(() => feed.dados.value)
const acao = (tipo: 'brinde' | 'corrida' | 'mensagem') =>
  feed.executar(() => pedir('/familia/acao', { tipo }))

type Aba = 'inicio' | 'elo' | 'mensagens'
const aba = ref<Aba>('inicio')
const ABAS = [
  { id: 'inicio' as const, rotulo: 'Home', icone: House },
  { id: 'elo' as const, rotulo: 'Link', icone: Leaf },
  { id: 'mensagens' as const, rotulo: 'Messages', icone: MessageCircle },
]

// Hora do celular (na Terra)
const agora = ref(new Date())
const idRelogio = window.setInterval(() => (agora.value = new Date()), 10_000)
onUnmounted(() => window.clearInterval(idRelogio))
const horaCelular = computed(() =>
  agora.value.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
)

// Destaque da tela inicial: sem sinal, abrigo por tempestade solar, equipe médica ou tudo bem.
const heroi = computed(() => {
  const f = d.value
  if (!f) return null
  if (f.sem_sinal)
    return {
      tipo: 'escuro' as const,
      icone: WifiOff,
      titulo: 'No signal from the ship for now',
      texto: f.frase,
    }
  const ultima = f.ultimas[0]?.frase ?? ''
  if (/shelter/.test(ultima) && !/left the shelter/.test(ultima))
    return {
      tipo: 'escuro' as const,
      icone: Radiation,
      titulo: 'The crew is in the shelter as a precaution',
      texto:
        'A solar storm is passing. The ship has a shelter with extra shielding, and going there is routine. Everyone is well.',
    }
  if (f.frase.includes('medical team'))
    return {
      tipo: 'medico' as const,
      icone: ShieldCheck,
      titulo: 'Sarah is being looked after by the medical team',
      texto:
        'Health details stay between the crew and the NASA physicians. NASA will be in touch with news.',
    }
  return {
    tipo: 'ok' as const,
    icone: null,
    titulo: 'Sarah is well',
    texto: `News from the ship arrives with a ${f.atraso} delay, the time the signal takes to travel here.`,
  }
})
const outros = computed(() =>
  Object.entries(d.value?.tripulacao ?? {}).filter(([k]) => k !== 'sarah'),
)

// Elo: hábitos registrados pela família e o brinde hídrico Terra–órbita.
const habitos = computed(() =>
  (d.value?.enviadas ?? []).filter((p) => /corrida|brinde/i.test(p.rotulo)),
)
const TITULO_BRINDE: Record<string, string> = {
  novo: 'Drink with Sarah',
  fila: 'Invite saved: no signal',
  enviado: 'Invite on its way to the ship',
  chegou: 'Sarah received your invite',
  feito: 'Sarah toasted back!',
}
const ETAPAS = [
  'You invited',
  "It reached Sarah's watch",
  'Sarah toasted',
  'The reply arrived here',
]
// Em que etapa está o brinde (0 a 4). "A Sarah brindou" só aparece quando a resposta chega.
const etapa = computed(() => {
  const b = d.value?.elo.brinde
  return b === 'feito' ? 4 : b === 'chegou' ? 2 : b === 'enviado' || b === 'fila' ? 1 : 0
})
const situacao = (p: Pacote) =>
  p.estado === 'entregue'
    ? `Delivered · ${hora(p.entregue_em)}`
    : p.estado === 'fila'
      ? 'Queued: no signal'
      : `On the way · arrives in ${p.falta_s ?? '…'} s`

// Mensagens: o que a família mandou e o que chegou da nave, em ordem de tempo.
const conversa = computed(() => {
  const f = d.value
  if (!f) return []
  const minhas = f.enviadas
    .filter((p) => !/corrida|brinde/i.test(p.rotulo))
    .map((p) => ({
      de: 'eu' as const,
      texto: p.rotulo,
      quando: p.gerado_em,
      nota: situacao(p),
      fila: p.estado === 'fila',
    }))
  const dela = f.ultimas.map((u) => ({
    de: 'ela' as const,
    texto: u.frase,
    quando: u.gerado_em,
    nota: `Received · ${hora(u.recebido_em)}`,
    fila: false,
  }))
  return [...dela, ...minhas].sort((a, b) => a.quando.localeCompare(b.quando))
})
</script>

<template>
  <main class="familia" :class="{ embutida }">
    <div class="celular">
      <div class="tela">
        <div class="ilha" aria-hidden="true"></div>
        <div class="status">
          <span>{{ horaCelular }}</span>
          <span class="icones"
            ><Signal :size="14" aria-hidden="true" /><BatteryFull :size="15" aria-hidden="true"
          /></span>
        </div>
        <header class="app">
          <div class="logo"><Orbit :size="18" aria-hidden="true" /></div>
          <div>
            <b>Earth-Orbit</b>
            <small>Sarah's family · Houston</small>
          </div>
        </header>

        <div class="corpo">
          <p v-if="!d" class="pc nota">Waiting for news from the ship (the API did not respond).</p>

          <!-- ================= Início ================= -->
          <template v-else-if="aba === 'inicio'">
            <section v-if="heroi" class="pc heroi" :class="heroi.tipo">
              <AstronautaAvatar v-if="heroi.tipo === 'ok'" class="avatar" :nivel="0" sexo="f" />
              <component
                :is="heroi.icone"
                v-else
                class="icone-heroi"
                :size="26"
                aria-hidden="true"
              />
              <div>
                <p class="olho">Sarah · Commander</p>
                <h4>{{ heroi.titulo }}</h4>
                <p>{{ heroi.texto }}</p>
              </div>
            </section>

            <div class="mini-grade">
              <div v-for="[k, v] in outros" :key="k" class="mini">
                <UserRound :size="16" class="c-acento" aria-hidden="true" />
                <b>{{ nome(k) }}</b
                ><span>{{ v === 'well' ? 'Is well' : 'With the medical team' }}</span>
              </div>
              <div class="mini">
                <Leaf :size="16" class="c-ok" aria-hidden="true" />
                <b>Greenhouse level {{ d.elo.estufa_nivel }}</b
                ><span>{{ d.elo.estufa_pct }}% healthy</span>
              </div>
            </div>

            <section class="pc">
              <p class="olho">Latest from the ship</p>
              <div class="feed">
                <div v-for="(u, i) in d.ultimas.slice(0, 4)" :key="i" class="feed-i">
                  <Check :size="14" class="c-acento" aria-hidden="true" />
                  <span
                    >{{ u.frase }} <span class="hora">· {{ hora(u.recebido_em) }}</span></span
                  >
                </div>
                <div v-if="!d.ultimas.length" class="feed-i fraco">Nothing new for now.</div>
              </div>
            </section>
            <p class="linha-status">
              <Orbit :size="14" class="c-acento" aria-hidden="true" />
              Delay {{ d.atraso
              }}<template v-if="d.dado_de"> · news from {{ hora(d.dado_de) }}</template>
            </p>
          </template>

          <!-- ================= Elo ================= -->
          <template v-else-if="aba === 'elo'">
            <!-- Brinde hídrico Terra–órbita: a relação do celular com o relógio da Sarah -->
            <section class="pc brinde" :class="{ celebra: d.elo.brinde === 'feito' }">
              <p class="olho">Earth–orbit hydration toast</p>
              <h4 class="com-icone">
                <Droplet :size="16" class="c-agua" aria-hidden="true" />
                {{ TITULO_BRINDE[d.elo.brinde ?? 'novo'] }}
              </h4>
              <p v-if="!d.elo.brinde">
                Drink 250 ml and invite Sarah to drink with you. The invite reaches her watch in
                {{ d.atraso }}.
              </p>
              <p v-else-if="d.elo.brinde === 'fila'" class="c-warn">
                No signal right now. The invite stays saved and leaves when contact returns.
              </p>
              <p v-else-if="d.elo.brinde === 'enviado'">
                It reaches Sarah's watch in <b>{{ d.elo.brinde_falta_s ?? '…' }} s</b>.
              </p>
              <p v-else-if="d.elo.brinde === 'chegou'">
                The invite is already on her watch. When she drinks, the reply travels back
                here ({{ d.atraso }}).
              </p>
              <p v-else>
                You and Sarah drank together, each on your own planet. The greenhouse grew.
              </p>

              <ol class="etapas" aria-label="Toast steps">
                <li
                  v-for="(e, n) in ETAPAS"
                  :key="e"
                  :class="{ feita: etapa > n, atual: etapa === n }"
                >
                  <i aria-hidden="true">{{ etapa > n ? '✓' : n + 1 }}</i
                  >{{ e }}
                </li>
              </ol>

              <button v-if="!d.elo.brinde" type="button" class="botao agua" @click="acao('brinde')">
                Toast with Sarah
              </button>
              <button
                v-else-if="d.elo.brinde === 'feito'"
                type="button"
                class="botao fantasma"
                @click="acao('brinde')"
              >
                Toast again
              </button>
            </section>
            <section class="pc">
              <p class="olho">Crew greenhouse · level {{ d.elo.estufa_nivel }}</p>
              <h4 class="com-icone">
                <Leaf :size="16" class="c-ok" aria-hidden="true" /> Ecosystem
                {{ d.elo.estufa_pct }}% healthy
              </h4>
              <div class="barra-t"><i :style="{ width: `${d.elo.estufa_pct}%` }"></i></div>
              <p>
                Healthy habits from the crew and the families make the greenhouse grow. No one plays
                alone and no one loses.
              </p>
            </section>

            <section class="pc">
              <p class="olho">Challenge of the week · family + crew</p>
              <h4>Earth–orbit run</h4>
              <p>
                {{ d.elo.corrida }} Sarah's treadmill and the family's runs add up on the same
                challenge.
              </p>
            </section>

            <section class="pc">
              <p class="olho">Family habits today</p>
              <div class="habitos">
                <div v-for="p in habitos" :key="p.id" class="habito">
                  <span>{{ p.rotulo }}</span
                  ><b>{{
                    p.estado === 'entregue'
                      ? 'reached the ship'
                      : p.estado === 'fila'
                        ? 'queued'
                        : 'on the way'
                  }}</b>
                </div>
                <p v-if="!habitos.length" class="fraco">No habit logged yet.</p>
              </div>
              <button type="button" class="botao fantasma" @click="acao('corrida')">
                <Footprints :size="15" aria-hidden="true" /> Log Lucas's run · 5 km
              </button>
            </section>
          </template>

          <!-- ================= Mensagens ================= -->
          <template v-else>
            <section class="pc">
              <p class="olho">Conversation with Sarah</p>
              <p>Each message takes {{ d.atraso }} to arrive.</p>
            </section>
            <div class="conversa">
              <div v-for="(m, i) in conversa" :key="i" class="bolha" :class="m.de">
                {{ m.texto }}<small :class="{ fila: m.fila }">{{ m.nota }}</small>
              </div>
              <div v-if="!conversa.length" class="bolha ela">
                Hi, family! Workout done for today.<small>Yesterday · 21:10</small>
              </div>
            </div>
            <button type="button" class="botao" @click="acao('mensagem')">
              <Mic :size="15" aria-hidden="true" /> Send Lucas's audio
            </button>
          </template>

          <p v-if="feed.erro.value" class="pc erro" role="alert">{{ feed.erro.value }}</p>
        </div>

        <nav class="abas" aria-label="App sections">
          <button
            v-for="a in ABAS"
            :key="a.id"
            type="button"
            :aria-current="a.id === aba"
            @click="aba = a.id"
          >
            <component :is="a.icone" :size="19" aria-hidden="true" />{{ a.rotulo }}
          </button>
        </nav>
      </div>
    </div>
    <p v-if="!embutida" class="legenda">
      The family receives ready-made phrases, with the mission delay. Never vital signs, a diagnosis,
      mood, or cycle.
    </p>
  </main>
</template>

<style scoped>
.familia {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  width: 100%;
  max-width: 100%;
  padding: 24px 16px;
}
.familia.embutida {
  padding: 8px 0;
  zoom: 0.92;
}
.legenda {
  max-width: 360px;
  font-size: 12px;
  line-height: 1.45;
  text-align: center;
  color: var(--texto-fraco);
}

/* Moldura do celular, como na demo */
.celular {
  width: 340px;
  max-width: 100%;
  height: 700px;
  padding: 10px;
  border-radius: 52px;
  background: linear-gradient(160deg, #252e42, #0d121c 70%);
  box-shadow:
    inset 0 0 0 1px #2e3850,
    0 24px 60px rgba(0, 0, 0, 0.6);
}
.tela {
  position: relative;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  border-radius: 42px;
  background: #05070e;
}
.ilha {
  position: absolute;
  top: 10px;
  left: 50%;
  z-index: 3;
  width: 96px;
  height: 27px;
  border-radius: 20px;
  background: #000;
  transform: translateX(-50%);
}
.status {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 13px 28px 4px;
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.icones {
  display: inline-flex;
  gap: 4px;
}
.app {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 18px 10px;
}
.logo {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 11px;
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.35), rgba(0, 229, 255, 0.25));
  color: #fff;
}
.app b {
  display: block;
  font-size: 16px;
  line-height: 1.1;
}
.app small {
  font-size: 11.5px;
  color: var(--texto-fraco);
}
.corpo {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 4px 16px 16px;
  overflow-y: auto;
  scrollbar-width: thin;
}
.abas {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  padding: 8px 8px 20px;
  border-top: 1px solid var(--linha);
  background: #070a13;
}
.abas button {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 4px;
  border: 0;
  background: transparent;
  color: var(--texto-fraco);
  font-size: 11px;
  cursor: pointer;
}
.abas button[aria-current='true'] {
  color: var(--acento);
}
.abas button:focus-visible,
.botao:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}

/* Cartões do app */
.pc {
  padding: 14px;
  border-radius: 18px;
  border: 1px solid var(--linha);
  background: var(--superficie);
}
.pc h4 {
  font-size: 15px;
  font-weight: 600;
  line-height: 1.25;
}
.pc p {
  margin-top: 4px;
  font-size: 12.5px;
  line-height: 1.45;
  color: var(--texto-medio);
}
.pc.erro {
  color: #fecaca;
  border-color: rgba(239, 68, 68, 0.5);
}
.olho {
  margin: 0 0 4px !important;
  font: 500 10px var(--mono) !important;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--texto-fraco) !important;
}
.com-icone {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
}
.heroi {
  display: flex;
  gap: 12px;
  align-items: center;
}
.heroi.ok {
  border-color: rgba(16, 185, 129, 0.35);
  background: linear-gradient(140deg, rgba(16, 185, 129, 0.12), var(--superficie) 60%);
}
.heroi.ok .avatar {
  flex: none;
  width: 54px;
  color: var(--ok);
}
.heroi.medico {
  align-items: flex-start;
  border-color: rgba(139, 92, 246, 0.45);
  background: linear-gradient(140deg, rgba(139, 92, 246, 0.16), var(--superficie) 60%);
}
.heroi.medico .icone-heroi {
  color: #c4b5fd;
}
.heroi.escuro {
  align-items: flex-start;
  border-color: rgba(245, 158, 11, 0.4);
  background: linear-gradient(140deg, rgba(245, 158, 11, 0.1), var(--superficie) 60%);
}
.heroi.escuro .icone-heroi {
  color: var(--warn);
}
.icone-heroi {
  flex: none;
  margin-top: 2px;
}
.mini-grade {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.mini {
  padding: 10px 12px;
  border-radius: 14px;
  border: 1px solid var(--linha);
  background: var(--superficie);
}
.mini b {
  display: block;
  margin-top: 4px;
  font-size: 14px;
}
.mini span {
  font-size: 11px;
  color: var(--texto-fraco);
}
.feed {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
}
.feed-i {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  font-size: 12.5px;
  line-height: 1.4;
  color: var(--texto-medio);
}
.feed-i svg {
  flex: none;
  margin-top: 2px;
}
.hora,
.fraco {
  color: var(--texto-fraco);
}
.linha-status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--texto-medio);
}
.barra-t {
  height: 7px;
  margin-top: 8px;
  border-radius: 9px;
  background: #1b2437;
  overflow: hidden;
}
.barra-t i {
  display: block;
  height: 100%;
  border-radius: 9px;
  background: var(--ok);
  transition: width 0.6s;
}
.habitos {
  margin-top: 6px;
}
.habito {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 0;
  border-top: 1px solid var(--linha);
  font-size: 12.5px;
}
.habito:first-child {
  border-top: 0;
}
.habito b {
  color: var(--acento);
  font-weight: 600;
  white-space: nowrap;
}
.habitos .fraco {
  font-size: 12.5px;
}
.botao {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  margin-top: 10px;
  padding: 10px 14px;
  border: 0;
  border-radius: 12px;
  background: var(--acento);
  color: #03141a;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.botao.agua {
  background: var(--agua);
  color: #fff;
}
.botao.fantasma {
  border: 1px solid var(--linha-forte);
  background: var(--superficie-2);
  color: var(--texto);
}
.celebra {
  text-align: center;
  border-color: rgba(16, 185, 129, 0.5);
  background: linear-gradient(140deg, rgba(16, 185, 129, 0.18), var(--superficie));
}
.conversa {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bolha {
  max-width: 86%;
  padding: 9px 12px;
  border-radius: 16px;
  font-size: 12.5px;
  line-height: 1.38;
}
.bolha.eu {
  align-self: flex-end;
  border-bottom-right-radius: 5px;
  background: #1e2a4a;
}
.bolha.ela {
  align-self: flex-start;
  border: 1px solid var(--linha);
  border-bottom-left-radius: 5px;
  background: var(--superficie);
}
.bolha small {
  display: block;
  margin-top: 4px;
  font: 500 10.5px var(--mono);
  color: var(--texto-fraco);
}
.bolha small.fila {
  color: var(--warn);
}
.c-agua {
  color: var(--agua);
}
.etapas {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
  font-size: 12px;
  color: var(--texto-fraco);
}
.etapas li {
  display: flex;
  align-items: center;
  gap: 8px;
}
.etapas i {
  display: grid;
  place-items: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1px solid var(--linha-forte);
  font: 600 10px var(--mono);
  font-style: normal;
}
.etapas li.feita {
  color: var(--texto);
}
.etapas li.feita i {
  border-color: transparent;
  background: var(--ok);
  color: #022c1f;
}
.etapas li.atual {
  color: var(--acento);
}
.etapas li.atual i {
  border-color: var(--acento);
}
.brinde.celebra .etapas {
  align-items: center;
}
</style>

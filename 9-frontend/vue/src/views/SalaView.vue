<script setup lang="ts">
// Sala de simulação: quem apresenta injeta cenários e vê as quatro telas lado a lado.
// O relógio é simulado; os modelos, o motor de decisões e o link são os da API.
import { computed, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { pedir } from '@/servicos/api'
import { usarConsulta } from '@/servicos/consulta'
import { ajustarEquipe, hora, nome, TIPO } from '@/servicos/formato'
import {
  ACOES_FAMILIA,
  EVENTOS_BORDO as EVENTOS,
  SINAIS_RELOGIO as SINAIS,
} from '@/servicos/cenarios'

interface Estado {
  hora_nave: string
  missao: string
  fases: Record<string, string>
  blackout: boolean
  abertos: { id: string; tipo: string; tripulante_id: string; responsavel_id: string }[]
  banco_ecg: { em_uso: { normal: number; fa: number } }
}
interface Missao {
  rotulo: string
  atraso_txt: string
  comprimido: boolean
  perfis: Record<string, string>
  equipe: {
    local: 'bordo' | 'terra'
    resumo: string
    medico_nome: string
    marcus: { nome: string; papel: string }
  }
}

const estado = usarConsulta<Estado>(() => '/simulador/estado')
const missao = usarConsulta<Missao>(() => '/missao')
const erro = computed(() => estado.erro.value)

const terra = computed(() => missao.dados.value?.equipe.local === 'terra')
watch(
  () => missao.dados.value?.equipe,
  (eq) => ajustarEquipe(eq),
  { immediate: true },
)

function cenario(c: string, tripulante_id: string | null = null) {
  return estado
    .executar(() => pedir('/simulador/cenario', { cenario: c, tripulante_id }))
    .then(() => missao.carregar())
}
// A família na Terra: a ação sai do app Terra-Órbita e atravessa o link até a nave.
function familia(tipo: string) {
  return estado.executar(() => pedir('/familia/acao', { tipo }))
}
function reiniciar() {
  return estado.executar(() => pedir('/simulador/reiniciar', {})).then(() => missao.carregar())
}

const FASE: Record<string, string> = {
  rotina: 'routine',
  fa: 'atrial fibrillation',
  fa_o2: 'atrial fibrillation, with CMO oxygen',
  fa_tratada: 'recovering',
  sensor_solto: 'loose watch',
  combinacao: 'out-of-pattern combination',
  ciclo: 'mild deviation (cycle window)',
}

const fases = computed(() => {
  const f = Object.entries(estado.dados.value?.fases ?? {}).filter(([, v]) => v !== 'rotina')
  return f.map(([t, v]) => `${nome(t)}: ${FASE[v] ?? v}`).join(' · ') || 'everyone in routine'
})
const abertos = computed(
  () =>
    (estado.dados.value?.abertos ?? [])
      .map(
        (e) =>
          `${TIPO[e.tipo] ?? e.tipo} (${nome(e.tripulante_id)}) → ${nome(e.responsavel_id)} decides`,
      )
      .join(' · ') || 'none',
)

const base = import.meta.env.BASE_URL
const TELAS = computed(() => [
  { titulo: 'On board · Watch', rota: '#/relogio?quem=sarah' },
  {
    titulo: terra.value
      ? 'On board · CMO panel (no physician on board)'
      : 'On board · Medical officer panel',
    rota: '#/bordo',
  },
  { titulo: 'On Earth · Family phone', rota: '#/familia' },
  {
    titulo: terra.value
      ? `On Earth · ${missao.dados.value?.equipe.medico_nome}'s console (physician in charge)`
      : 'On Earth · Houston console',
    rota: '#/houston',
  },
])
</script>

<template>
  <main class="sala">
    <header class="cabeca">
      <div>
        <h1>Simulation room</h1>
        <p class="nota">
          The watch is simulated; the models, the decisions, and the delayed link are real.
        </p>
      </div>
      <div class="onde" v-if="estado.dados.value && missao.dados.value">
        Ship time {{ hora(estado.dados.value.hora_nave, true) }}<br />
        {{ missao.dados.value.rotulo }} · delay {{ missao.dados.value.atraso_txt }}
      </div>
      <RouterLink to="/dados-ia" class="btn sm">Data and AI · human-in-the-loop</RouterLink>
    </header>

    <section class="cartao controles" aria-label="Simulation controls">
      <div class="grupo">
        <span class="etiqueta">Mission profile (changes the delay)</span>
        <div class="selos">
          <button
            v-for="(rotulo, k) in missao.dados.value?.perfis ?? {}"
            :key="k"
            type="button"
            class="selecao"
            :aria-pressed="k === estado.dados.value?.missao"
            @click="cenario(String(k))"
          >
            {{ rotulo }}
          </button>
        </div>
      </div>
      <div class="grupo">
        <span class="etiqueta">Mission physician (hypothesis)</span>
        <div class="selos">
          <button
            type="button"
            class="selecao"
            :aria-pressed="!terra"
            @click="cenario('medico_bordo')"
          >
            Dr. Marcus on board
          </button>
          <button
            type="button"
            class="selecao"
            :aria-pressed="terra"
            @click="cenario('medico_terra')"
          >
            Earth only · Dra. Rivera
          </button>
        </div>
      </div>
      <div class="grupo">
        <span class="etiqueta">Link with Earth</span>
        <div class="selos">
          <button
            type="button"
            class="selecao"
            :aria-pressed="!!estado.dados.value?.blackout"
            @click="cenario('blackout')"
          >
            Blackout
          </button>
          <button type="button" class="selecao" @click="cenario('sinal_volta')">
            Signal returns
          </button>
        </div>
      </div>
      <div class="grupo largo">
        <span class="etiqueta">Watch signal (the models do the detecting)</span>
        <div class="selos">
          <button
            v-for="[r, c, t] in SINAIS"
            :key="r"
            type="button"
            class="selecao"
            @click="cenario(c, t)"
          >
            {{ r }}
          </button>
        </div>
      </div>
      <div class="grupo largo">
        <span class="etiqueta">Onboard events</span>
        <div class="selos">
          <button
            v-for="[r, c, t] in EVENTOS"
            :key="r"
            type="button"
            class="selecao"
            @click="cenario(c, t)"
          >
            {{ r }}
          </button>
          <button type="button" class="btn sm" @click="reiniciar()">Restart the simulation</button>
        </div>
      </div>
      <div class="grupo">
        <span class="etiqueta">Family on Earth (Earth-Orbit app)</span>
        <div class="selos">
          <button
            v-for="[r, t] in ACOES_FAMILIA"
            :key="r"
            type="button"
            class="selecao"
            @click="familia(t)"
          >
            {{ r }}
          </button>
        </div>
      </div>
      <p v-if="estado.dados.value && missao.dados.value" class="nota estado">
        <b>Physician:</b> {{ missao.dados.value.equipe.resumo }}<br />
        <b>Injected signal:</b> {{ fases }}. <b>Link:</b>
        <span :class="{ 'c-warn': estado.dados.value.blackout }">{{
          estado.dados.value.blackout ? 'no signal' : 'up'
        }}</span
        >{{ missao.dados.value.comprimido ? ' (in the demo, 1 min of delay = 1 s)' : '' }}.
        <b>Awaiting a human:</b> {{ abertos }}. <b>ECG:</b>
        {{ estado.dados.value.banco_ecg.em_uso.normal }} normal recordings and
        {{ estado.dados.value.banco_ecg.em_uso.fa }} AF recordings from the CinC 2017 test set.
      </p>
      <p v-else class="aviso-faixa offline">
        The API did not respond. The room needs it to inject scenarios (8-backend, or VITE_API_URL
        pointing at the published API).
      </p>
      <p v-if="erro" class="aviso-faixa erro" role="alert">{{ erro }}</p>
    </section>

    <div class="grade">
      <div v-for="t in TELAS" :key="t.rota" class="moldura">
        <header>
          <span>{{ t.titulo }}</span>
          <a :href="`${base}${t.rota}`" target="_blank" rel="noopener">open in a tab</a>
        </header>
        <iframe :src="`${base}${t.rota}`" :title="t.titulo"></iframe>
      </div>
    </div>
  </main>
</template>

<style scoped>
.sala {
  max-width: 1440px;
  margin: 0 auto;
  padding: 20px 16px 8px;
}
@media (max-width: 640px) {
  .cabeca h1 {
    font-size: 20px;
  }
  .moldura iframe {
    height: 560px;
  }
}
.cabeca {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 20px;
  margin-bottom: 14px;
}
.cabeca h1 {
  font-size: 22px;
}
.onde {
  margin-left: auto;
  text-align: right;
  font: 500 11px var(--mono);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--acento);
}
.controles {
  display: flex;
  flex-wrap: wrap;
  gap: 14px 28px;
}
.grupo {
  flex: 1 1 240px;
}
.grupo.largo {
  flex: 2 1 480px;
}
.grupo .etiqueta {
  display: block;
  margin-bottom: 6px;
}
.estado,
.controles .aviso-faixa {
  flex: 1 1 100%;
}
.grade {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 16px;
}
.moldura {
  overflow: hidden;
  border-radius: 14px;
  border: 1px solid var(--linha-forte);
  background: var(--bg-fim);
}
.moldura header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-bottom: 1px solid var(--linha);
  font-size: 12.5px;
  font-weight: 600;
}
.moldura a {
  color: var(--acento);
  font-weight: 400;
}
.moldura iframe {
  display: block;
  width: 100%;
  height: 680px;
  border: 0;
  background: var(--bg-fim);
}
@media (max-width: 1080px) {
  .grade {
    grid-template-columns: minmax(0, 1fr);
  }
  .onde {
    margin-left: 0;
    text-align: left;
  }
}
</style>

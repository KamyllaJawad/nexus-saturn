<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Heart } from 'lucide-vue-next'
import AstronautaAvatar from './AstronautaAvatar.vue'
import type { NivelSaude } from '@/mocks/tripulacao'
import type { Sexo } from '@/silhueta/contorno'
import type { CicloNoRelogio, EstadoRelogio } from '@/mocks/relogio'

const props = withDefaults(
  defineProps<{
    nivel: NivelSaude
    sexo: Sexo
    estado: EstadoRelogio
    ciclo?: CicloNoRelogio
    missao?: string
    // Telas do relógio (com a API). Sem `telas`, o relógio mostra só a face, como na prévia.
    telas?: { id: string; rotulo: string }[]
    telaAtual?: string
    // Fundo da tela em evento: alerta vermelho, aviso amarelo, privado roxo.
    fundo?: '' | 'crit' | 'warn' | 'roxo'
    // Circular (45 mm) ou quadrado (41 mm), como os dois relógios da demo.
    formato?: 'redondo' | 'quadrado'
    // Quantos sinais estão ótimos, em atenção e críticos (a face quadrada mostra).
    contagem?: { otimos: number; atencao: number; criticos: number }
  }>(),
  {
    missao: 'LEO',
    telas: undefined,
    telaAtual: undefined,
    fundo: '',
    formato: 'redondo',
    contagem: undefined,
  },
)
// Anel do relógio quadrado: retângulo com pathLength 100, então o traço é a própria %.
const tracoQuadrado = computed(() => `${Math.max(0, Math.min(100, props.estado.homeostase))} 100`)
const emit = defineEmits<{ proxima: []; tela: [id: string] }>()

// A face (hora, avatar, estado e sinais) é a tela "início".
const mostrarFace = computed(
  () => !props.telas?.length || !props.telaAtual || props.telaAtual === 'inicio',
)

const NOMES = ['Optimal', 'Caution', 'Critical']
const CIRCUNFERENCIA = 2 * Math.PI * 47
const traco = computed(() => {
  const cheio = (Math.max(0, Math.min(100, props.estado.homeostase)) / 100) * CIRCUNFERENCIA
  return `${cheio} ${CIRCUNFERENCIA}`
})

const subtitulo = computed(() => {
  const c = props.ciclo
  if (props.nivel === 0 && c && 'dia' in c) return `Phase ${c.fase} · within your pattern`
  return props.estado.motivo
})

const chipCiclo = computed(() => {
  const c = props.ciclo
  if (!c) return null
  if ('dia' in c) return { valor: `D${c.dia}`, rotulo: 'cycle' }
  if ('aviso' in c) return { valor: c.aviso, rotulo: 'calendar' }
  return { valor: c.metodo, rotulo: '' }
})

const hora = ref('')
let relogio = 0
function atualizarHora() {
  hora.value = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
}
onMounted(() => {
  atualizarHora()
  relogio = window.setInterval(atualizarHora, 10_000)
})
onUnmounted(() => window.clearInterval(relogio))
</script>

<template>
  <div class="aro" :class="[`n${nivel}`, formato]">
    <!-- A coroa passa para a próxima tela, como no relógio da demo -->
    <button
      v-if="telas?.length"
      type="button"
      class="botao"
      aria-label="Crown: next watch screen"
      @click="emit('proxima')"
    ></button>
    <div v-else class="botao" aria-hidden="true"></div>
    <div
      class="tela"
      :class="[formato, fundo ? `fundo-${fundo}` : '']"
      :role="mostrarFace ? 'img' : undefined"
      :aria-label="
        mostrarFace
          ? `Watch: ${NOMES[nivel]}, ${subtitulo}, HR ${estado.fc} bpm, SpO₂ ${estado.spo2}%`
          : undefined
      "
    >
      <svg
        v-if="mostrarFace && formato === 'quadrado'"
        class="anel"
        viewBox="0 0 236 292"
        aria-hidden="true"
      >
        <rect
          class="trilho quadrado"
          x="3"
          y="3"
          width="230"
          height="286"
          rx="55"
          pathLength="100"
        />
        <rect
          class="progresso quadrado"
          x="3"
          y="3"
          width="230"
          height="286"
          rx="55"
          pathLength="100"
          :stroke-dasharray="tracoQuadrado"
        />
      </svg>
      <svg v-else-if="mostrarFace" class="anel" viewBox="0 0 100 100" aria-hidden="true">
        <circle class="trilho" cx="50" cy="50" r="47" />
        <circle
          class="progresso"
          cx="50"
          cy="50"
          r="47"
          :stroke-dasharray="traco"
          transform="rotate(-90 50 50)"
        />
      </svg>

      <div v-if="mostrarFace" class="conteudo">
        <div class="topo">
          <span class="hora">{{ hora }}</span>
          <span class="missao">{{ missao }}</span>
        </div>
        <AstronautaAvatar :nivel="nivel" :sexo="sexo" />
        <div class="estado">{{ NOMES[nivel] }}</div>
        <div class="subtitulo">{{ subtitulo }}</div>
        <div class="chips">
          <span class="chip"
            ><Heart :size="11" class="coracao" aria-hidden="true" /><b>{{ estado.fc }}</b> bpm</span
          >
          <span class="chip"
            ><span class="o2">O₂</span><b>{{ estado.spo2 }}</b> %</span
          >
          <span v-if="chipCiclo" class="chip ciclo"
            >♀ <b>{{ chipCiclo.valor }}</b> {{ chipCiclo.rotulo }}</span
          >
        </div>
        <div v-if="formato === 'quadrado' && contagem" class="contagem">
          <span class="c0" :class="{ on: contagem.otimos }"><b>{{ contagem.otimos }}</b>optimal</span>
          <span class="c1" :class="{ on: contagem.atencao }"><b>{{ contagem.atencao }}</b>caution</span>
          <span class="c2" :class="{ on: contagem.criticos }"><b>{{ contagem.criticos }}</b>critical</span>
        </div>
      </div>
      <!-- As outras telas (sinais, Cosmo, estufa...) vêm de quem usa o relógio -->
      <div v-else class="conteudo-tela"><slot name="tela" /></div>

      <slot name="aviso" />

      <div
        v-if="telas && telas.length > 1"
        class="pontos"
        role="group"
        aria-label="Watch screens"
      >
        <button
          v-for="t in telas"
          :key="t.id"
          type="button"
          class="ponto"
          :class="{ alerta: t.id === 'evento' }"
          :aria-label="t.rotulo"
          :title="t.rotulo"
          :aria-current="t.id === (telaAtual ?? 'inicio')"
          @click="emit('tela', t.id)"
        >
          <i></i>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ---------- Relógio quadrado (41 mm), como o da demo ---------- */
.aro.quadrado {
  width: 264px;
  height: 320px;
  padding: 14px;
  border-radius: 72px;
  background: linear-gradient(160deg, #2b3448, #0e131d 70%);
}
.aro.quadrado .botao {
  top: 34%;
}
.tela.quadrado {
  border-radius: 58px;
}
.trilho.quadrado,
.progresso.quadrado {
  stroke-width: 4;
}
.progresso.quadrado {
  filter: drop-shadow(0 0 4px var(--cor));
}
.tela.quadrado .conteudo-tela {
  padding: 22px 18px 34px;
}
.tela.quadrado .conteudo {
  justify-content: center;
  gap: 2px;
  padding: 18px 12px 26px;
}
.tela.quadrado .conteudo :deep(.astro) {
  width: 64px;
}
.tela.quadrado .chips {
  max-width: 100%;
}
.tela.quadrado .chip {
  padding: 2px 5px;
  font-size: 9px;
}
.contagem {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  width: 100%;
  margin-top: 4px;
}
.contagem span {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 0;
  padding: 4px 2px;
  border-radius: 12px;
  border: 1px solid var(--linha);
  background: #101a30;
  font-size: 9px;
  color: var(--texto-fraco);
}
.contagem b {
  font-size: 15px;
}
.contagem .c0 b {
  color: var(--ok);
}
.contagem .c1 b {
  color: var(--warn);
}
.contagem .c2 b {
  color: var(--crit);
}
.contagem .on.c1 {
  border-color: rgba(245, 158, 11, 0.5);
}
.contagem .on.c2 {
  border-color: rgba(239, 68, 68, 0.6);
  background: rgba(239, 68, 68, 0.12);
}

.conteudo-tela {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 30px 36px 40px;
  text-align: center;
}
.tela.fundo-crit {
  background: radial-gradient(circle at 50% 42%, rgba(239, 68, 68, 0.34), #000 72%);
}
.tela.fundo-warn {
  background: radial-gradient(circle at 50% 42%, rgba(245, 158, 11, 0.24), #000 72%);
}
.tela.fundo-roxo {
  background: radial-gradient(circle at 50% 42%, rgba(139, 92, 246, 0.24), #000 72%);
}
.pontos {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 14px;
  display: flex;
  justify-content: center;
  gap: 0;
}
.ponto {
  display: grid;
  place-items: center;
  width: 15px;
  height: 16px;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}
.ponto i {
  display: block;
  width: 6px;
  height: 6px;
  border-radius: 3px;
  background: #3a475e;
  transition: width 0.15s;
}
.ponto.alerta i {
  background: var(--warn);
}
.ponto[aria-current='true'] i {
  width: 14px;
  background: var(--texto);
}
.ponto:focus-visible,
button.botao:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
button.botao {
  padding: 0;
  border: 0;
  cursor: pointer;
}

.aro {
  --cor: var(--ok);
  position: relative;
  width: 320px;
  height: 320px;
  padding: 16px;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 22%, #2b3448, #0e131d 62%);
  box-shadow:
    inset 0 0 0 1px #2e3850,
    0 24px 50px rgba(0, 0, 0, 0.65);
}
.n1 {
  --cor: var(--warn);
}
.n2 {
  --cor: var(--crit);
}

.botao {
  position: absolute;
  top: 50%;
  right: -9px;
  width: 13px;
  height: 40px;
  transform: translateY(-50%);
  border-radius: 5px;
  background: linear-gradient(90deg, #3a4560, #1d2433);
  box-shadow: inset 0 0 0 1px #46526f;
}

.tela {
  position: relative;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  overflow: hidden;
  background: #000;
}

.anel {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}
.trilho {
  fill: none;
  stroke: #1a2233;
  stroke-width: 1.4;
}
.progresso {
  fill: none;
  stroke: var(--cor);
  stroke-width: 1.4;
  stroke-linecap: round;
  filter: drop-shadow(0 0 1.5px var(--cor));
  transition: stroke-dasharray 0.6s;
}

.conteudo {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding-bottom: 30px;
  text-align: center;
}

.conteudo :deep(.astro) {
  width: 76px;
}

.topo {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}
.hora {
  font-size: 16px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.missao {
  padding: 1px 7px;
  border-radius: 99px;
  border: 1px solid var(--linha-forte);
  font-size: 10px;
  color: var(--texto-fraco);
}

.estado {
  margin-top: 4px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--cor);
}
.subtitulo {
  font-size: 11px;
  color: #a6b2c7;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px;
  margin-top: 6px;
  max-width: min(236px, 100%);
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 3px 7px;
  border-radius: 99px;
  background: #101a30;
  border: 1px solid var(--linha);
  font-size: 9.5px;
  white-space: nowrap;
  color: var(--texto-fraco);
}
.chip b {
  font-size: 12px;
  color: var(--texto);
}
.coracao {
  color: var(--crit);
}
.o2 {
  color: var(--acento);
  font-weight: 600;
}
.chip.ciclo {
  border-color: rgba(196, 181, 253, 0.35);
  background: rgba(139, 92, 246, 0.12);
  color: #c4b5fd;
}
/* A página estreita define o container. Aqui o relógio encolhe para caber, com a coroa. */
@container (max-width: 360px) {
  .aro {
    width: 100%;
    height: auto;
    aspect-ratio: 1;
  }
  .aro.quadrado {
    width: 100%;
    max-width: 264px;
    height: auto;
    aspect-ratio: 264 / 320;
  }
}
</style>

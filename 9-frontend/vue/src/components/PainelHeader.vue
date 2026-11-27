<script setup lang="ts">
import { computed } from 'vue'
import { Network, Signal, Wind, WifiOff } from 'lucide-vue-next'
import StatusChip from './StatusChip.vue'
import type { StatusNave } from '@/mocks/nave'

const props = defineProps<{ status: StatusNave }>()

const LIMITE_CO2 = 3

const co2Texto = computed(() => props.status.co2.toFixed(1))
const co2Alto = computed(() => props.status.co2 > LIMITE_CO2)
</script>

<template>
    <header class="painel-header">
        <div  class="painel-header-content">
            <h1 class="titulo">{{ status.titulo ?? 'Sickbay · Dr. Marcus' }}</h1>
            <p class="subtitulo">{{ status.subtitulo ?? 'Crew medical officer' }}</p>
        </div>
        <div class="chips">
            <StatusChip v-for="x in status.extras ?? []" :key="x.texto" :variante="x.variante">{{ x.texto }}</StatusChip>
            <StatusChip v-if="status.houstonOnline" :icone="Signal">
                Houston · {{ status.atrasoHouston }}
            </StatusChip>
            <StatusChip v-else variante="warn" :icone="WifiOff">
                Houston out of range
            </StatusChip>

            <StatusChip variante="ok" :icone="Network">
                Local network · {{ status.tripulantes }} crew
            </StatusChip>

            <StatusChip :variante="co2Alto ? 'warn' : 'normal'" :icone="Wind">
                CO₂ {{ co2Texto }} mmHg
            </StatusChip>
        </div>
    </header>
</template>

<style scoped>
header {
    color: white;
    padding: 10px;
}

.painel-header-content {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    padding: 20px;
    font-family:'DM Sans', sans-serif;
}

.titulo{
    font-size: 20px;
    margin: 30px 0px 0px 40px ;
}

.subtitulo{
    font-size: 14px;
    margin: 0px 0px 0px 40px;
    color: #a0a0a0;
}

.chips{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin:0px 60px;
    min-width: 0;
}
@media (max-width: 820px) {
    header {
        padding: 4px 0 8px;
    }
    .painel-header-content {
        padding: 8px 0 0;
    }
    .titulo {
        margin: 4px 16px 0;
        font-size: 18px;
    }
    .subtitulo {
        margin: 2px 16px 0;
    }
    .chips {
        margin: 10px 16px 0;
    }
}
</style>
<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import { conexao } from '@/servicos/api'
import { embutida, RODAPE } from '@/servicos/formato'
import logoNexus from '@/assets/saturn-nexus.png'
import logoSpaceApps from '@/assets/space-apps.png'

const TELAS = [
  { para: '/', nome: 'Simulation room' },
  { para: '/relogio', nome: 'Watch' },
  { para: '/bordo', nome: 'Onboard panel' },
  { para: '/houston', nome: 'Houston' },
  { para: '/familia', nome: 'Family' },
  { para: '/dados-ia', nome: 'Data and AI' },
]

const RAG_COSMO = 'https://nexus-saturn-sg9y3bs4xtruk7h9we6gww.streamlit.app/'

const EQUIPE: { nome: string; linkedin?: string }[] = [
  { nome: 'Kamylla Jawad', linkedin: 'https://www.linkedin.com/in/kamylla-jawad27/' },
  {
    nome: 'Maria Eduarda Nunes',
    linkedin: 'https://www.linkedin.com/in/maria-eduarda-nunes-ab4213206/',
  },
  { nome: 'Evelyn Lobo', linkedin: 'https://www.linkedin.com/in/evelyn-lobo-ab28b0189/' },
  { nome: 'Poliana Possenti', linkedin: 'https://www.linkedin.com/in/poliana-possenti-/' },
  { nome: 'Isabelle Cunha', linkedin: 'https://www.linkedin.com/in/isabelle-cunha-3b085a29a/' },
  { nome: 'Talita Caroline', linkedin: 'https://www.linkedin.com/in/talita-caroline-323687255/' },
]
</script>

<template>
  <!-- Dentro do iframe da sala, cada tela aparece sozinha, sem a navegação. -->
  <nav v-if="!embutida" class="nav" aria-label="AstroHealth OS screens">
    <!-- No celular os links ficam num bloco só, e o RAG numa linha de baixo.
         Senão o botão grande entra na mesma faixa e o toque abre o Streamlit. -->
    <div class="atalhos">
      <span class="marca">AstroHealth OS</span>
      <RouterLink v-for="t in TELAS" :key="t.para" :to="t.para" class="link">{{ t.nome }}</RouterLink>
    </div>
    <a
      :href="RAG_COSMO"
      target="_blank"
      rel="noopener noreferrer"
      class="rag"
      title="Opens Cosmo's RAG on Streamlit Cloud in another tab"
    >
      <span aria-hidden="true">✦</span> Try Cosmo's RAG
      <span aria-hidden="true" class="seta">↗</span>
    </a>
    <span class="conexao" :class="conexao" :title="conexao === 'api' ? 'Data from the API' : 'No API: sample data'">
      {{ conexao === 'api' ? 'API online' : conexao === 'offline' ? 'Offline mode' : 'Connecting…' }}
    </span>
  </nav>
  <RouterView />
  <footer v-if="!embutida" class="creditos">
    <img class="logo-nexus" :src="logoNexus" alt="Saturn Nexus" width="720" height="271" />
    <div class="creditos-texto">
      <p class="evento">
        <img
          class="logo-spaceapps"
          :src="logoSpaceApps"
          alt="NASA Space Apps Challenge"
          width="440"
          height="172"
        />
        <span>2026</span>
      </p>
      <p class="equipe">
        Saturn Nexus team
        <span class="pessoas">
          <template v-for="pessoa in EQUIPE" :key="pessoa.nome">
            <a
              v-if="pessoa.linkedin"
              :href="pessoa.linkedin"
              target="_blank"
              rel="noopener noreferrer"
              :title="`${pessoa.nome} on LinkedIn`"
              >{{ pessoa.nome }}</a
            >
            <span v-else>{{ pessoa.nome }}</span>
          </template>
        </span>
      </p>
      <p class="aviso">{{ RODAPE }} Cosmo explains; a human decides.</p>
    </div>
  </footer>
</template>

<style scoped>
.nav {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 6px;
  max-width: 100%;
  padding: 8px 16px;
  border-bottom: 1px solid var(--linha);
  background: rgba(13, 18, 28, 0.88);
  backdrop-filter: blur(8px);
}
.atalhos {
  display: contents;
}
.marca {
  margin-right: 10px;
  font-weight: 700;
  letter-spacing: 0.01em;
}
.link {
  display: inline-flex;
  align-items: center;
  padding: 5px 10px;
  border-radius: 8px;
  color: var(--texto-fraco);
  font-size: 13px;
  text-decoration: none;
}
.link:hover {
  color: var(--texto);
}
.link.router-link-exact-active {
  color: var(--texto);
  background: var(--superficie);
  box-shadow: inset 0 0 0 1px var(--linha-forte);
}
.link:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.rag {
  margin-left: 8px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  color: #0b1220;
  text-decoration: none;
  background: linear-gradient(135deg, #7dd3fc, #c4b5fd);
  box-shadow: 0 0 0 0 rgba(125, 211, 252, 0.55);
  animation: pulso 2.4s ease-out infinite;
}
.rag:hover {
  filter: brightness(1.08);
}
.rag:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.rag .seta {
  font-size: 12px;
}
@keyframes pulso {
  0% {
    box-shadow: 0 0 0 0 rgba(125, 211, 252, 0.55);
  }
  70% {
    box-shadow: 0 0 0 10px rgba(125, 211, 252, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(125, 211, 252, 0);
  }
}
@media (prefers-reduced-motion: reduce) {
  .rag {
    animation: none;
  }
}
@media (max-width: 840px) {
  .atalhos {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 6px;
    flex: 1 0 100%;
  }
  .link {
    min-height: 40px;
    padding: 8px 12px;
  }
  .rag {
    margin: 8px 0 0;
    animation: none;
  }
}
.conexao {
  margin-left: auto;
  font: 500 11px var(--mono);
  color: var(--texto-fraco);
}
.conexao.api {
  color: var(--ok);
}
.conexao.offline {
  color: var(--warn);
}
.creditos {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 14px 28px;
  margin-top: 12px;
  padding: 22px 20px 32px;
  border-top: 1px solid var(--linha);
  text-align: left;
}
.logo-nexus {
  display: block;
  height: 56px;
  width: auto;
}
.creditos-texto {
  display: flex;
  flex-direction: column;
  gap: 3px;
  max-width: 640px;
}
.evento {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 2px;
  color: var(--texto-medio);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.06em;
}
.logo-spaceapps {
  display: block;
  height: 36px;
  width: auto;
}
.equipe,
.aviso {
  margin: 0;
  color: var(--texto-fraco);
  font-size: 12px;
  line-height: 1.6;
}
.aviso {
  font-size: 11.5px;
}
.pessoas::before,
.pessoas > * + *::before {
  content: ' · ';
}
.pessoas > * {
  white-space: nowrap;
}
.equipe a {
  color: var(--texto);
  text-decoration: none;
}
.equipe a:hover {
  color: var(--acento);
  text-decoration: underline;
}
@media (max-width: 720px) {
  .creditos {
    flex-direction: column;
    text-align: center;
    padding-inline: 16px;
  }
  .logo-nexus {
    height: 48px;
  }
  .creditos-texto {
    align-self: stretch;
    width: 100%;
    max-width: 100%;
    min-width: 0;
  }
  .evento {
    justify-content: center;
  }
  .logo-spaceapps {
    height: 32px;
  }
  .equipe {
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .pessoas {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    max-width: 100%;
  }
  .pessoas::before {
    content: none;
  }
}
</style>

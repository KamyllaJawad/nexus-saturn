import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import RelogioPrototipo from '../RelogioPrototipo.vue'
import { PREVIA_ESTADO } from '@/mocks/relogio'

describe('RelogioPrototipo', () => {
  it('mostra o estado, os sinais e o chip do ciclo da astronauta', () => {
    const w = mount(RelogioPrototipo, {
      props: { nivel: 0, sexo: 'f', estado: PREVIA_ESTADO[0], ciclo: { dia: 16, fase: 'luteal' } },
    })
    expect(w.text()).toContain('Optimal')
    expect(w.text()).toContain('Phase luteal · within your pattern')
    expect(w.text()).toContain('D16')
  })

  it('em atenção e crítico, o motivo vem do sinal, nunca da fase do ciclo', () => {
    for (const nivel of [1, 2] as const) {
      const w = mount(RelogioPrototipo, {
        props: { nivel, sexo: 'f', estado: PREVIA_ESTADO[nivel], ciclo: { dia: 24, fase: 'luteal' } },
      })
      expect(w.text()).toContain(PREVIA_ESTADO[nivel].motivo)
      expect(w.text()).not.toContain('Phase luteal')
      expect(w.text()).toContain('D24') // o ciclo continua visível, como contexto
    }
  })

  it('no quadrado, o calendário do ciclo e a contagem ficam em três células', () => {
    const w = mount(RelogioPrototipo, {
      props: {
        nivel: 0,
        sexo: 'f',
        formato: 'quadrado',
        estado: PREVIA_ESTADO[0],
        ciclo: { aviso: 'today' },
        contagem: { otimos: 7, atencao: 0, criticos: 0 },
      },
    })
    const cells = w.findAll('.contagem > *')
    expect(cells).toHaveLength(3)
    expect(cells.map((c) => c.text().replace(/\s+/g, ''))).toEqual(['7optimal', '0caution', '0critical'])
    expect(w.get('.chip.ciclo').text()).toContain('today')
  })

  it('não mostra chip de ciclo para quem não tem contexto hormonal', () => {
    const w = mount(RelogioPrototipo, { props: { nivel: 0, sexo: 'm', estado: PREVIA_ESTADO[0] } })
    expect(w.text()).not.toContain('♀')
  })
})

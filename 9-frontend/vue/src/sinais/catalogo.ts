// Descrição de cada sinal vital mostrado nos cards: nome, unidade, ícone, fonte e como formatar o valor

import type { Component } from 'vue'
import { Activity, Droplet, Gauge, Heart, Waves, Wind } from 'lucide-vue-next'
import type { ChaveSinal, Vitais } from '@/mocks/tripulacao'

export interface InfoSinal {
  chave: ChaveSinal
  nome: string
  unidade: string
  fonte: string 
  icone: Component
  corIcone: string 
  formatar: (v: Vitais) => string
}

const milhar = (n: number) => Math.round(n).toLocaleString('en-US')

export const SINAIS: InfoSinal[] = [
  {
    chave: 'fc',
    nome: 'Heart rate',
    unidade: 'bpm',
    fonte: 'Watch · PPG + ECG',
    icone: Heart,
    corIcone: 'var(--crit)',
    formatar: (v) => String(Math.round(v.fc)),
  },
  {
    chave: 'spo2',
    nome: 'O₂ saturation',
    unidade: '%',
    fonte: 'Watch · pulse oximeter',
    icone: Waves,
    corIcone: 'var(--acento)',
    formatar: (v) => String(Math.round(v.spo2)),
  },
  {
    chave: 'pa',
    nome: 'Blood pressure',
    unidade: 'mmHg',
    fonte: 'Medical kit cuff',
    icone: Gauge,
    corIcone: 'var(--acento)',
    formatar: (v) => `${Math.round(v.paSis)}/${Math.round(v.paDia)}`,
  },
  {
    chave: 'resp',
    nome: 'Respiration',
    unidade: 'breaths/min',
    fonte: 'Chest patch',
    icone: Wind,
    corIcone: 'var(--acento)',
    formatar: (v) => String(Math.round(v.resp)),
  },
  {
    chave: 'hrv',
    nome: 'Heart rate variability',
    unidade: 'ms',
    fonte: 'Watch · PPG',
    icone: Activity,
    corIcone: 'var(--acento)',
    formatar: (v) => String(Math.round(v.hrv)),
  },
  {
    chave: 'agua',
    nome: 'Hydration',
    unidade: 'ml',
    fonte: 'Log + estimate',
    icone: Droplet,
    corIcone: 'var(--agua)',
    formatar: (v) => milhar(v.agua),
  },
]

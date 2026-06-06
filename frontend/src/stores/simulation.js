import { defineStore } from 'pinia'
import api from '../api'

export const useSimulationStore = defineStore('simulation', {
  state: () => ({
    running: false,
    tickCount: 0,
    activeCars: 0,
    speedMultiplier: 10,
  }),

  actions: {
    async start(config = {}) {
      await api.startSimulation({
        speed_multiplier: config.speed || this.speedMultiplier,
        arrival_rate: config.arrivalRate || 0.5,
      })
      this.running = true
    },

    async stop() {
      await api.stopSimulation()
      this.running = false
    },

    async step() {
      await api.simulationStep()
      await this.fetchStatus()
    },

    async fetchStatus() {
      const res = await api.simulationStatus()
      this.running = res.data.running
      this.tickCount = res.data.tick_count
      this.activeCars = res.data.active_cars
      this.speedMultiplier = res.data.speed_multiplier
    },
  },
})

import { defineStore } from 'pinia'
import api from '../api'

export const useGarageStore = defineStore('garage', {
  state: () => ({
    floors: [],
    currentFloor: 1,
    floorState: null,
    activePath: null,
    pedestrianPath: null,
    lastEta: 30,
    simulationCars: [],
    loading: false,
    pollInterval: null,
  }),

  getters: {
    spots: (state) => state.floorState?.spots || [],
    nodes: (state) => state.floorState?.nodes || [],
    edges: (state) => state.floorState?.edges || [],
    entranceNodes: (state) => (state.floorState?.nodes || []).filter(n => n.node_type === 'entrance'),
    elevatorNodes: (state) => (state.floorState?.nodes || []).filter(n => n.node_type === 'elevator'),
    allElevatorNodes() {
      return this.nodes.filter(n => n.node_type === 'elevator')
    },
    freeCount: (state) => (state.floorState?.spots || []).filter(s => s.status === 'free').length,
    occupiedCount: (state) => (state.floorState?.spots || []).filter(s => s.status === 'occupied').length,
    reservedCount: (state) => (state.floorState?.spots || []).filter(s => s.status === 'reserved').length,
  },

  actions: {
    async fetchFloors() {
      const res = await api.getFloors()
      this.floors = res.data
    },

    async fetchFloorState(floorId) {
      this.loading = true
      try {
        const res = await api.getFloorState(floorId || this.currentFloor)
        this.floorState = res.data
      } finally {
        this.loading = false
      }
    },

    async switchFloor(floorId) {
      this.currentFloor = floorId
      this.activePath = null
      this.pedestrianPath = null
      await this.fetchFloorState(floorId)
    },

    setActivePath(pathCoords, eta = 30) {
      this.activePath = pathCoords
      this.lastEta = eta
      this.pedestrianPath = null
    },

    setPedestrianPath(pathCoords) {
      this.pedestrianPath = pathCoords
      this.activePath = null
    },

    clearPaths() {
      this.activePath = null
      this.pedestrianPath = null
    },

    addSimulationCar(pathCoords, eta) {
      this.simulationCars.push({ path: pathCoords, eta })
    },

    startPolling(interval = 2000) {
      this.stopPolling()
      this.pollInterval = setInterval(() => {
        this.fetchFloorState()
      }, interval)
    },

    stopPolling() {
      if (this.pollInterval) {
        clearInterval(this.pollInterval)
        this.pollInterval = null
      }
    },
  },
})

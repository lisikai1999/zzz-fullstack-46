import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
})

export default {
  getFloorState(floorId) {
    return api.get(`/floors/${floorId}/state`)
  },
  getFloors() {
    return api.get('/topology/floors')
  },
  getSpots(params) {
    return api.get('/spots', { params })
  },
  recommend(data) {
    return api.post('/guidance/recommend', data)
  },
  allocateBatch(data) {
    return api.post('/guidance/allocate-batch', data)
  },
  findByPlate(plate) {
    return api.get(`/car-finding/by-plate/${plate}`)
  },
  findBySpot(spotNumber) {
    return api.get(`/car-finding/by-spot/${spotNumber}`)
  },
  navigate(data) {
    return api.post('/car-finding/navigate', data)
  },
  startSimulation(config) {
    return api.post('/simulation/start', config)
  },
  stopSimulation() {
    return api.post('/simulation/stop')
  },
  simulationStatus() {
    return api.get('/simulation/status')
  },
  simulationStep() {
    return api.post('/simulation/step')
  },
  getOccupancy() {
    return api.get('/statistics/occupancy')
  },
  getTurnover() {
    return api.get('/statistics/turnover')
  },
  getDuration() {
    return api.get('/statistics/duration')
  },
  getHeatmap(floorId) {
    return api.get(`/statistics/heatmap/${floorId}`)
  },
}

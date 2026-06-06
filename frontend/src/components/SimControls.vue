<template>
  <div class="sim-controls">
    <div class="sim-left">
      <button class="sim-btn" :class="{ running: sim.running }" @click="toggleSim">
        {{ sim.running ? '停止模拟' : '开始模拟' }}
      </button>
      <button class="sim-btn step" @click="doStep" :disabled="sim.running">单步</button>
    </div>

    <div class="sim-center">
      <label>速度: {{ speed }}x</label>
      <input type="range" min="1" max="50" v-model.number="speed" :disabled="sim.running" />
    </div>

    <div class="sim-right">
      <span class="sim-stat">Tick: {{ sim.tickCount }}</span>
      <span class="sim-stat">在场: {{ sim.activeCars }}辆</span>
      <span v-if="sim.running" class="sim-stat live-dot">LIVE</span>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { useSimulationStore } from '../stores/simulation'
import { useGarageStore } from '../stores/garage'
import api from '../api'

const sim = useSimulationStore()
const garage = useGarageStore()
const speed = ref(10)

async function toggleSim() {
  if (sim.running) {
    await sim.stop()
    garage.stopPolling()
  } else {
    await sim.start({ speed: speed.value })
    garage.startPolling(2000)
  }
}

async function doStep() {
  try {
    const res = await api.simulationStep()
    await sim.fetchStatus()
    await garage.fetchFloorState()
    // Trigger car animations for new arrivals
    if (res.data.new_cars) {
      for (const car of res.data.new_cars) {
        garage.addSimulationCar(car.path_coords, car.eta_seconds)
      }
    }
  } catch (e) {
    console.error('Step failed:', e)
  }
}

let statusInterval = null
watch(() => sim.running, (running) => {
  if (running) {
    statusInterval = setInterval(() => sim.fetchStatus(), 2000)
  } else {
    if (statusInterval) {
      clearInterval(statusInterval)
      statusInterval = null
    }
  }
})

onUnmounted(() => {
  if (statusInterval) {
    clearInterval(statusInterval)
  }
})
</script>

<style scoped>
.sim-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: #16213e;
  border-radius: 8px;
  margin-top: 12px;
  border: 1px solid #0f3460;
}

.sim-left {
  display: flex;
  gap: 8px;
}

.sim-btn {
  padding: 6px 16px;
  border: 1px solid #0f3460;
  background: #1a1a2e;
  color: #aaa;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.sim-btn:hover { border-color: #00d4ff; color: #00d4ff; }
.sim-btn.running { background: #9d0208; border-color: #ff6b6b; color: #ff6b6b; }
.sim-btn.step:disabled { opacity: 0.4; cursor: not-allowed; }

.sim-center {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sim-center label {
  font-size: 12px;
  color: #888;
  white-space: nowrap;
}

.sim-center input[type="range"] {
  width: 120px;
}

.sim-right {
  display: flex;
  gap: 12px;
  align-items: center;
}

.sim-stat {
  font-size: 12px;
  color: #888;
}

.live-dot {
  color: #52b788;
  font-weight: 700;
  font-size: 10px;
  animation: blink 1s step-end infinite;
}

@keyframes blink {
  50% { opacity: 0; }
}
</style>

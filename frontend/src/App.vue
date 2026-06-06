<template>
  <div class="app">
    <header class="app-header">
      <h1>智能停车诱导系统</h1>
      <div class="stats">
        <span class="stat free">空闲: {{ garage.freeCount }}</span>
        <span class="stat occupied">占用: {{ garage.occupiedCount }}</span>
        <span class="stat reserved">预留: {{ garage.reservedCount }}</span>
      </div>
    </header>

    <div class="app-body">
      <div class="main-panel">
        <FloorSelector />
        <FloorPlan />
        <SimControls />
      </div>

      <div class="side-panel">
        <div class="tab-buttons">
          <button :class="{ active: activeTab === 'guidance' }" @click="activeTab = 'guidance'">车位推荐</button>
          <button :class="{ active: activeTab === 'find' }" @click="activeTab = 'find'">反向寻车</button>
          <button :class="{ active: activeTab === 'dashboard' }" @click="activeTab = 'dashboard'">数据看板</button>
        </div>
        <GuidancePanel v-if="activeTab === 'guidance'" />
        <CarFindPanel v-if="activeTab === 'find'" />
        <Dashboard v-if="activeTab === 'dashboard'" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useGarageStore } from './stores/garage'
import FloorPlan from './components/FloorPlan.vue'
import FloorSelector from './components/FloorSelector.vue'
import GuidancePanel from './components/GuidancePanel.vue'
import CarFindPanel from './components/CarFindPanel.vue'
import SimControls from './components/SimControls.vue'
import Dashboard from './components/Dashboard.vue'

const garage = useGarageStore()
const activeTab = ref('guidance')

onMounted(async () => {
  await garage.fetchFloors()
  await garage.fetchFloorState(1)
})

onUnmounted(() => {
  garage.stopPolling()
})
</script>

<style>
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: #16213e;
  border-bottom: 1px solid #0f3460;
}

.app-header h1 {
  font-size: 20px;
  color: #00d4ff;
}

.stats {
  display: flex;
  gap: 16px;
}

.stat {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 600;
}

.stat.free { background: #1b4332; color: #52b788; }
.stat.occupied { background: #3d0000; color: #ff6b6b; }
.stat.reserved { background: #3d3200; color: #ffd43b; }

.app-body {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.main-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 16px;
  min-width: 0;
}

.side-panel {
  width: 360px;
  background: #16213e;
  border-left: 1px solid #0f3460;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.tab-buttons {
  display: flex;
  border-bottom: 1px solid #0f3460;
}

.tab-buttons button {
  flex: 1;
  padding: 12px 8px;
  background: none;
  border: none;
  color: #888;
  font-size: 13px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: all 0.2s;
}

.tab-buttons button.active {
  color: #00d4ff;
  border-bottom-color: #00d4ff;
}

.tab-buttons button:hover {
  color: #ccc;
}
</style>

<template>
  <div class="panel dashboard">
    <h3>数据看板</h3>

    <button class="btn-refresh" @click="refresh">刷新数据</button>

    <div class="section">
      <h4>实时占用率</h4>
      <div class="occupancy-grid">
        <div v-for="o in occupancy" :key="o.zone_id" class="occ-card">
          <div class="occ-zone">{{ o.zone_id }}</div>
          <div class="occ-bar-container">
            <div class="occ-bar" :style="{ width: (o.utilization * 100) + '%', background: barColor(o.utilization) }"></div>
          </div>
          <div class="occ-nums">
            <span>{{ o.occupied }}/{{ o.total }}</span>
            <span>{{ (o.utilization * 100).toFixed(0) }}%</span>
          </div>
        </div>
      </div>
    </div>

    <div class="section">
      <h4>周转率</h4>
      <div v-if="turnover.length === 0" class="empty">暂无数据，请先运行模拟</div>
      <div v-for="t in turnover" :key="t.zone_id" class="turnover-item">
        <span class="zone">{{ t.zone_id }}</span>
        <span class="dur">平均 {{ t.avg_duration_minutes.toFixed(1) }} 分钟</span>
      </div>
    </div>

    <div class="section">
      <h4>停车时长分布</h4>
      <div v-if="duration.length === 0" class="empty">暂无数据</div>
      <div class="duration-chart">
        <div v-for="d in duration" :key="d.bucket" class="dur-bar-group">
          <div class="dur-bar" :style="{ height: durBarHeight(d.count) + 'px' }"></div>
          <div class="dur-label">{{ d.bucket }}</div>
          <div class="dur-count">{{ d.count }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const occupancy = ref([])
const turnover = ref([])
const duration = ref([])

async function refresh() {
  try {
    const [occRes, turnRes, durRes] = await Promise.all([
      api.getOccupancy(),
      api.getTurnover(),
      api.getDuration(),
    ])
    occupancy.value = occRes.data
    turnover.value = turnRes.data
    duration.value = durRes.data
  } catch (e) {
    console.error('Dashboard refresh failed:', e)
  }
}

function barColor(util) {
  if (util > 0.8) return '#ff6b6b'
  if (util > 0.5) return '#e09f3e'
  return '#52b788'
}

function durBarHeight(count) {
  const max = Math.max(...duration.value.map(d => d.count), 1)
  return (count / max) * 80
}

onMounted(refresh)
</script>

<style scoped>
.panel { padding: 16px; }

h3 {
  color: #9b59b6;
  font-size: 15px;
  margin-bottom: 12px;
}

h4 {
  font-size: 13px;
  color: #aaa;
  margin-bottom: 8px;
}

.btn-refresh {
  padding: 6px 12px;
  background: #0f3460;
  border: 1px solid #00d4ff;
  color: #00d4ff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  margin-bottom: 16px;
}

.section {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #0f3460;
}

.occupancy-grid {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.occ-card {
  padding: 6px 8px;
  background: #0d1117;
  border-radius: 4px;
}

.occ-zone {
  font-size: 11px;
  color: #888;
  margin-bottom: 4px;
}

.occ-bar-container {
  height: 6px;
  background: #1a1a2e;
  border-radius: 3px;
  overflow: hidden;
}

.occ-bar {
  height: 100%;
  border-radius: 3px;
  transition: width 0.5s ease;
}

.occ-nums {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #666;
  margin-top: 2px;
}

.turnover-item {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  padding: 4px 8px;
  background: #0d1117;
  border-radius: 4px;
  margin-bottom: 4px;
}

.turnover-item .zone { color: #888; }
.turnover-item .dur { color: #aaa; }

.empty {
  font-size: 12px;
  color: #555;
  text-align: center;
  padding: 12px;
}

.duration-chart {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 100px;
  padding-top: 10px;
}

.dur-bar-group {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.dur-bar {
  width: 100%;
  background: #9b59b6;
  border-radius: 3px 3px 0 0;
  min-height: 2px;
}

.dur-label {
  font-size: 9px;
  color: #666;
  margin-top: 4px;
  text-align: center;
}

.dur-count {
  font-size: 10px;
  color: #aaa;
}
</style>

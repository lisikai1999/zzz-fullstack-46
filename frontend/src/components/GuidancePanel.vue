<template>
  <div class="panel guidance-panel">
    <h3>车位推荐</h3>

    <div class="form-group">
      <label>入口选择</label>
      <select v-model="entryNodeId">
        <option v-for="n in entranceNodes" :key="n.id" :value="n.id">
          {{ n.label || `入口 ${n.id}` }}
        </option>
      </select>
    </div>

    <div class="form-group">
      <label>目标电梯</label>
      <select v-model="elevatorNodeId">
        <option v-for="n in elevatorNodes" :key="n.id" :value="n.id">
          {{ n.label || `电梯 ${n.id}` }}
        </option>
      </select>
    </div>

    <button class="btn primary" @click="findSpot" :disabled="loading">
      {{ loading ? '搜索中...' : '智能推荐车位' }}
    </button>

    <div v-if="result" class="result">
      <div class="result-header">推荐车位</div>
      <div class="result-item">
        <span class="label">车位号:</span>
        <span class="value">{{ result.spot_number }}</span>
      </div>
      <div class="result-item">
        <span class="label">楼层:</span>
        <span class="value">B{{ result.floor_id }}</span>
      </div>
      <div class="result-item">
        <span class="label">预计到达:</span>
        <span class="value">{{ Math.round(result.eta_seconds) }}秒</span>
      </div>
      <div class="result-item">
        <span class="label">路径代价:</span>
        <span class="value">{{ result.total_cost.toFixed(1) }}</span>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <hr class="divider" />

    <h3>批量分配测试</h3>
    <div class="form-group">
      <label>同时进场车辆数</label>
      <input type="number" v-model.number="batchCount" min="2" max="10" />
    </div>
    <button class="btn secondary" @click="batchAllocate" :disabled="loading">
      模拟批量分配
    </button>

    <div v-if="batchResults.length" class="batch-results">
      <div v-for="r in batchResults" :key="r.car_id" class="batch-item">
        <span>{{ r.car_id }}: {{ r.spot_number }} (ETA {{ Math.round(r.eta_seconds) }}s)</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useGarageStore } from '../stores/garage'
import api from '../api'

const garage = useGarageStore()
const loading = ref(false)
const result = ref(null)
const error = ref('')
const entryNodeId = ref(null)
const elevatorNodeId = ref(null)
const batchCount = ref(3)
const batchResults = ref([])

const entranceNodes = computed(() =>
  garage.nodes.filter(n => n.node_type === 'entrance')
)

const elevatorNodes = computed(() =>
  garage.nodes.filter(n => n.node_type === 'elevator')
)

async function findSpot() {
  if (!entryNodeId.value || !elevatorNodeId.value) {
    error.value = '请选择入口和目标电梯'
    return
  }
  loading.value = true
  error.value = ''
  result.value = null
  garage.clearPaths()

  try {
    const res = await api.recommend({
      entry_node_id: entryNodeId.value,
      target_elevator_id: elevatorNodeId.value,
    })
    if (res.data.spot_id) {
      result.value = res.data
      garage.setActivePath(res.data.path_coords, res.data.eta_seconds)
      if (res.data.floor_id !== garage.currentFloor) {
        await garage.switchFloor(res.data.floor_id)
      }
    } else {
      error.value = '没有可用车位'
    }
  } catch (e) {
    error.value = '推荐失败: ' + (e.response?.data?.detail || e.message)
  } finally {
    loading.value = false
  }
}

async function batchAllocate() {
  loading.value = true
  error.value = ''
  batchResults.value = []

  const entries = entranceNodes.value
  const elevators = elevatorNodes.value
  if (!entries.length || !elevators.length) {
    error.value = '无入口或电梯节点'
    loading.value = false
    return
  }

  const cars = []
  for (let i = 0; i < batchCount.value; i++) {
    cars.push({
      car_id: `CAR-${i + 1}`,
      entry_node_id: entries[i % entries.length].id,
      target_elevator_id: elevators[i % elevators.length].id,
    })
  }

  try {
    const res = await api.allocateBatch({ cars })
    batchResults.value = res.data
  } catch (e) {
    error.value = '批量分配失败: ' + (e.response?.data?.detail || e.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.panel {
  padding: 16px;
}

h3 {
  color: #00d4ff;
  font-size: 15px;
  margin-bottom: 12px;
}

.form-group {
  margin-bottom: 12px;
}

.form-group label {
  display: block;
  font-size: 12px;
  color: #888;
  margin-bottom: 4px;
}

.form-group select,
.form-group input {
  width: 100%;
  padding: 8px 12px;
  background: #1a1a2e;
  border: 1px solid #0f3460;
  color: #eee;
  border-radius: 4px;
  font-size: 13px;
}

.btn {
  width: 100%;
  padding: 10px;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn.primary {
  background: linear-gradient(135deg, #0077b6, #00d4ff);
  color: #fff;
}

.btn.secondary {
  background: #0f3460;
  color: #00d4ff;
  border: 1px solid #00d4ff;
  margin-top: 8px;
}

.result {
  margin-top: 16px;
  padding: 12px;
  background: #0d1117;
  border-radius: 6px;
  border: 1px solid #0f3460;
}

.result-header {
  font-size: 13px;
  color: #52b788;
  font-weight: 600;
  margin-bottom: 8px;
}

.result-item {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  padding: 4px 0;
}

.result-item .label { color: #888; }
.result-item .value { color: #eee; font-weight: 500; }

.error {
  margin-top: 12px;
  padding: 8px;
  background: #3d0000;
  border-radius: 4px;
  color: #ff6b6b;
  font-size: 12px;
}

.divider {
  border: none;
  border-top: 1px solid #0f3460;
  margin: 20px 0;
}

.batch-results {
  margin-top: 12px;
  font-size: 12px;
}

.batch-item {
  padding: 6px 8px;
  background: #0d1117;
  border-radius: 4px;
  margin-bottom: 4px;
  color: #aaa;
}
</style>

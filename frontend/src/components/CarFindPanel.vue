<template>
  <div class="panel car-find-panel">
    <h3>反向寻车</h3>

    <div class="search-mode">
      <button :class="{ active: mode === 'plate' }" @click="mode = 'plate'">车牌号</button>
      <button :class="{ active: mode === 'spot' }" @click="mode = 'spot'">车位号</button>
    </div>

    <div class="form-group">
      <label>{{ mode === 'plate' ? '输入车牌号' : '输入车位号' }}</label>
      <input
        v-model="searchQuery"
        :placeholder="mode === 'plate' ? '如: ABC1234' : '如: B1-A-001'"
        @keyup.enter="search"
      />
    </div>

    <div class="form-group">
      <label>您所在电梯</label>
      <select v-model="fromNodeId">
        <option v-for="n in elevatorNodes" :key="n.id" :value="n.id">
          {{ n.label || `电梯 ${n.id}` }}
        </option>
      </select>
    </div>

    <button class="btn primary" @click="search" :disabled="loading">
      {{ loading ? '搜索中...' : '寻找车辆' }}
    </button>

    <div v-if="foundSpot" class="result">
      <div class="result-header">车辆位置</div>
      <div class="result-item">
        <span class="label">车位:</span>
        <span class="value">{{ foundSpot.spot_number }}</span>
      </div>
      <div class="result-item">
        <span class="label">楼层:</span>
        <span class="value">B{{ foundSpot.floor_id }}</span>
      </div>
      <div v-if="navResult" class="result-item">
        <span class="label">步行距离:</span>
        <span class="value">{{ navResult.distance.toFixed(1) }}m</span>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useGarageStore } from '../stores/garage'
import api from '../api'

const garage = useGarageStore()
const mode = ref('plate')
const searchQuery = ref('')
const fromNodeId = ref(null)
const loading = ref(false)
const foundSpot = ref(null)
const navResult = ref(null)
const error = ref('')

const elevatorNodes = computed(() =>
  garage.nodes.filter(n => n.node_type === 'elevator')
)

async function search() {
  if (!searchQuery.value) return
  loading.value = true
  error.value = ''
  foundSpot.value = null
  navResult.value = null
  garage.clearPaths()

  try {
    let spotInfo
    if (mode.value === 'plate') {
      const res = await api.findByPlate(searchQuery.value)
      spotInfo = res.data
    } else {
      const res = await api.findBySpot(searchQuery.value)
      spotInfo = res.data
    }
    foundSpot.value = spotInfo

    if (spotInfo.floor_id !== garage.currentFloor) {
      await garage.switchFloor(spotInfo.floor_id)
    }

    if (fromNodeId.value) {
      const navRes = await api.navigate({
        from_node_id: fromNodeId.value,
        to_spot_id: spotInfo.spot_id,
      })
      navResult.value = navRes.data
      garage.setPedestrianPath(navRes.data.path_coords)
    }
  } catch (e) {
    error.value = e.response?.status === 404 ? '未找到该车辆' : '搜索失败: ' + e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.panel { padding: 16px; }

h3 {
  color: #ffd43b;
  font-size: 15px;
  margin-bottom: 12px;
}

.search-mode {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.search-mode button {
  flex: 1;
  padding: 6px;
  background: #1a1a2e;
  border: 1px solid #0f3460;
  color: #888;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
}

.search-mode button.active {
  background: #0f3460;
  color: #ffd43b;
  border-color: #ffd43b;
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
}

.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.btn.primary {
  background: linear-gradient(135deg, #e09f3e, #ffd43b);
  color: #1a1a2e;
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
  color: #ffd43b;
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
.result-item .value { color: #eee; }

.error {
  margin-top: 12px;
  padding: 8px;
  background: #3d0000;
  border-radius: 4px;
  color: #ff6b6b;
  font-size: 12px;
}
</style>

<template>
  <div class="floor-plan-container">
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      class="floor-plan"
      preserveAspectRatio="xMidYMid meet"
    >
      <!-- Background -->
      <rect x="0" y="0" :width="width" :height="height" fill="#1a1a2e" />

      <!-- Road edges with direction indicators -->
      <g v-for="edge in garage.edges" :key="'e-' + edge.id">
        <line
          :x1="getNodeX(edge.from_node_id)"
          :y1="getNodeY(edge.from_node_id)"
          :x2="getNodeX(edge.to_node_id)"
          :y2="getNodeY(edge.to_node_id)"
          :stroke="edgeColor(edge)"
          stroke-width="0.8"
          :stroke-opacity="edge.is_oneway ? 0.5 : 0.3"
        />
        <!-- One-way arrow indicator -->
        <polygon
          v-if="edge.is_oneway"
          :points="arrowHead(edge)"
          :fill="edgeColor(edge)"
          fill-opacity="0.6"
        />
      </g>

      <!-- Zone heatmap overlay -->
      <rect
        v-for="zone in heatmapData"
        :key="'z-' + zone.zone_id"
        :x="zone.x - zone.width / 2"
        :y="zone.y - zone.height / 2"
        :width="zone.width"
        :height="zone.height"
        :fill="heatColor(zone.utilization)"
        :opacity="0.15 + zone.utilization * 0.3"
        rx="2"
        pointer-events="none"
      />

      <!-- Parking spots -->
      <rect
        v-for="spot in garage.spots"
        :key="'s-' + spot.id"
        :x="spot.x - spot.width / 2"
        :y="spot.y - spot.height / 2"
        :width="spot.width"
        :height="spot.height"
        :fill="spotColor(spot.status)"
        :stroke="spotStroke(spot.status)"
        stroke-width="0.2"
        rx="0.3"
        class="spot"
      >
        <title>{{ spot.spot_number }} ({{ spot.status }})</title>
      </rect>

      <!-- Special nodes -->
      <g v-for="node in specialNodes" :key="'n-' + node.id">
        <circle
          :cx="node.x"
          :cy="node.y"
          :r="nodeRadius(node)"
          :fill="nodeColor(node)"
          stroke="#fff"
          stroke-width="0.3"
        />
        <text
          :x="node.x"
          :y="node.y + 0.8"
          text-anchor="middle"
          fill="#fff"
          font-size="2.5"
          font-weight="bold"
        >{{ nodeIcon(node) }}</text>
      </g>

      <!-- Vehicle path overlay (guidance line) -->
      <polyline
        v-if="garage.activePath"
        :points="pathPoints(garage.activePath)"
        fill="none"
        stroke="#00d4ff"
        stroke-width="1.5"
        stroke-dasharray="3,2"
        stroke-linecap="round"
        class="path-animated"
      />

      <!-- Pedestrian path overlay -->
      <polyline
        v-if="garage.pedestrianPath"
        :points="pathPoints(garage.pedestrianPath)"
        fill="none"
        stroke="#ffd43b"
        stroke-width="1.2"
        stroke-dasharray="2,2"
        stroke-linecap="round"
        class="path-animated ped-path"
      />

      <!-- Animated car icons moving along paths -->
      <g v-for="car in animatedCars" :key="car.id" class="car-icon">
        <rect
          :x="car.x - 1.8"
          :y="car.y - 1"
          width="3.6"
          height="2"
          rx="0.5"
          :fill="car.color"
          stroke="#fff"
          stroke-width="0.2"
        />
        <!-- Headlights -->
        <circle :cx="car.x + 1.4" :cy="car.y - 0.3" r="0.3" fill="#ffe066" />
        <circle :cx="car.x + 1.4" :cy="car.y + 0.3" r="0.3" fill="#ffe066" />
        <!-- Direction trail -->
        <line
          :x1="car.x - 1.8"
          :y1="car.y"
          :x2="car.x - 3.5"
          :y2="car.y"
          stroke="#00d4ff"
          stroke-width="0.3"
          stroke-opacity="0.4"
          stroke-dasharray="0.5,0.5"
        />
      </g>

      <!-- Destination marker (pulsing) -->
      <g v-if="garage.activePath && garage.activePath.length > 0">
        <circle
          :cx="garage.activePath[garage.activePath.length - 1].x"
          :cy="garage.activePath[garage.activePath.length - 1].y"
          r="2"
          fill="none"
          stroke="#52b788"
          stroke-width="0.4"
          class="pulse-ring"
        />
        <circle
          :cx="garage.activePath[garage.activePath.length - 1].x"
          :cy="garage.activePath[garage.activePath.length - 1].y"
          r="1"
          fill="#52b788"
          fill-opacity="0.6"
        />
      </g>
    </svg>
  </div>
</template>

<script setup>
import { computed, ref, watch, onUnmounted } from 'vue'
import { useGarageStore } from '../stores/garage'
import api from '../api'

const garage = useGarageStore()
const heatmapData = ref([])
const animatedCars = ref([])

let carIdCounter = 0
let animationFrameId = null

const width = computed(() => garage.floorState?.width || 200)
const height = computed(() => garage.floorState?.height || 120)

const nodeMap = computed(() => {
  const map = {}
  for (const n of garage.nodes) {
    map[n.id] = n
  }
  return map
})

const specialNodes = computed(() =>
  garage.nodes.filter(n => n.node_type === 'entrance' || n.node_type === 'elevator' || n.node_type === 'ramp' || n.node_type === 'stair')
)

function getNodeX(id) {
  return nodeMap.value[id]?.x || 0
}

function getNodeY(id) {
  return nodeMap.value[id]?.y || 0
}

function spotColor(status) {
  switch (status) {
    case 'free': return '#2d6a4f'
    case 'occupied': return '#9d0208'
    case 'reserved': return '#e09f3e'
    default: return '#333'
  }
}

function spotStroke(status) {
  switch (status) {
    case 'free': return '#52b788'
    case 'occupied': return '#ff6b6b'
    case 'reserved': return '#ffd43b'
    default: return '#555'
  }
}

function edgeColor(edge) {
  if (edge.edge_type === 'ramp_up' || edge.edge_type === 'ramp_down') return '#e09f3e'
  if (edge.edge_type === 'pedestrian' || edge.edge_type === 'stair') return '#9b59b6'
  if (edge.is_oneway) return '#5a7d9a'
  return '#4a5568'
}

function arrowHead(edge) {
  const x1 = getNodeX(edge.from_node_id)
  const y1 = getNodeY(edge.from_node_id)
  const x2 = getNodeX(edge.to_node_id)
  const y2 = getNodeY(edge.to_node_id)
  // Arrow at 70% along edge
  const t = 0.7
  const mx = x1 + (x2 - x1) * t
  const my = y1 + (y2 - y1) * t
  const dx = x2 - x1
  const dy = y2 - y1
  const len = Math.sqrt(dx * dx + dy * dy) || 1
  const ux = dx / len
  const uy = dy / len
  const size = 1.5
  const px = -uy * size * 0.5
  const py = ux * size * 0.5
  return `${mx + ux * size},${my + uy * size} ${mx + px},${my + py} ${mx - px},${my - py}`
}

function nodeColor(node) {
  switch (node.node_type) {
    case 'entrance': return '#00d4ff'
    case 'elevator': return '#9b59b6'
    case 'ramp': return '#e09f3e'
    case 'stair': return '#6c5ce7'
    default: return '#555'
  }
}

function nodeRadius(node) {
  return node.node_type === 'entrance' ? 3 : 2.5
}

function nodeIcon(node) {
  switch (node.node_type) {
    case 'entrance': return 'P'
    case 'elevator': return 'E'
    case 'ramp': return 'R'
    case 'stair': return 'S'
    default: return ''
  }
}

function pathPoints(coords) {
  return coords.map(c => `${c.x},${c.y}`).join(' ')
}

function heatColor(utilization) {
  if (utilization > 0.8) return '#ff0000'
  if (utilization > 0.5) return '#ff8800'
  return '#00ff88'
}

// ===== Vehicle Entry Animation =====
const CAR_COLORS = ['#00d4ff', '#52b788', '#ffd43b', '#ff6b6b', '#9b59b6', '#e09f3e']

function startCarAnimation(pathCoords, etaSeconds) {
  if (!pathCoords || pathCoords.length < 2) return

  carIdCounter++
  const car = {
    id: carIdCounter,
    x: pathCoords[0].x,
    y: pathCoords[0].y,
    color: CAR_COLORS[carIdCounter % CAR_COLORS.length],
    path: pathCoords,
    progress: 0,
    speed: 1 / Math.max(etaSeconds * 0.3, 2),  // complete in ~30% of real ETA for visual effect
    startTime: Date.now(),
  }
  animatedCars.value.push(car)

  if (!animationFrameId) {
    animateLoop()
  }
}

function animateLoop() {
  const now = Date.now()
  const toRemove = []

  for (const car of animatedCars.value) {
    const elapsed = (now - car.startTime) / 1000
    car.progress = Math.min(elapsed * car.speed, 1.0)

    // Interpolate position along path
    const totalSegments = car.path.length - 1
    const rawIdx = car.progress * totalSegments
    const segIdx = Math.min(Math.floor(rawIdx), totalSegments - 1)
    const t = rawIdx - segIdx

    const p1 = car.path[segIdx]
    const p2 = car.path[Math.min(segIdx + 1, car.path.length - 1)]
    car.x = p1.x + (p2.x - p1.x) * t
    car.y = p1.y + (p2.y - p1.y) * t

    if (car.progress >= 1.0) {
      toRemove.push(car.id)
    }
  }

  if (toRemove.length) {
    animatedCars.value = animatedCars.value.filter(c => !toRemove.includes(c.id))
  }

  if (animatedCars.value.length > 0) {
    animationFrameId = requestAnimationFrame(animateLoop)
  } else {
    animationFrameId = null
  }
}

// Watch for new path guidance to trigger animation
watch(() => garage.activePath, (newPath) => {
  if (newPath && newPath.length >= 2) {
    startCarAnimation(newPath, garage.lastEta || 30)
  }
})

// Watch for simulation-generated car entries
watch(() => garage.simulationCars, (cars) => {
  if (cars && cars.length > 0) {
    for (const car of cars) {
      startCarAnimation(car.path, car.eta)
    }
    garage.simulationCars = []
  }
}, { deep: true })

onUnmounted(() => {
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId)
  }
})

watch(() => garage.currentFloor, async (floorId) => {
  try {
    const res = await api.getHeatmap(floorId)
    heatmapData.value = res.data
  } catch (e) {
    heatmapData.value = []
  }
}, { immediate: true })
</script>

<style scoped>
.floor-plan-container {
  flex: 1;
  background: #0d1117;
  border-radius: 8px;
  border: 1px solid #0f3460;
  overflow: hidden;
  min-height: 400px;
}

.floor-plan {
  width: 100%;
  height: 100%;
}

.spot {
  transition: fill 0.3s ease;
}

.path-animated {
  animation: dash 2s linear infinite;
}

.ped-path {
  animation: dash-ped 1.5s linear infinite;
}

.car-icon {
  transition: transform 0.05s linear;
}

.pulse-ring {
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes dash {
  to {
    stroke-dashoffset: -20;
  }
}

@keyframes dash-ped {
  to {
    stroke-dashoffset: -16;
  }
}

@keyframes pulse {
  0% { r: 2; opacity: 1; }
  100% { r: 5; opacity: 0; }
}
</style>

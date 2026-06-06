<template>
  <div class="floor-selector">
    <button
      v-for="floor in garage.floors"
      :key="floor.id"
      :class="{ active: garage.currentFloor === floor.id }"
      @click="garage.switchFloor(floor.id)"
    >
      {{ floor.name }}
    </button>
  </div>
</template>

<script setup>
import { useGarageStore } from '../stores/garage'
const garage = useGarageStore()
</script>

<style scoped>
.floor-selector {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.floor-selector button {
  padding: 8px 24px;
  background: #1a1a2e;
  border: 1px solid #0f3460;
  color: #aaa;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.floor-selector button.active {
  background: #0f3460;
  color: #00d4ff;
  border-color: #00d4ff;
}

.floor-selector button:hover:not(.active) {
  border-color: #555;
  color: #ddd;
}
</style>

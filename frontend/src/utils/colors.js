export const STATUS_COLORS = {
  free: { fill: '#2d6a4f', stroke: '#52b788' },
  occupied: { fill: '#9d0208', stroke: '#ff6b6b' },
  reserved: { fill: '#e09f3e', stroke: '#ffd43b' },
}

export function spotColor(status) {
  return STATUS_COLORS[status]?.fill || '#333'
}

export function spotStroke(status) {
  return STATUS_COLORS[status]?.stroke || '#555'
}

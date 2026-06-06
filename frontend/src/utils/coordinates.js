export function worldToScreen(x, y, viewBox, svgRect) {
  const scaleX = svgRect.width / viewBox.width
  const scaleY = svgRect.height / viewBox.height
  return {
    x: x * scaleX,
    y: y * scaleY,
  }
}

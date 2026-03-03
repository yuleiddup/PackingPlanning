<template>
  <div
    class="panel-splitter"
    :class="{ 'dragging': isDragging }"
    @mousedown="handleMouseDown"
    @dblclick="handleDoubleClick"
  >
    <div class="splitter-handle">
      <div class="splitter-line"></div>
      <div class="splitter-grip">
        <span></span>
        <span></span>
        <span></span>
      </div>
      <div class="splitter-line"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  minLeftWidth: {
    type: Number,
    default: 300 // Minimum width for left panel in pixels
  },
  minRightWidth: {
    type: Number,
    default: 400 // Minimum width for right panel in pixels
  },
  defaultLeftWidth: {
    type: Number,
    default: 40 // Default left panel width in percentage
  },
  storageKey: {
    type: String,
    default: 'panel-splitter-position'
  }
})

const emit = defineEmits(['resize', 'reset'])

// State
const isDragging = ref(false)
const startX = ref(0)
const startLeftWidth = ref(0)

// Load saved position from localStorage
const loadSavedPosition = () => {
  try {
    const saved = localStorage.getItem(props.storageKey)
    if (saved) {
      const position = parseFloat(saved)
      if (!isNaN(position) && position > 0 && position < 100) {
        return position
      }
    }
  } catch (error) {
    console.warn('Failed to load splitter position:', error)
  }
  return props.defaultLeftWidth
}

// Save position to localStorage
const savePosition = (position) => {
  try {
    localStorage.setItem(props.storageKey, position.toString())
  } catch (error) {
    console.warn('Failed to save splitter position:', error)
  }
}

// Mouse event handlers
const handleMouseDown = (event) => {
  event.preventDefault()
  isDragging.value = true
  startX.value = event.clientX

  // Get current left panel width
  const container = event.target.closest('.editor-content')
  if (container) {
    const leftPanel = container.querySelector('.materials-panel')
    if (leftPanel) {
      startLeftWidth.value = leftPanel.offsetWidth
    }
  }

  // Add global event listeners
  document.addEventListener('mousemove', handleMouseMove)
  document.addEventListener('mouseup', handleMouseUp)

  // Prevent text selection during drag
  document.body.style.userSelect = 'none'
  document.body.style.cursor = 'col-resize'
}

const handleMouseMove = (event) => {
  if (!isDragging.value) return

  const container = event.target.closest('.editor-content') ||
                    document.querySelector('.editor-content')
  if (!container) return

  const containerRect = container.getBoundingClientRect()
  const containerWidth = containerRect.width

  // Calculate new left panel width
  const deltaX = event.clientX - startX.value
  const newLeftWidth = startLeftWidth.value + deltaX

  // Calculate percentage
  const percentage = (newLeftWidth / containerWidth) * 100

  // Apply constraints
  const minLeftPercent = (props.minLeftWidth / containerWidth) * 100
  const maxLeftPercent = ((containerWidth - props.minRightWidth) / containerWidth) * 100

  const clampedPercentage = Math.max(
    minLeftPercent,
    Math.min(maxLeftPercent, percentage)
  )

  // Emit resize event
  emit('resize', clampedPercentage)
}

const handleMouseUp = () => {
  if (!isDragging.value) return

  isDragging.value = false

  // Remove global event listeners
  document.removeEventListener('mousemove', handleMouseMove)
  document.removeEventListener('mouseup', handleMouseUp)

  // Restore cursor and text selection
  document.body.style.userSelect = ''
  document.body.style.cursor = ''

  // Save position
  const container = document.querySelector('.editor-content')
  if (container) {
    const leftPanel = container.querySelector('.materials-panel')
    if (leftPanel) {
      const percentage = (leftPanel.offsetWidth / container.offsetWidth) * 100
      savePosition(percentage)
    }
  }
}

const handleDoubleClick = () => {
  // Reset to default position
  emit('resize', props.defaultLeftWidth)
  savePosition(props.defaultLeftWidth)
  emit('reset')
}

// Cleanup
onUnmounted(() => {
  document.removeEventListener('mousemove', handleMouseMove)
  document.removeEventListener('mouseup', handleMouseUp)
  document.body.style.userSelect = ''
  document.body.style.cursor = ''
})

// Initialize with saved position on mount
onMounted(() => {
  const savedPosition = loadSavedPosition()
  emit('resize', savedPosition)
})
</script>

<style scoped>
.panel-splitter {
  width: 8px;
  cursor: col-resize;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  border-left: 1px solid #dcdfe6;
  border-right: 1px solid #dcdfe6;
  transition: background-color 0.2s ease;
  flex-shrink: 0;
  position: relative;
  z-index: 10;
}

.panel-splitter:hover {
  background: #e4e7ed;
}

.panel-splitter.dragging {
  background: #409eff;
  border-color: #409eff;
}

.splitter-handle {
  display: flex;
  align-items: center;
  height: 100%;
  opacity: 0.6;
  transition: opacity 0.2s ease;
}

.panel-splitter:hover .splitter-handle {
  opacity: 1;
}

.splitter-line {
  width: 1px;
  height: 40px;
  background: #909399;
}

.splitter-grip {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 0 2px;
}

.splitter-grip span {
  width: 2px;
  height: 2px;
  background: #909399;
  border-radius: 50%;
}

.panel-splitter.dragging .splitter-line,
.panel-splitter.dragging .splitter-grip span {
  background: white;
}

/* Accessibility */
.panel-splitter:focus {
  outline: 2px solid #409eff;
  outline-offset: -2px;
}

/* Tooltip hint */
.panel-splitter::after {
  content: '双击重置';
  position: absolute;
  bottom: -24px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.75);
  color: white;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 11px;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
}

.panel-splitter:hover::after {
  opacity: 1;
}
</style>

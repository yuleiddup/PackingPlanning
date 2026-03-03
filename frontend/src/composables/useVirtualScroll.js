/**
 * Virtual Scrolling Composable
 *
 * Implements windowing algorithm to render only visible items in large lists.
 * Significantly improves performance when displaying 500+ items.
 *
 * @example
 * const {
 *   visibleItems,
 *   containerStyle,
 *   contentStyle,
 *   handleScroll
 * } = useVirtualScroll(items, {
 *   itemHeight: 50,
 *   bufferSize: 5
 * })
 */

import { ref, computed, onMounted, onUnmounted } from 'vue'

export function useVirtualScroll(items, options = {}) {
  const {
    itemHeight = 50,        // Height of each item in pixels
    containerHeight = 600,  // Height of scrollable container
    bufferSize = 5,         // Number of extra items to render above/below viewport
    overscan = 3            // Additional items to render for smooth scrolling
  } = options

  // Reactive state
  const scrollTop = ref(0)
  const containerRef = ref(null)

  // Calculate visible range
  const visibleRange = computed(() => {
    const start = Math.floor(scrollTop.value / itemHeight)
    const visibleCount = Math.ceil(containerHeight / itemHeight)

    // Add buffer and overscan for smooth scrolling
    const startIndex = Math.max(0, start - bufferSize - overscan)
    const endIndex = Math.min(
      items.value?.length || 0,
      start + visibleCount + bufferSize + overscan
    )

    return { startIndex, endIndex, visibleCount }
  })

  // Get visible items slice
  const visibleItems = computed(() => {
    if (!items.value) return []
    const { startIndex, endIndex } = visibleRange.value
    return items.value.slice(startIndex, endIndex).map((item, index) => ({
      ...item,
      _virtualIndex: startIndex + index,
      _absoluteIndex: startIndex + index
    }))
  })

  // Calculate total content height
  const totalHeight = computed(() => {
    return (items.value?.length || 0) * itemHeight
  })

  // Container style (fixed height with overflow)
  const containerStyle = computed(() => ({
    height: `${containerHeight}px`,
    overflow: 'auto',
    position: 'relative'
  }))

  // Content wrapper style (total height for scroll bar)
  const contentStyle = computed(() => ({
    height: `${totalHeight.value}px`,
    position: 'relative'
  }))

  // Visible content offset style
  const offsetStyle = computed(() => {
    const { startIndex } = visibleRange.value
    return {
      transform: `translateY(${startIndex * itemHeight}px)`,
      position: 'absolute',
      top: 0,
      left: 0,
      right: 0
    }
  })

  // Handle scroll event
  const handleScroll = (event) => {
    scrollTop.value = event.target.scrollTop
  }

  // Scroll to specific index
  const scrollToIndex = (index) => {
    if (containerRef.value) {
      const targetScrollTop = index * itemHeight
      containerRef.value.scrollTop = targetScrollTop
      scrollTop.value = targetScrollTop
    }
  }

  // Scroll to top
  const scrollToTop = () => {
    scrollToIndex(0)
  }

  // Get item at index
  const getItemByIndex = (index) => {
    return items.value?.[index]
  }

  // Performance optimization: throttle scroll events
  let scrollTimeout = null
  const throttledHandleScroll = (event) => {
    if (scrollTimeout) return

    scrollTimeout = setTimeout(() => {
      handleScroll(event)
      scrollTimeout = null
    }, 16) // ~60fps
  }

  // Cleanup on unmount
  onUnmounted(() => {
    if (scrollTimeout) {
      clearTimeout(scrollTimeout)
    }
  })

  return {
    // Reactive data
    visibleItems,
    scrollTop,
    visibleRange,
    totalHeight,
    containerRef,

    // Styles
    containerStyle,
    contentStyle,
    offsetStyle,

    // Methods
    handleScroll: throttledHandleScroll,
    scrollToIndex,
    scrollToTop,
    getItemByIndex
  }
}

/**
 * Virtual Scroll Hook for Tables
 * Specialized version for table rendering with fixed header support
 */
export function useVirtualScrollTable(items, options = {}) {
  const baseVirtualScroll = useVirtualScroll(items, {
    ...options,
    itemHeight: options.rowHeight || 48 // Default table row height
  })

  // Table-specific wrapper style
  const tableWrapperStyle = computed(() => ({
    ...baseVirtualScroll.containerStyle.value,
    overflow: 'auto'
  }))

  // Table body style
  const tableBodyStyle = computed(() => ({
    position: 'relative',
    height: `${baseVirtualScroll.totalHeight.value}px`
  }))

  return {
    ...baseVirtualScroll,
    tableWrapperStyle,
    tableBodyStyle
  }
}

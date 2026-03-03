/**
 * Debounce utility for optimizing API calls
 *
 * Usage:
 *   const debouncedSearch = debounce((query) => {
 *     // API call here
 *   }, 300)
 *
 * @param {Function} func - Function to debounce
 * @param {Number} delay - Delay in milliseconds (default 300ms)
 * @returns {Function} Debounced function with cancel method
 */
export function debounce(func, delay = 300) {
  let timeoutId = null

  const debounced = function(...args) {
    // Clear previous timeout
    if (timeoutId) {
      clearTimeout(timeoutId)
    }

    // Set new timeout
    timeoutId = setTimeout(() => {
      func.apply(this, args)
      timeoutId = null
    }, delay)
  }

  // Add cancel method to clear pending invocation
  debounced.cancel = function() {
    if (timeoutId) {
      clearTimeout(timeoutId)
      timeoutId = null
    }
  }

  return debounced
}

/**
 * Throttle utility for rate-limiting function calls
 *
 * @param {Function} func - Function to throttle
 * @param {Number} limit - Minimum time between calls in milliseconds
 * @returns {Function} Throttled function
 */
export function throttle(func, limit = 300) {
  let inThrottle = false

  return function(...args) {
    if (!inThrottle) {
      func.apply(this, args)
      inThrottle = true
      setTimeout(() => {
        inThrottle = false
      }, limit)
    }
  }
}

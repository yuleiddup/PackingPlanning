/**
 * Debounced Search Composable
 *
 * Implements search with configurable debouncing to reduce API calls
 * and improve performance for real-time search operations.
 *
 * @example
 * const { searchQuery, searchResults, isSearching, search, clearSearch } = useDebouncedSearch(
 *   async (query) => await api.searchMaterials(query),
 *   { delay: 300 }
 * )
 */

import { ref, watch, onUnmounted } from 'vue'

export function useDebouncedSearch(searchFunction, options = {}) {
  const {
    delay = 300,           // Debounce delay in milliseconds
    minLength = 0,         // Minimum query length to trigger search
    maxWait = 1000,        // Maximum wait time before forcing execution
    immediate = false      // Execute immediately on mount
  } = options

  // Reactive state
  const searchQuery = ref('')
  const searchResults = ref([])
  const isSearching = ref(false)
  const error = ref(null)

  // Internal state
  let debounceTimeout = null
  let maxWaitTimeout = null
  let lastExecutionTime = 0
  let abortController = null

  // Execute search
  const executeSearch = async (query) => {
    // Cancel previous request if still pending
    if (abortController) {
      abortController.abort()
    }

    // Reset state
    error.value = null
    isSearching.value = true
    abortController = new AbortController()

    try {
      const result = await searchFunction(query, abortController.signal)
      searchResults.value = result || []
      lastExecutionTime = Date.now()
    } catch (err) {
      // Don't set error if request was aborted
      if (err.name !== 'AbortError') {
        error.value = err.message || 'Search failed'
        searchResults.value = []
      }
    } finally {
      isSearching.value = false
      abortController = null
    }
  }

  // Debounced search handler
  const debouncedSearch = (query) => {
    // Clear existing timeouts
    if (debounceTimeout) {
      clearTimeout(debounceTimeout)
    }
    if (maxWaitTimeout) {
      clearTimeout(maxWaitTimeout)
    }

    // Check minimum length requirement
    if (query.length < minLength) {
      searchResults.value = []
      return
    }

    // Calculate time since last execution
    const timeSinceLastExecution = Date.now() - lastExecutionTime

    // Force execution if maxWait exceeded
    if (timeSinceLastExecution >= maxWait) {
      executeSearch(query)
      return
    }

    // Set up debounce timeout
    debounceTimeout = setTimeout(() => {
      executeSearch(query)
      debounceTimeout = null
    }, delay)

    // Set up max wait timeout
    const remainingMaxWait = maxWait - timeSinceLastExecution
    maxWaitTimeout = setTimeout(() => {
      if (debounceTimeout) {
        clearTimeout(debounceTimeout)
        executeSearch(query)
      }
      maxWaitTimeout = null
    }, remainingMaxWait)
  }

  // Search method
  const search = (query) => {
    searchQuery.value = query
  }

  // Clear search
  const clearSearch = () => {
    searchQuery.value = ''
    searchResults.value = []
    error.value = null

    if (debounceTimeout) {
      clearTimeout(debounceTimeout)
      debounceTimeout = null
    }
    if (maxWaitTimeout) {
      clearTimeout(maxWaitTimeout)
      maxWaitTimeout = null
    }
    if (abortController) {
      abortController.abort()
      abortController = null
    }
  }

  // Watch search query and trigger debounced search
  watch(searchQuery, (newQuery) => {
    if (newQuery === '') {
      clearSearch()
    } else {
      debouncedSearch(newQuery)
    }
  })

  // Execute immediate search if configured
  if (immediate && searchQuery.value) {
    executeSearch(searchQuery.value)
  }

  // Cleanup on unmount
  onUnmounted(() => {
    clearSearch()
  })

  return {
    searchQuery,
    searchResults,
    isSearching,
    error,
    search,
    clearSearch,
    executeSearch
  }
}

/**
 * Debounced Input Composable
 * Simpler version for debouncing any input value
 */
export function useDebouncedInput(initialValue = '', delay = 300) {
  const inputValue = ref(initialValue)
  const debouncedValue = ref(initialValue)
  let timeout = null

  watch(inputValue, (newValue) => {
    if (timeout) {
      clearTimeout(timeout)
    }

    timeout = setTimeout(() => {
      debouncedValue.value = newValue
      timeout = null
    }, delay)
  })

  onUnmounted(() => {
    if (timeout) {
      clearTimeout(timeout)
    }
  })

  return {
    inputValue,
    debouncedValue
  }
}

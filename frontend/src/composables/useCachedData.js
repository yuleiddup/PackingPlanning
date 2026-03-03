/**
 * Frontend Data Caching Composable
 *
 * Implements LRU cache with smart invalidation for frequently accessed data.
 * Reduces unnecessary API calls and improves perceived performance.
 *
 * @example
 * const { getCachedData, invalidateCache, clearCache } = useCachedData()
 *
 * const materials = await getCachedData(
 *   `materials-${planId}`,
 *   () => api.getMaterials(planId),
 *   { ttl: 600000 } // 10 minutes
 * )
 */

import { ref, onUnmounted } from 'vue'

// LRU Cache implementation
class LRUCache {
  constructor(maxSize = 50) {
    this.maxSize = maxSize
    this.cache = new Map()
  }

  get(key) {
    if (!this.cache.has(key)) {
      return null
    }

    // Move to end (most recently used)
    const value = this.cache.get(key)
    this.cache.delete(key)
    this.cache.set(key, value)
    return value
  }

  set(key, value) {
    // Remove if exists (to update position)
    if (this.cache.has(key)) {
      this.cache.delete(key)
    }

    // Remove oldest if at capacity
    if (this.cache.size >= this.maxSize) {
      const oldestKey = this.cache.keys().next().value
      this.cache.delete(oldestKey)
    }

    this.cache.set(key, value)
  }

  has(key) {
    return this.cache.has(key)
  }

  delete(key) {
    return this.cache.delete(key)
  }

  clear() {
    this.cache.clear()
  }

  get size() {
    return this.cache.size
  }
}

// Global cache instance
const globalCache = new LRUCache(50)

// Cache statistics
const cacheStats = ref({
  hits: 0,
  misses: 0,
  invalidations: 0
})

export function useCachedData() {
  /**
   * Get data from cache or fetch if not cached
   * @param {string} key - Cache key
   * @param {Function} fetcher - Function to fetch data if not cached
   * @param {Object} options - Cache options
   * @returns {Promise} Cached or fetched data
   */
  const getCachedData = async (key, fetcher, options = {}) => {
    const {
      ttl = 600000,        // Default TTL: 10 minutes
      force = false,       // Force refresh
      staleWhileRevalidate = false  // Return stale data while fetching fresh
    } = options

    // Check cache
    const cached = globalCache.get(key)
    const now = Date.now()

    // Return cached data if valid and not forcing refresh
    if (cached && !force) {
      const age = now - cached.timestamp

      if (age < ttl) {
        cacheStats.value.hits++
        return cached.data
      }

      // Stale data handling
      if (staleWhileRevalidate) {
        // Return stale data immediately
        cacheStats.value.hits++

        // Fetch fresh data in background
        fetcher().then(freshData => {
          globalCache.set(key, {
            data: freshData,
            timestamp: Date.now()
          })
        }).catch(err => {
          console.error('Background refresh failed:', err)
        })

        return cached.data
      }
    }

    // Cache miss - fetch fresh data
    cacheStats.value.misses++

    try {
      const data = await fetcher()

      // Store in cache
      globalCache.set(key, {
        data,
        timestamp: now
      })

      return data
    } catch (error) {
      // If fetch fails and we have stale data, return it
      if (cached && cached.data) {
        console.warn('Fetch failed, returning stale data:', error)
        return cached.data
      }
      throw error
    }
  }

  /**
   * Invalidate specific cache key
   * @param {string|RegExp} pattern - Key or pattern to invalidate
   */
  const invalidateCache = (pattern) => {
    cacheStats.value.invalidations++

    if (typeof pattern === 'string') {
      // Exact key match
      globalCache.delete(pattern)
    } else if (pattern instanceof RegExp) {
      // Pattern matching
      const keysToDelete = []
      for (const key of globalCache.cache.keys()) {
        if (pattern.test(key)) {
          keysToDelete.push(key)
        }
      }
      keysToDelete.forEach(key => globalCache.delete(key))
    }
  }

  /**
   * Clear all cache
   */
  const clearCache = () => {
    globalCache.clear()
    cacheStats.value.invalidations++
  }

  /**
   * Get cache statistics
   */
  const getCacheStats = () => {
    const { hits, misses } = cacheStats.value
    const total = hits + misses
    const hitRate = total > 0 ? (hits / total * 100).toFixed(2) : 0

    return {
      ...cacheStats.value,
      size: globalCache.size,
      hitRate: `${hitRate}%`
    }
  }

  /**
   * Preload data into cache
   */
  const preloadCache = (key, data, ttl = 600000) => {
    globalCache.set(key, {
      data,
      timestamp: Date.now()
    })
  }

  /**
   * Check if key exists in cache and is valid
   */
  const isCached = (key, ttl = 600000) => {
    const cached = globalCache.get(key)
    if (!cached) return false

    const age = Date.now() - cached.timestamp
    return age < ttl
  }

  return {
    getCachedData,
    invalidateCache,
    clearCache,
    getCacheStats,
    preloadCache,
    isCached,
    cacheStats
  }
}

/**
 * Cache key builders for common patterns
 */
export const CacheKeys = {
  materials: (planId) => `materials-${planId}`,
  containers: (planId) => `containers-${planId}`,
  containerTree: (planId) => `container-tree-${planId}`,
  assignments: (planId) => `assignments-${planId}`,
  searchResults: (query) => `search-${query}`,
  planDetails: (planId) => `plan-${planId}`
}

/**
 * Default TTL values (in milliseconds)
 */
export const CacheTTL = {
  SHORT: 2 * 60 * 1000,      // 2 minutes
  MEDIUM: 5 * 60 * 1000,     // 5 minutes
  LONG: 10 * 60 * 1000,      // 10 minutes
  VERY_LONG: 30 * 60 * 1000  // 30 minutes
}

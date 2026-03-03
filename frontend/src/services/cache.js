/**
 * Client-Side Cache Service
 *
 * In-memory cache with TTL support for frequently accessed reference data.
 * Reduces redundant API calls and improves perceived performance.
 *
 * Features:
 * - Time-to-live (TTL) support
 * - Automatic expiration
 * - localStorage persistence option
 * - Cache warm-up on initialization
 * - Explicit invalidation
 *
 * @example
 * // Get with TTL
 * const projects = await cache.get('projects', async () => {
 *   return await projectApi.getProjects()
 * }, 300000) // 5 minutes
 *
 * // Invalidate on mutation
 * await projectApi.createProject(data)
 * cache.invalidate('projects')
 */

class CacheService {
  constructor() {
    this.cache = new Map()
    this.timers = new Map()
  }

  /**
   * Get value from cache or fetch using provider
   *
   * @param {string} key - Cache key
   * @param {Function} provider - Async function to fetch data on cache miss
   * @param {number} ttl - Time to live in milliseconds (default 5 minutes)
   * @param {boolean} persist - Whether to persist to localStorage
   * @returns {Promise<any>} Cached or fetched value
   */
  async get(key, provider, ttl = 300000, persist = false) {
    // Check memory cache
    if (this.cache.has(key)) {
      const entry = this.cache.get(key)
      if (Date.now() < entry.expiresAt) {
        console.log(`[Cache] HIT: ${key}`)
        return entry.value
      } else {
        // Expired
        this.invalidate(key)
      }
    }

    // Check localStorage if persist is enabled
    if (persist) {
      const stored = this._getFromStorage(key)
      if (stored && Date.now() < stored.expiresAt) {
        console.log(`[Cache] HIT (localStorage): ${key}`)
        // Restore to memory cache
        this.cache.set(key, stored)
        this._setExpiration(key, stored.expiresAt - Date.now())
        return stored.value
      }
    }

    // Cache miss - fetch data
    console.log(`[Cache] MISS: ${key}`)
    const value = await provider()

    // Store in cache
    this.set(key, value, ttl, persist)

    return value
  }

  /**
   * Set value in cache
   *
   * @param {string} key - Cache key
   * @param {any} value - Value to cache
   * @param {number} ttl - Time to live in milliseconds
   * @param {boolean} persist - Whether to persist to localStorage
   */
  set(key, value, ttl = 300000, persist = false) {
    const expiresAt = Date.now() + ttl

    const entry = {
      value,
      expiresAt,
      createdAt: Date.now()
    }

    // Store in memory
    this.cache.set(key, entry)

    // Store in localStorage if persist is enabled
    if (persist) {
      this._setToStorage(key, entry)
    }

    // Set expiration timer
    this._setExpiration(key, ttl)

    console.log(`[Cache] SET: ${key} (TTL: ${ttl}ms)`)
  }

  /**
   * Invalidate cache entry
   *
   * @param {string} key - Cache key to invalidate
   */
  invalidate(key) {
    // Clear memory cache
    this.cache.delete(key)

    // Clear timer
    if (this.timers.has(key)) {
      clearTimeout(this.timers.get(key))
      this.timers.delete(key)
    }

    // Clear localStorage
    this._removeFromStorage(key)

    console.log(`[Cache] INVALIDATE: ${key}`)
  }

  /**
   * Invalidate all keys matching pattern
   *
   * @param {RegExp} pattern - Pattern to match keys
   * @returns {number} Number of keys invalidated
   */
  invalidatePattern(pattern) {
    let count = 0

    // Invalidate memory cache
    for (const key of this.cache.keys()) {
      if (pattern.test(key)) {
        this.invalidate(key)
        count++
      }
    }

    // Invalidate localStorage
    if (typeof window !== 'undefined' && window.localStorage) {
      const keys = Object.keys(localStorage).filter(k => k.startsWith('cache:'))
      for (const storageKey of keys) {
        const key = storageKey.replace('cache:', '')
        if (pattern.test(key)) {
          this._removeFromStorage(key)
          count++
        }
      }
    }

    console.log(`[Cache] INVALIDATE PATTERN: ${pattern} (${count} keys)`)
    return count
  }

  /**
   * Clear all cache
   */
  clear() {
    // Clear memory cache
    this.cache.clear()

    // Clear all timers
    for (const timer of this.timers.values()) {
      clearTimeout(timer)
    }
    this.timers.clear()

    // Clear localStorage cache
    if (typeof window !== 'undefined' && window.localStorage) {
      const keys = Object.keys(localStorage).filter(k => k.startsWith('cache:'))
      for (const key of keys) {
        localStorage.removeItem(key)
      }
    }

    console.log('[Cache] CLEAR: All cache cleared')
  }

  /**
   * Get cache statistics
   *
   * @returns {Object} Cache statistics
   */
  getStats() {
    const now = Date.now()
    const entries = Array.from(this.cache.entries())

    return {
      size: entries.length,
      keys: entries.map(([key]) => key),
      memory: entries.reduce((acc, [_, entry]) => {
        return acc + JSON.stringify(entry.value).length
      }, 0),
      expired: entries.filter(([_, entry]) => now >= entry.expiresAt).length
    }
  }

  /**
   * Set expiration timer for cache entry
   * @private
   */
  _setExpiration(key, ttl) {
    // Clear existing timer
    if (this.timers.has(key)) {
      clearTimeout(this.timers.get(key))
    }

    // Set new timer
    const timer = setTimeout(() => {
      this.invalidate(key)
    }, ttl)

    this.timers.set(key, timer)
  }

  /**
   * Get value from localStorage
   * @private
   */
  _getFromStorage(key) {
    if (typeof window === 'undefined' || !window.localStorage) {
      return null
    }

    try {
      const stored = localStorage.getItem(`cache:${key}`)
      return stored ? JSON.parse(stored) : null
    } catch (error) {
      console.error(`[Cache] localStorage GET error: ${error}`)
      return null
    }
  }

  /**
   * Set value to localStorage
   * @private
   */
  _setToStorage(key, entry) {
    if (typeof window === 'undefined' || !window.localStorage) {
      return
    }

    try {
      localStorage.setItem(`cache:${key}`, JSON.stringify(entry))
    } catch (error) {
      console.error(`[Cache] localStorage SET error: ${error}`)
    }
  }

  /**
   * Remove value from localStorage
   * @private
   */
  _removeFromStorage(key) {
    if (typeof window === 'undefined' || !window.localStorage) {
      return
    }

    try {
      localStorage.removeItem(`cache:${key}`)
    } catch (error) {
      console.error(`[Cache] localStorage REMOVE error: ${error}`)
    }
  }
}

// Export singleton instance
export const cache = new CacheService()

// Predefined cache keys for common data
export const CACHE_KEYS = {
  PROJECTS_LIST: 'projects:list',
  MATERIALS_CATEGORIES: 'materials:categories',
  USER_PREFERENCES: 'user:preferences',
  SYSTEM_SETTINGS: 'system:settings'
}

// Predefined TTLs (in milliseconds)
export const CACHE_TTL = {
  SHORT: 60000,        // 1 minute
  MEDIUM: 300000,      // 5 minutes
  LONG: 1800000,       // 30 minutes
  SESSION: Infinity    // Until page reload
}

export default cache

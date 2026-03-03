# Performance Optimization Design

## Context

The packing plan management system suffers from significant performance issues when handling large datasets. Analysis reveals multiple bottlenecks:

**Database Level:**
- N+1 query patterns causing 2 queries per plan in list view (50 plans = 100+ queries)
- Missing indexes on foreign keys causing full table scans
- Inefficient count queries using subqueries

**Backend Level:**
- No caching of frequently accessed reference data
- Large JSON responses without compression
- Suboptimal SQLAlchemy relationship loading

**Frontend Level:**
- Loading 1000-10000 items without pagination
- No virtual scrolling, causing DOM to render all items
- No debouncing on search inputs
- No client-side caching

**Impact:** List pages taking 5-10+ seconds with 100+ items, causing poor user experience.

## Goals

### Performance Targets
- **Query Count**: < 5 queries per page load (currently 50-200)
- **Response Time**: < 1 second for 100 items (currently 5-10s)
- **Frontend Rendering**: Support 1000+ items without freezing (currently freezes at 200+)
- **Network Transfer**: 60-80% reduction via compression

### Non-Goals
- Rewriting existing business logic
- Changing database schema (adding columns/tables)
- Implementing full-text search
- Adding real-time updates (WebSocket)

## Technical Decisions

### Decision 1: Use CTE for Batch Aggregation

**Problem:** N+1 queries for container/material counts in plan list.

**Solution:** Use Common Table Expression (CTE) to calculate all counts in single query.

```sql
WITH plan_counts AS (
  SELECT
    pp.id,
    COUNT(DISTINCT c.id) as container_count,
    COUNT(DISTINCT ma.material_id) as material_count
  FROM packing_plans pp
  LEFT JOIN containers c ON c.plan_id = pp.id
  LEFT JOIN material_assignments ma ON ma.plan_id = pp.id
  GROUP BY pp.id
)
SELECT pp.*, pc.container_count, pc.material_count
FROM packing_plans pp
JOIN plan_counts pc ON pc.id = pp.id
WHERE pp.status != 'archived'
LIMIT 50 OFFSET 0
```

**Alternatives Considered:**
- **Denormalized count columns**: Requires schema change, adds maintenance complexity
- **Separate batch query**: Still 2 queries total, but avoids N+1
- **Application-level aggregation**: Load all data and count in Python (memory intensive)

**Trade-offs:**
- ✅ Single query for all data
- ✅ No schema changes
- ⚠️ More complex SQL (maintainability concern)
- ⚠️ Requires SQLAlchemy raw SQL or carefully crafted ORM query

### Decision 2: Redis for Caching Reference Data

**Problem:** Projects, categories, and other reference data queried repeatedly.

**Solution:** Redis cache with 5-minute TTL and explicit invalidation.

**Alternatives Considered:**
- **In-memory Python cache**: Lost on server restart, no shared cache across workers
- **Database query cache**: MySQL query cache deprecated in 8.0
- **Memcached**: Redis provides more features (TTL, atomic operations)

**Trade-offs:**
- ✅ Fast (< 1ms access time)
- ✅ Shared across application instances
- ✅ Automatic expiration with TTL
- ⚠️ Additional dependency (Redis server required)
- ⚠️ Cache invalidation complexity
- ⚠️ Must handle Redis unavailability gracefully

**Fallback Strategy:** If Redis unavailable, fetch from database directly.

### Decision 3: Virtual Scrolling for Large Lists

**Problem:** Rendering 1000+ DOM elements freezes browser.

**Solution:** Implement virtual scrolling rendering only visible rows (20-30 items).

**Alternatives Considered:**
- **Traditional pagination**: Works but requires clicks to see more data
- **Infinite scroll**: Better UX than pagination but still renders all loaded items
- **Server-side rendering**: Doesn't solve client-side rendering bottleneck

**Trade-offs:**
- ✅ Consistent performance regardless of list size
- ✅ Smooth scrolling at 60fps
- ✅ Better UX than pagination
- ⚠️ Complex implementation
- ⚠️ Requires careful handling of dynamic row heights
- ⚠️ May need library (vue-virtual-scroller or custom implementation)

**Implementation Approach:** Custom composable for maximum control.

### Decision 4: Database Indexes on Foreign Keys

**Problem:** Foreign key joins causing full table scans.

**Solution:** Add indexes on all foreign key columns.

**Indexes to Add:**
```sql
CREATE INDEX idx_materials_project_id ON materials(project_id);
CREATE INDEX idx_containers_plan_id ON containers(plan_id);
CREATE INDEX idx_assignments_plan_id ON material_assignments(plan_id);
CREATE INDEX idx_assignments_container_id ON material_assignments(container_id);
CREATE INDEX idx_assignments_material_id ON material_assignments(material_id);
CREATE INDEX idx_plans_project_id ON packing_plans(project_id);
CREATE INDEX idx_plans_status ON packing_plans(status);
CREATE INDEX idx_containers_plan_code ON containers(plan_id, container_code);
```

**Trade-offs:**
- ✅ Dramatic query performance improvement (10-100x faster)
- ✅ Standard database optimization practice
- ✅ No application code changes
- ⚠️ Increased storage (5-10% of table size)
- ⚠️ Slightly slower writes (negligible for this workload)

### Decision 5: Gzip Response Compression

**Problem:** Large JSON responses (100KB-1MB) slow over network.

**Solution:** Gzip compression for responses > 1KB.

**Compression Results (Expected):**
- JSON data typically compresses 70-80%
- 500KB response → 100KB compressed
- Compression overhead: 10-50ms

**Trade-offs:**
- ✅ Significant bandwidth reduction
- ✅ Faster transfer over network
- ✅ Built-in browser support
- ⚠️ CPU overhead on server (minimal for modern servers)
- ⚠️ Slightly increased server load

### Decision 6: Debounce Search Inputs

**Problem:** Each keystroke triggers API request, causing request storm.

**Solution:** 300ms debounce on search, 500ms on filters.

**Trade-offs:**
- ✅ Reduces API calls by 80-90%
- ✅ Reduces backend load
- ✅ Better user experience (fewer loading flickers)
- ⚠️ Slight delay in seeing results (300ms acceptable)

## Architecture

### Data Flow - Before Optimization

```
[Frontend] --request 100 plans--> [Backend]
                                   |
                                   +--query plans (1 query)
                                   +--for each plan:
                                      +--count containers (100 queries)
                                      +--count materials (100 queries)
                                   |
[Frontend] <--5-10 seconds later-- [201 total queries, 500KB response]
```

### Data Flow - After Optimization

```
[Frontend] --request 50 plans--> [Backend]
  ^                               |
  |                               +--check Redis cache
  |                               +--if miss: query with CTE (1 query)
  |                               +--compress response
  |                               |
[Cache] <--store 5min--          [< 1 second, 3 queries, 100KB compressed]
```

## Migration Plan

### Phase 1: Quick Wins (Week 1)
1. Add database indexes (1 hour, immediate 10x improvement)
2. Reduce frontend limits (30 min, immediate improvement)
3. Add response compression (2 hours)

### Phase 2: Backend Optimization (Week 2)
1. Refactor plan list query with CTE (1 day)
2. Add Redis caching infrastructure (1 day)
3. Optimize other list queries (1 day)

### Phase 3: Frontend Optimization (Week 3)
1. Implement virtual scrolling (2 days)
2. Add debouncing (1 day)
3. Implement client-side caching (1 day)

### Phase 4: Testing & Monitoring (Week 4)
1. Performance benchmarking
2. Load testing
3. Monitoring setup

### Rollback Plan
- Indexes: Can be dropped if issues occur (unlikely)
- Caching: Feature flag to disable if Redis issues
- Virtual scroll: Progressive rollout, can revert to pagination
- Query changes: Keep old implementation commented for quick rollback

## Risks and Mitigations

### Risk: Redis Dependency
**Impact:** High - Application won't start if Redis required
**Mitigation:** Implement graceful fallback to database queries
**Detection:** Health check endpoint for Redis

### Risk: Cache Invalidation Bugs
**Impact:** Medium - Users see stale data
**Mitigation:** Conservative TTLs (5 minutes), explicit invalidation, cache version keys
**Detection:** Add cache hit/miss logging

### Risk: Virtual Scroll Complexity
**Impact:** Medium - Bugs in scroll behavior
**Mitigation:** Start with simple implementation, extensive testing
**Detection:** Automated E2E tests for scroll scenarios

### Risk: Index Maintenance Overhead
**Impact:** Low - Indexes slow down writes slightly
**Mitigation:** Monitor write performance, can drop indexes if needed
**Detection:** Query performance logging

## Monitoring

### Metrics to Track
- **Query execution time**: Average, P95, P99
- **Query count per endpoint**: Track reduction from baseline
- **Cache hit rate**: Target > 80% for reference data
- **Frontend rendering time**: Time to interactive
- **Network transfer sizes**: Before/after compression
- **Redis memory usage**: Monitor cache size

### Logging
- Log slow queries (> 100ms)
- Log cache misses for optimization
- Log API response times
- Log frontend performance marks

## Open Questions

1. **Should we implement read replicas for further scaling?**
   - Not needed yet, indexes should provide sufficient performance
   - Revisit if load exceeds single DB capacity

2. **Should we use ElasticSearch for advanced search?**
   - Not in this phase, database search with indexes should suffice
   - Consider if full-text search requirements emerge

3. **Should we implement GraphQL for flexible queries?**
   - No, REST API sufficient for current needs
   - Adds complexity without clear benefit for this use case

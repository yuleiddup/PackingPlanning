# Optimize Data Loading Performance

## Why

The system experiences significant performance degradation when loading large datasets, particularly:
1. **N+1 Query Problem**: Packing plan list loads each plan's container and material counts individually (2 queries per plan)
2. **Large Limit Fetches**: Frontend requests up to 10,000 materials and 1,000 plans without pagination
3. **Missing Database Indexes**: No indexes on frequently queried foreign keys
4. **No Query Result Caching**: Repeated identical queries for reference data
5. **Eager Loading Issues**: Missing optimized relationship loading strategies
6. **Frontend Performance**: No virtual scrolling for large lists, causing DOM rendering issues

These issues cause:
- List pages taking 5-10+ seconds to load with 100+ items
- High database load from redundant queries
- Poor user experience with frozen UI during data loading
- Scalability concerns as data grows

## What Changes

### Backend Optimizations
- **Eliminate N+1 Queries**: Use batch queries and CTEs for aggregate calculations
- **Add Database Indexes**: Index foreign keys and commonly filtered columns
- **Implement Query Caching**: Cache reference data (projects, categories) with Redis
- **Optimize Eager Loading**: Use selectinload/joinedload strategically
- **Add Response Compression**: Enable gzip compression for large JSON responses
- **Limit Query Optimization**: Add query hints and optimize count queries

### Frontend Optimizations
- **Implement Virtual Scrolling**: Use virtual scroll for tables with 50+ items
- **Add Request Debouncing**: Debounce search/filter inputs
- **Implement Progressive Loading**: Load data in chunks with loading indicators
- **Add Client-Side Caching**: Cache frequently accessed reference data
- **Optimize Re-renders**: Memoize expensive computations
- **Reduce Large Limit Requests**: Use reasonable default limits with pagination

## Impact

### Affected Specs
- `data-optimization` - NEW: Performance optimization capability

### Affected Code

**Backend:**
- `backend/app/services/packing_plan_service.py` - Optimize list query with batch aggregation
- `backend/app/services/material_service.py` - Add query optimization
- `backend/app/core/cache.py` - NEW: Add Redis cache manager
- `backend/app/models/*.py` - Add database indexes
- `backend/app/main.py` - Add response compression middleware
- `backend/alembic/versions/*.py` - NEW: Migration for indexes

**Frontend:**
- `frontend/src/views/PackingPlans/index.vue` - Add virtual scrolling
- `frontend/src/views/Materials/index.vue` - Reduce limit from 10,000 to 100
- `frontend/src/views/PackingPlans/Compare.vue` - Reduce limit from 1,000 to 100
- `frontend/src/composables/useVirtualScroll.js` - NEW: Virtual scroll composable
- `frontend/src/utils/debounce.js` - NEW: Debounce utility
- `frontend/src/services/api.js` - Add request caching

### Database Impact
- Add indexes on foreign keys: `materials.project_id`, `containers.plan_id`, `material_assignments.plan_id`, `material_assignments.container_id`
- Add composite indexes for common queries
- No schema changes to existing columns

### Performance Targets
- **List Loading**: < 1 second for 100 items (currently 5-10s)
- **Search/Filter**: < 500ms response time (currently 2-3s)
- **Initial Page Load**: < 2 seconds total (currently 8-12s)
- **Database Query Count**: < 5 queries per page load (currently 50-200)
- **Frontend Rendering**: Support 1000+ items without freezing (currently freezes at 200+)

# Design Document: Editor Performance and UX Optimization

## Architectural Overview

This optimization focuses on two main areas: **performance improvements** through virtual scrolling, caching, and backend query optimization, and **UI/UX enhancements** through responsive design and improved information architecture.

## Design Decisions

### 1. Virtual Scrolling Strategy

**Decision**: Use existing `useVirtualScroll` composable with windowing algorithm

**Rationale**:
- Already tested and working in the codebase
- Proven to handle 500+ items efficiently
- Maintains compatibility with Vue 3 reactivity system
- Supports dynamic item heights for hierarchical structures

**Trade-offs**:
- Drag-and-drop requires custom handlers (acceptable complexity)
- Screen reader support needs additional ARIA annotations
- Initial implementation effort vs long-term performance gains

**Implementation Pattern**:
```javascript
// Materials list with virtual scrolling
const { visibleItems, containerStyle, offsetStyle } = useVirtualScroll(
  materials,
  { itemHeight: 48, bufferSize: 10, overscan: 3 }
)
```

---

### 2. Backend Query Optimization

**Decision**: Implement eager loading with SQLAlchemy `selectinload()` and database indexes

**Rationale**:
- Eliminates N+1 query problem (current: 100+ queries, target: 3-5 queries)
- Minimal code changes required
- Significant performance improvement (estimated 70-80% reduction in query time)
- Maintains async/await pattern

**Query Pattern**:
```python
# Before: N+1 queries
materials = await db.execute(select(Material).where(Material.plan_id == plan_id))
for material in materials:
    assignments = await db.execute(select(Assignment).where(Assignment.material_id == material.id))

# After: Single query with eager loading
materials = await db.execute(
    select(Material)
    .options(selectinload(Material.assignments))
    .where(Material.plan_id == plan_id)
)
```

**Database Indexes**:
- `idx_materials_plan_id` on materials(plan_id)
- `idx_containers_plan_id` on containers(plan_id)
- `idx_assignments_material_id` on material_assignments(material_id)
- Composite indexes for common JOIN patterns

---

### 3. Frontend Caching Architecture

**Decision**: Implement LRU cache with smart invalidation strategy

**Cache Strategy**:
- **Material Lists**: 10-minute TTL, invalidate on create/update/delete
- **Container Trees**: 5-minute TTL, invalidate on structure changes
- **Search Results**: 2-minute TTL, invalidate on source data changes
- **User Preferences**: Session storage, no expiration

**Implementation**:
```javascript
// useCachedData composable
const cache = new Map() // LRU cache with max 50 entries

function getCachedData(key, fetcher, ttl = 600000) {
  const cached = cache.get(key)
  if (cached && Date.now() - cached.timestamp < ttl) {
    return cached.data
  }

  const data = await fetcher()
  cache.set(key, { data, timestamp: Date.now() })
  return data
}
```

---

### 4. Responsive Panel Layout

**Decision**: Use CSS Flexbox with draggable splitter

**Layout Architecture**:
```
┌─────────────────────────────────────────────┐
│  Editor Header (fixed height: 64px)         │
├──────────────────┬──┬───────────────────────┤
│                  │  │                       │
│  Materials Panel │ S│  Containers Panel     │
│  (flex: 2)       │ P│  (flex: 3)            │
│                  │ L│                       │
│  min: 300px      │ I│  min: 400px           │
│  max: 50vw       │ T│  max: calc(100vw-300px)│
│                  │  │                       │
└──────────────────┴──┴───────────────────────┘
```

**Benefits**:
- Adapts to screen size automatically
- User can customize to their workflow
- Persists preferences across sessions
- No JavaScript layout calculations needed

---

### 5. Material Card Design System

**Decision**: Progressive disclosure with compact/expanded states

**Information Architecture**:

**Compact State** (default, 48px height):
- Material code (primary, bold)
- Material name (truncated with ellipsis)
- Quantity badge
- Status indicator
- Expand icon

**Expanded State** (dynamic height):
- All compact state information
- Full material name (no truncation)
- Category and specifications
- Assigned containers list
- Notes and attachments
- Quick action buttons

**Visual Hierarchy**:
```
Primary:   Material Code (#303133, 14px, 600)
Secondary: Material Name (#606266, 12px, 400)
Tertiary:  Metadata      (#909399, 11px, 400)
```

---

### 6. Debouncing Strategy

**Decision**: 300ms debounce for search, 150ms for autocomplete

**Rationale**:
- 300ms: Optimal for typed search (balances responsiveness vs request volume)
- 150ms: Faster feedback for autocomplete suggestions
- Cancel pending requests on new input
- Show loading indicator after 100ms delay

**Implementation**:
```javascript
// useDebouncedSearch composable
const debouncedSearch = useDebounceFn(
  async (query) => {
    loading.value = true
    try {
      results.value = await searchAPI(query)
    } finally {
      loading.value = false
    }
  },
  300,
  { maxWait: 1000 } // Force execution after 1s max
)
```

---

## Component Architecture

### Component Hierarchy

```
PlanEditorRefactored.vue (orchestrator)
├── EditorHeader.vue (existing, no changes)
├── StatusAlerts.vue (existing, no changes)
├── MaterialsPanel.vue (new)
│   ├── MaterialSearch.vue (new)
│   ├── MaterialList.vue (refactored with virtual scroll)
│   │   └── MaterialCard.vue (new, compact design)
│   └── ViewModeToggle.vue (new)
├── PanelSplitter.vue (new, draggable)
└── ContainersPanel.vue (new)
    ├── ContainerSearch.vue (new)
    └── ContainerTree.vue (refactored with virtual scroll)
        └── ContainerNode.vue (existing, minor changes)
```

### Component Responsibilities

**MaterialsPanel**: Container for material list, search, and controls
- Manages material list state
- Handles search and filtering
- Coordinates with ContainersPanel for assignments

**MaterialCard**: Single material display unit
- Compact view with essential information
- Expand/collapse functionality
- Drag source for material assignments

**PanelSplitter**: Resizable divider between panels
- Drag to resize panels
- Double-click to reset
- Persist sizes to localStorage

**ContainersPanel**: Container tree display and management
- Hierarchical container tree
- Drop target for material assignments
- Context menu for container operations

---

## Data Flow Architecture

### State Management

**Local Component State** (via Vue refs):
- UI state (expanded items, selected items)
- View preferences (list/grid mode, panel sizes)
- Transient search state

**Composable State** (shared logic):
- `usePlanEditor`: Plan data and operations
- `useMaterialsList`: Materials with virtual scrolling
- `useContainerTree`: Container hierarchy
- `useCachedData`: Caching layer
- `useDebouncedSearch`: Search with debouncing

**No Global Store**: Pinia not needed for this feature (keeps it simple)

### Event Flow

```
User Action → Component → Composable → API Call → Cache Update → UI Update
                                                         ↓
                                                   Invalidation
```

**Example: Material Assignment**:
1. User drags material to container
2. MaterialCard emits `drag-start` event
3. ContainerNode receives `drop` event
4. Calls `assignMaterialToContainer()` in composable
5. API request to backend
6. On success:
   - Update local state optimistically
   - Invalidate material and container caches
   - Show success toast
7. On error:
   - Revert optimistic update
   - Show error message
   - Log error for debugging

---

## Performance Considerations

### Critical Rendering Path

**Target**: First Contentful Paint < 1.5s, Time to Interactive < 2.5s

**Optimization Strategies**:
1. Code splitting: Lazy load heavy components
2. Tree shaking: Remove unused Element Plus components
3. Asset optimization: Compress images, inline critical CSS
4. Preloading: Prefetch likely user actions
5. Service worker: Cache static assets (future enhancement)

### Memory Management

**Target**: < 200MB total memory usage with 1000+ items

**Strategies**:
- Virtual scrolling limits DOM nodes (500 items → 20-30 DOM nodes)
- LRU cache with max 50 entries
- Cleanup listeners on component unmount
- Debounce/throttle to prevent excessive re-renders
- Use `Object.freeze()` for immutable data

### Network Optimization

**Target**: < 3 database queries per page load

**Strategies**:
- Batch requests where possible
- Use HTTP/2 multiplexing
- Implement request caching (fetch cache)
- Add request deduplication
- Optimize payload size (only necessary fields)

---

## Browser Compatibility

**Target Browsers**:
- Chrome/Edge: Latest 2 versions
- Firefox: Latest 2 versions
- Safari: Latest 2 versions

**Polyfills Required**:
- None (Vue 3 and modern JS already polyfilled by Vite)

**Progressive Enhancement**:
- Virtual scrolling: Fallback to regular scrolling (auto-detected)
- Drag-and-drop: Keyboard alternative (arrow keys + Enter)
- CSS Grid: Flexbox fallback (automatically handled)

---

## Security Considerations

### XSS Prevention
- All user input sanitized on backend
- Vue template escaping by default
- CSP headers configured

### CSRF Protection
- JWT tokens in HTTP-only cookies
- CSRF tokens for state-changing operations

### SQL Injection Prevention
- SQLAlchemy ORM with parameterized queries
- No raw SQL in optimization changes

---

## Accessibility (WCAG 2.1 AA)

### Requirements

**Keyboard Navigation**:
- All interactive elements accessible via Tab
- Arrow keys for list navigation
- Enter/Space for activation
- Escape for dismissing modals/menus

**Screen Reader Support**:
- Proper ARIA labels and roles
- Live regions for dynamic content announcements
- Alt text for all images
- Semantic HTML structure

**Visual**:
- 4.5:1 minimum contrast ratio
- Focus indicators (2px solid #409EFF)
- No information conveyed by color alone
- Resizable text up to 200% without loss of functionality

**Implementation Checklist**:
- [ ] ARIA labels on all interactive elements
- [ ] ARIA live regions for notifications
- [ ] Keyboard shortcuts documented
- [ ] Focus management in modals
- [ ] Skip navigation links
- [ ] Color contrast validation

---

## Monitoring and Observability

### Performance Metrics

**Client-Side**:
```javascript
// Performance marks
performance.mark('editor-load-start')
performance.mark('editor-load-end')
performance.measure('editor-load', 'editor-load-start', 'editor-load-end')

// Custom metrics
const metrics = {
  pageLoad: performance.timing.loadEventEnd - performance.timing.navigationStart,
  searchLatency: searchEndTime - searchStartTime,
  contextMenuLatency: menuOpenTime - menuRequestTime,
  assignmentLatency: assignmentEndTime - assignmentStartTime
}
```

**Server-Side**:
- Query execution time logging
- Cache hit/miss ratio
- API endpoint latency
- Error rate by operation type

### Error Tracking

**Frontend**:
- Global error handler in Vue app
- Console error logging
- Optional: Sentry integration

**Backend**:
- Structured logging with loguru
- Error context preservation
- Performance slow query logging

---

## Rollback Strategy

### Feature Flags

Implement feature flags for incremental rollout:
- `ENABLE_VIRTUAL_SCROLLING`
- `ENABLE_QUERY_OPTIMIZATION`
- `ENABLE_NEW_UI_DESIGN`

### Rollback Plan

**Frontend**:
1. Revert to previous build (keep last 3 versions)
2. Toggle feature flags off
3. Clear user localStorage cache
4. Notify users of temporary reversion

**Backend**:
1. Database migrations are reversible (down migrations)
2. API versioning allows gradual migration
3. Cache invalidation on rollback
4. Feature flags disable new code paths

### Monitoring Triggers

Automatic rollback if:
- Error rate > 5% within 1 hour
- p95 latency > 2x baseline
- Memory usage > 500MB
- User complaints > 10 within 1 hour

---

## Future Enhancements

### Phase 4 (Future):
1. Offline support with IndexedDB
2. Collaborative editing with WebSockets
3. Advanced analytics dashboard
4. Mobile app with React Native
5. PDF export with custom templates
6. AI-powered material suggestions
7. Batch operations for bulk assignments
8. Undo/redo with command pattern

### Technical Debt Addressed

- Refactored PlanEditor.vue into smaller components
- Eliminated N+1 query patterns
- Implemented proper error boundaries
- Added comprehensive TypeScript types (optional Phase 4)
- Documented component APIs

---

## References

- [Vue 3 Performance Best Practices](https://vuejs.org/guide/best-practices/performance.html)
- [Web Vitals](https://web.dev/vitals/)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [SQLAlchemy Performance](https://docs.sqlalchemy.org/en/14/orm/queryguide/api.html#sqlalchemy.orm.selectinload)
- [Virtual Scrolling Techniques](https://github.com/tangbc/vue-virtual-scroll-list)

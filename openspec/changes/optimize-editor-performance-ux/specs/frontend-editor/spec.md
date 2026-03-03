## ADDED Requirements

### Requirement: Virtual Scrolling for Materials List

The materials list SHALL implement virtual scrolling to render only visible items and maintain smooth scrolling performance with large datasets.

#### Scenario: Loading large material list
- **Given** a packing plan with 1000+ materials
- **When** the user opens the plan editor
- **Then** the system SHALL render only the visible items (approximately 20-30 DOM nodes)
- **And** the initial render time SHALL be less than 500ms
- **And** scrolling SHALL maintain 60fps performance

#### Scenario: Rapid scrolling through materials
- **Given** a materials list with 500+ items rendered with virtual scrolling
- **When** the user rapidly scrolls through the list
- **Then** the system SHALL update visible items within 16ms per frame
- **And** no frame drops SHALL occur during scrolling
- **And** scroll lag SHALL be less than 50ms

#### Scenario: Dynamic item heights
- **Given** materials with varying content lengths (compact vs. expanded)
- **When** the user expands a material to view details
- **Then** the virtual scroll container SHALL recalculate item positions
- **And** maintain scroll position stability without jumping
- **And** update visible items within 100ms

---

### Requirement: Virtual Scrolling for Containers Tree

The containers tree SHALL implement virtual scrolling optimized for hierarchical structures with expand/collapse functionality.

#### Scenario: Loading container hierarchy
- **Given** a packing plan with 300+ containers in nested structure
- **When** the user opens the plan editor
- **Then** the system SHALL render only visible tree nodes
- **And** initial render time SHALL be less than 500ms
- **And** memory usage SHALL not exceed 200MB

#### Scenario: Expanding nested containers
- **Given** a collapsed container node with 50+ child nodes
- **When** the user expands the parent container
- **Then** the system SHALL recalculate virtual scroll boundaries within 100ms
- **And** render newly visible child nodes smoothly
- **And** maintain parent node visibility without scroll jumping

#### Scenario: Drag-and-drop with virtual scrolling
- **Given** materials being dragged to containers in virtualized list
- **When** the user drags a material near list boundaries
- **Then** the system SHALL auto-scroll the container list
- **And** maintain drag preview visibility
- **And** correctly identify drop targets in virtual items

---

### Requirement: Request Debouncing for Search Operations

Search inputs and real-time filter operations SHALL implement request debouncing to reduce unnecessary API calls and improve responsiveness.

#### Scenario: User typing in search box
- **Given** the material search input with 300ms debounce configured
- **When** the user types "ABC123" character by character
- **Then** the system SHALL delay API calls until typing stops
- **And** execute only one search request 300ms after last keystroke
- **And** cancel any pending requests from previous keystrokes

#### Scenario: Rapid search input changes
- **Given** a user quickly changing search terms multiple times
- **When** the user types "ABC", deletes it, types "XYZ"
- **Then** the system SHALL cancel the "ABC" search request
- **And** execute only the final "XYZ" search after 300ms
- **And** display loading state only if search takes longer than 100ms

#### Scenario: Search with autocomplete
- **Given** autocomplete suggestions enabled with 150ms debounce
- **When** the user types partial material codes
- **Then** the system SHALL show autocomplete suggestions within 150ms of last keystroke
- **And** limit autocomplete requests to maximum 1 per 150ms window
- **And** display up to 10 suggestions without pagination

---

### Requirement: Backend Query Optimization with Eager Loading

Backend APIs SHALL use SQLAlchemy eager loading to eliminate N+1 query patterns and reduce database round trips.

#### Scenario: Loading plan with materials and assignments
- **Given** a packing plan with 100 materials and 500 assignments
- **When** the system loads plan details via API
- **Then** the backend SHALL execute no more than 5 database queries total
- **And** use `selectinload()` for material assignments relationship
- **And** return complete data in less than 200ms

#### Scenario: Fetching container hierarchy with materials
- **Given** a container tree with 200 containers and nested relationships
- **When** the API fetches the complete container hierarchy
- **Then** the system SHALL use eager loading for parent-child relationships
- **And** load all assigned materials in single query per level
- **And** complete the request within 300ms

#### Scenario: N+1 query detection in logs
- **Given** query logging enabled in development mode
- **When** any API endpoint loads related data
- **Then** the logs SHALL not show repeated queries for same table
- **And** relationship loading SHALL use JOIN or IN queries
- **And** query count SHALL not exceed O(log n) complexity

---

### Requirement: Database Indexing for Performance

Database tables SHALL have indexes on frequently queried columns to improve query performance.

#### Scenario: Material search by plan and category
- **Given** indexes on materials(plan_id, category, material_code)
- **When** searching materials filtered by plan and category
- **Then** query execution time SHALL be less than 50ms for 10,000+ rows
- **And** EXPLAIN plan SHALL show index usage
- **And** no full table scans SHALL occur

#### Scenario: Container lookup by code
- **Given** composite index on containers(plan_id, container_code)
- **When** API looks up containers by code within a plan
- **Then** lookup time SHALL be less than 10ms
- **And** index seek operation SHALL be used instead of scan
- **And** support case-insensitive searches efficiently

#### Scenario: Assignment queries with relationships
- **Given** indexes on material_assignments(plan_id, material_id, container_id)
- **When** querying assignments with JOIN to materials and containers
- **Then** query optimizer SHALL use covering indexes
- **And** execution time SHALL remain under 100ms for 50,000+ assignments
- **And** foreign key lookups SHALL use index seeks

---

### Requirement: Frontend Data Caching Strategy

The frontend SHALL implement an LRU cache with smart invalidation to reduce redundant API requests and improve perceived performance.

#### Scenario: Navigating back to cached plan
- **Given** a plan loaded 5 minutes ago with 10-minute TTL cache
- **When** the user navigates back to the same plan
- **Then** the system SHALL load data instantly from cache
- **And** display cached data within 50ms
- **And** optionally refresh data in background if stale

#### Scenario: Cache invalidation on mutation
- **Given** cached material list for plan ID 123
- **When** the user creates, updates, or deletes a material
- **Then** the system SHALL invalidate cache entries for plan 123
- **And** subsequent requests SHALL fetch fresh data
- **And** related caches (assignments, containers) SHALL also invalidate

#### Scenario: LRU cache eviction
- **Given** cache configured with max 50 entries
- **When** cache reaches capacity and new entry is added
- **Then** the system SHALL evict least recently used entry
- **And** maintain cache hit rate above 70%
- **And** log cache statistics (hits, misses, evictions)

#### Scenario: Cache strategy per data type
- **Given** different TTL values for different data types
- **When** caching material lists, container trees, and search results
- **Then** material lists SHALL have 10-minute TTL
- **And** container trees SHALL have 5-minute TTL
- **And** search results SHALL have 2-minute TTL
- **And** user preferences SHALL use session storage with no expiration

---

### Requirement: Async Context Menu Handler

Context menu operations SHALL be asynchronous and non-blocking to maintain UI responsiveness.

#### Scenario: Right-click on container
- **Given** a user right-clicks on a container node
- **When** the context menu is requested
- **Then** the menu SHALL appear within 50ms
- **And** menu items SHALL load asynchronously if needed
- **And** UI thread SHALL not block during menu generation

#### Scenario: Dynamic menu items based on state
- **Given** context menu items depend on container state (empty, partial, full)
- **When** generating menu dynamically
- **Then** the system SHALL use `requestIdleCallback` for non-urgent items
- **And** critical menu items (cut, copy, paste) SHALL appear immediately
- **And** advanced items SHALL load within 100ms

#### Scenario: Menu interaction during async operations
- **Given** a context menu with async actions (delete, move, duplicate)
- **When** the user selects an action
- **Then** the menu SHALL close immediately
- **And** display loading indicator for the operation
- **And** allow other UI interactions while operation processes

---

## Performance Targets

### Requirement: Response Time Targets
- Right-click context menu: **< 50ms** (from ~200-300ms current)
- Search results display: **< 100ms** (from ~500ms+ current)
- Material assignment operation: **< 150ms** (from ~400-600ms current)
- Initial page load: **< 2s** for plans with 500+ materials
- Scroll lag: **< 50ms** with 60fps maintained

### Requirement: Resource Usage Targets
- Memory usage: **< 200MB** for large datasets (1000+ items)
- DOM node count: **< 100 nodes** rendered at any time (with virtual scrolling)
- Database queries: **< 5 queries** per page load (down from N+1 pattern)
- API response time: **< 200ms** p95 latency
- Cache hit rate: **> 70%** for frequently accessed data

### Requirement: Scalability Targets
- Support **1000+ materials** without performance degradation
- Support **500+ containers** with nested hierarchy up to 5 levels
- Support **10,000+ assignments** with sub-second query times
- Maintain performance with **100+ concurrent users**

---

## Testing Requirements

### Performance Testing Scenarios

#### Scenario: Load testing with large datasets
- **Given** test data with 1000 materials, 500 containers, 10000 assignments
- **When** running performance benchmark suite
- **Then** all response time targets SHALL be met
- **And** memory usage SHALL remain under targets
- **And** no memory leaks SHALL be detected over 1-hour test

#### Scenario: Stress testing user interactions
- **Given** automated test suite simulating rapid user interactions
- **When** executing 1000 search operations, 500 drag-drops, 200 context menus
- **Then** system SHALL maintain responsiveness throughout
- **And** no errors or crashes SHALL occur
- **And** performance SHALL not degrade over time

#### Scenario: Network throttling tests
- **Given** simulated slow 3G network conditions
- **When** loading plan editor with caching enabled
- **Then** cached data SHALL load instantly
- **And** fresh data requests SHALL complete within 3s
- **And** UI SHALL remain interactive during loading

---

## Monitoring and Observability

### Requirement: Performance Metrics Collection

The system SHALL collect and report performance metrics for monitoring and analysis.

#### Scenario: Client-side performance tracking
- **Given** performance marks configured for key operations
- **When** user performs editor operations
- **Then** system SHALL measure and log operation duration
- **And** report metrics: page load, search latency, context menu latency, assignment latency
- **And** aggregate metrics per session and send to analytics

#### Scenario: Server-side query monitoring
- **Given** database query logging enabled
- **When** APIs execute database operations
- **Then** system SHALL log query execution time
- **And** track cache hit/miss ratios
- **And** alert when queries exceed performance thresholds
- **And** provide query optimization recommendations

---

## Rollback Strategy

### Requirement: Feature Flag Control

Performance optimizations SHALL be controllable via feature flags for safe rollout and rollback.

#### Scenario: Gradual rollout with feature flags
- **Given** feature flags for `ENABLE_VIRTUAL_SCROLLING`, `ENABLE_QUERY_OPTIMIZATION`
- **When** deploying to production incrementally
- **Then** system SHALL enable features for percentage of users
- **And** monitor error rates and performance metrics
- **And** allow instant rollback by toggling flags

#### Scenario: Automatic rollback on errors
- **Given** monitoring thresholds configured (error rate > 5%, p95 latency > 2x baseline)
- **When** thresholds are exceeded
- **Then** system SHALL automatically disable problematic features
- **And** alert operations team
- **And** revert to previous stable version

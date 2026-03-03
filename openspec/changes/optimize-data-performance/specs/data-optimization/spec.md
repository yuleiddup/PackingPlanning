## ADDED Requirements

### Requirement: Batch Query Optimization

The system SHALL optimize database queries to eliminate N+1 query patterns and reduce total query count.

#### Scenario: Packing plan list with counts

- **WHEN** user requests packing plan list
- **THEN** system calculates container and material counts using single batch query with CTEs
- **AND** total query count is ≤ 3 (1 for plans, 1 for counts, 1 for total)
- **AND** response time is < 1 second for 100 plans

#### Scenario: Material list with project info

- **WHEN** user requests material list with project information
- **THEN** system uses joinedload to fetch project data in single query
- **AND** no additional queries executed per material item
- **AND** response time is < 500ms for 100 materials

### Requirement: Database Index Optimization

The system SHALL add indexes on frequently queried columns to improve query performance.

#### Scenario: Foreign key index usage

- **WHEN** querying materials by project_id
- **THEN** database uses index on materials.project_id
- **AND** query execution time is < 50ms
- **AND** no full table scan occurs

#### Scenario: Composite index usage

- **WHEN** filtering containers by plan_id and container_code
- **THEN** database uses composite index
- **AND** query execution time is < 30ms

### Requirement: Query Result Caching

The system SHALL implement Redis-based caching for frequently accessed reference data.

#### Scenario: Project list caching

- **WHEN** user requests project list
- **AND** data exists in cache with TTL > 0
- **THEN** system returns cached data without database query
- **AND** response time is < 100ms
- **AND** cache TTL is 300 seconds (5 minutes)

#### Scenario: Cache invalidation

- **WHEN** project is created, updated, or deleted
- **THEN** system invalidates relevant cache entries
- **AND** next request fetches fresh data from database
- **AND** cache is repopulated with new data

### Requirement: Response Compression

The system SHALL compress large JSON responses to reduce network transfer time.

#### Scenario: Gzip compression for large responses

- **WHEN** API response size exceeds 1KB
- **AND** client supports gzip encoding
- **THEN** system applies gzip compression
- **AND** response size is reduced by 60-80%
- **AND** compression overhead is < 50ms

### Requirement: Optimized Eager Loading

The system SHALL use appropriate SQLAlchemy loading strategies for relationships.

#### Scenario: Selective relationship loading

- **WHEN** loading packing plans for list view
- **THEN** system uses selectinload for project relationship
- **AND** does not load containers or material_assignments
- **AND** minimizes memory usage and query complexity

#### Scenario: Detail view relationship loading

- **WHEN** loading single packing plan detail
- **THEN** system uses selectinload for containers and assignments
- **AND** uses joinedload for nested relationships (material, project)
- **AND** total queries ≤ 5

### Requirement: Frontend Virtual Scrolling

The system SHALL implement virtual scrolling for lists exceeding 50 items.

#### Scenario: Large plan list rendering

- **WHEN** plan list contains 500+ items
- **THEN** frontend renders only visible rows (approximately 20-30)
- **AND** DOM element count remains < 100
- **AND** scroll performance is 60fps
- **AND** new rows render within 16ms (1 frame)

#### Scenario: Search result virtual scrolling

- **WHEN** user searches materials with 1000+ results
- **THEN** virtual scroll maintains performance
- **AND** search highlighting works correctly
- **AND** scroll position persists during updates

### Requirement: Request Debouncing

The system SHALL debounce user input to reduce unnecessary API requests.

#### Scenario: Search input debouncing

- **WHEN** user types in search field
- **THEN** API request is delayed until 300ms after last keystroke
- **AND** only final search term is sent to backend
- **AND** previous pending requests are cancelled

#### Scenario: Filter change debouncing

- **WHEN** user changes multiple filters rapidly
- **THEN** system waits 500ms before applying filters
- **AND** combines all filter changes into single request

### Requirement: Progressive Data Loading

The system SHALL load data progressively to improve perceived performance.

#### Scenario: Chunked data loading

- **WHEN** loading large dataset (100+ items)
- **THEN** system loads first 20 items immediately
- **AND** loads remaining items in background chunks of 20
- **AND** displays loading indicator for pending chunks
- **AND** user can interact with loaded items immediately

### Requirement: Client-Side Caching

The system SHALL cache frequently accessed reference data on frontend.

#### Scenario: Project list caching

- **WHEN** user accesses project selector multiple times
- **THEN** frontend uses cached project list
- **AND** cache expires after 5 minutes
- **AND** cache invalidates on data modification

#### Scenario: Category list caching

- **WHEN** material categories are requested
- **THEN** frontend caches categories for session
- **AND** reduces API calls by 90%

### Requirement: Pagination Limits

The system SHALL enforce reasonable pagination limits to prevent performance degradation.

#### Scenario: Maximum page size enforcement

- **WHEN** API receives limit parameter > 200
- **THEN** system caps limit at 200
- **AND** returns warning in response headers
- **AND** suggests using pagination for larger datasets

#### Scenario: Default pagination

- **WHEN** API request omits limit parameter
- **THEN** system uses default limit of 50
- **AND** provides pagination metadata (total, pages, current_page)

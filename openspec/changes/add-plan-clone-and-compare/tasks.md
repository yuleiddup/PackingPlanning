## Implementation Tasks

### 1. Backend - Packing Plan Clone API

- [x] 1.1 Create clone request schema in `backend/app/schemas/packing_plan.py`
  - Add `PackingPlanCloneRequest` with fields: source_plan_id, new_plan_name, target_project_id
  - Add `PackingPlanCloneResponse` with cloned plan details and statistics
- [x] 1.2 Implement clone service method in `backend/app/services/packing_plan_service.py`
  - Add `clone_packing_plan()` method with transaction handling
  - Implement container cloning logic preserving all properties
  - Implement material assignment cloning with relationship preservation
  - Add project-specific material creation logic
  - Add validation for unique plan_code and plan_name
  - Add permission checks
- [x] 1.3 Add clone endpoint in `backend/app/api/packing_plans.py`
  - Create POST `/api/packing-plans/{plan_id}/clone` endpoint
  - Add authentication and authorization
  - Add request validation
  - Add error handling with descriptive messages
- [ ] 1.4 Add audit logging for clone operations
  - Log clone operation details in operation_log table
  - Include source plan, target plan, user, timestamp, and statistics

### 2. Backend - Plan Comparison API

- [x] 2.1 Create comparison schemas in `backend/app/schemas/packing_plan.py`
  - Add `PlanComparisonRequest` with two plan_ids
  - Add `PlanComparisonResponse` with aligned materials and containers
  - Add `DifferenceItem` schema with type (added/removed/modified), old_value, new_value
- [x] 2.2 Implement comparison service in `backend/app/services/packing_plan_service.py`
  - Add `compare_packing_plans()` method
  - Implement material comparison algorithm with matching logic
  - Implement container comparison algorithm with matching logic
  - Calculate differences for each property
  - Return structured comparison data with difference indicators
- [x] 2.3 Add comparison endpoint in `backend/app/api/packing_plans.py`
  - Create GET `/api/packing-plans/compare?source_id={id}&target_id={id}` endpoint
  - Add authentication and authorization
  - Add validation that both plans exist
  - Add error handling
- [x] 2.4 Add update endpoints for comparison editing
  - Ensure existing PUT endpoints support updates during comparison
  - Add status validation to prevent editing published plans

### 3. Frontend - Clone Feature UI

- [x] 3.1 Create CloneDialog component
  - Create `frontend/src/views/PackingPlans/components/CloneDialog.vue`
  - Add form fields: new plan name, target project selector
  - Add validation for required fields
  - Add loading state during clone operation
  - Add success/error messaging
- [ ] 3.2 Add clone action to plan list
  - Update `frontend/src/views/PackingPlans/index.vue` or `IndexRefactored.vue`
  - Add "Clone" button to plan action menu
  - Integrate CloneDialog component
  - Handle clone success and refresh plan list
- [x] 3.3 Update packing plans service
  - Add `clonePlan(planId, cloneData)` method in `frontend/src/services/packing-plans.js`
  - Add proper error handling and response transformation

### 4. Frontend - Comparison Feature UI

- [x] 4.1 Create comparison route and main view
  - Create `frontend/src/views/PackingPlans/Compare.vue` main component
  - Add route in `frontend/src/router/index.js`: `/packing-plans/compare`
  - Add plan selection UI (two dropdowns or search inputs)
  - Add load comparison button
- [x] 4.2 Create comparison display components
  - Integrated into main Compare.vue component
  - Implemented side-by-side layout with aligned rows
- [x] 4.3 Implement difference highlighting
  - Add CSS classes for difference types: added (green), removed (red), modified (yellow)
  - Apply classes dynamically based on difference type
  - Highlight specific changed fields within modified rows
  - Add visual icons for difference types
- [ ] 4.4 Implement editing capability
  - Add inline editing for DRAFT plan materials and containers
  - Disable editing for PUBLISHED/ARCHIVED plans
  - Add save handlers calling existing update APIs
  - Refresh comparison after successful edits
- [x] 4.5 Add filtering and search
  - Add "Show only differences" toggle filter
  - Implement filter logic
  - Update display to show filtered results
- [ ] 4.6 Add comparison navigation
  - Add link from plan list to comparison view with pre-selected plans
  - Add button to open comparison from plan detail view
  - Add comparison action in plan table dropdown menu
- [x] 4.7 Update packing plans service
  - Add `comparePlans(sourcePlanId, targetPlanId)` method in `frontend/src/services/packing-plans.js`
  - Add proper error handling and response transformation

### 5. Testing and Validation

- [ ] 5.1 Test clone functionality
  - Test cloning within same project
  - Test cloning to different project with material creation
  - Test clone validation (unique names, existing project)
  - Test clone permissions
  - Test clone rollback on error
  - Test clone with large plans (1000+ materials)
- [ ] 5.2 Test comparison functionality
  - Test comparison display with various difference types
  - Test difference highlighting accuracy
  - Test editing during comparison
  - Test filtering and search
  - Test comparison with large plans
  - Test comparison performance (load time, update time)
- [ ] 5.3 Test integration scenarios
  - Test cloning and immediately comparing with source
  - Test editing in comparison and verifying changes
  - Test comparison after version upgrades
  - Test multi-user scenarios (concurrent edits)

### 6. Documentation

- [ ] 6.1 Update API documentation
  - Document clone endpoint in Swagger/OpenAPI
  - Document comparison endpoint in Swagger/OpenAPI
  - Add request/response examples
- [ ] 6.2 Update user documentation
  - Add clone feature to user guide
  - Add comparison feature to user guide with screenshots
  - Document difference color coding scheme
- [ ] 6.3 Update CLAUDE.md project overview
  - Add clone and comparison features to architecture overview
  - Document new endpoints and components

### 7. Code Review and Refinement

- [ ] 7.1 Backend code review
  - Review clone service implementation for correctness and efficiency
  - Review comparison algorithm for accuracy
  - Review error handling and validation
  - Review transaction management
- [ ] 7.2 Frontend code review
  - Review component structure and organization
  - Review UI/UX consistency with existing features
  - Review performance optimization (virtual scrolling, lazy loading)
  - Review accessibility compliance
- [ ] 7.3 Performance optimization
  - Optimize database queries for large plans
  - Add appropriate indexes if needed
  - Optimize frontend rendering for large comparison lists
  - Add caching where appropriate

## Implementation Notes

**Dependencies**:
- Tasks 3.x depend on tasks 1.x (backend clone API must exist)
- Tasks 4.x depend on tasks 2.x (backend comparison API must exist)
- Task 5.x depends on all implementation tasks being complete

**Parallelizable Work**:
- Tasks 1.x and 2.x can be developed in parallel (different features)
- Tasks 3.x and 4.x can be developed in parallel once backend is ready
- Documentation (6.x) can start once implementation is stable

**Risk Areas**:
- Large plan performance (1000+ items) - implement pagination/virtual scrolling
- Material matching algorithm in comparison - ensure robust matching logic
- Transaction atomicity in clone - thorough testing needed
- Edit conflicts during comparison - implement optimistic locking or conflict detection

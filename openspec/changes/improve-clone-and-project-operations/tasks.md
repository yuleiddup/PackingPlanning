# Implementation Tasks: Improve Clone Performance and Fix Project Operations

## Phase 1: Investigation and Analysis (2-3 hours)

### Task 1.1: Investigate current clone performance
- [ ] Run test clones with varying material counts (10, 50, 100, 500 materials)
- [ ] Measure execution time for each test
- [ ] Identify bottlenecks in current implementation
- [ ] Document baseline performance metrics

**Validation**: Performance report showing execution times and bottleneck analysis

### Task 1.2: Investigate project save failure
- [ ] Review backend `/projects/{id}` PUT endpoint implementation
- [ ] Check Pydantic schema for project updates
- [ ] Test project update with curl/Postman
- [ ] Identify root cause of save failure
- [ ] Document findings

**Validation**: Root cause identified and documented

## Phase 2: Backend Clone Optimization (4-6 hours)

### Task 2.1: Implement bulk material lookup
- [ ] Modify `clone_packing_plan()` to collect all source material IDs
- [ ] Replace per-material queries with single IN clause query
- [ ] Create `source_materials_map` dictionary for O(1) lookup
- [ ] Test material lookup with various plan sizes
- [ ] Verify all materials are found correctly

**File**: `backend/app/services/packing_plan_service.py` (around line 563-615)

**Validation**: Single query fetches all materials correctly

### Task 2.2: Implement bulk existing material check
- [ ] Collect all material codes from source materials
- [ ] Replace per-material existence checks with single IN clause query
- [ ] Create `existing_materials_map` by material_code
- [ ] Handle cases where materials exist vs don't exist
- [ ] Test with mix of existing and new materials

**Validation**: Single query checks all material codes

### Task 2.3: Implement bulk material creation
- [ ] Collect all materials that need to be created in a list
- [ ] Replace individual `db.add()` + `db.flush()` with `db.add_all()`
- [ ] Execute single flush operation for all materials
- [ ] Map newly created material IDs to material_mapping
- [ ] Test bulk insert with 100+ materials

**Validation**: All materials created in single bulk operation

### Task 2.4: Implement bulk assignment creation
- [ ] Prepare all MaterialAssignment objects in a list
- [ ] Use `db.add_all()` for bulk insert
- [ ] Execute single flush for all assignments
- [ ] Test with large number of assignments
- [ ] Verify all assignments created correctly

**Validation**: All assignments created in single bulk operation

### Task 2.5: Add performance logging
- [ ] Add execution time tracking (start/end timestamps)
- [ ] Log material counts (created vs reused)
- [ ] Log container and assignment counts
- [ ] Log query count for validation
- [ ] Format log output for easy analysis

**Validation**: Logs show detailed performance metrics

### Task 2.6: Test optimized clone performance
- [ ] Run clone tests with same test data as Task 1.1
- [ ] Measure new execution times
- [ ] Calculate performance improvement percentage
- [ ] Verify 60%+ improvement for large plans
- [ ] Document results

**Validation**: Performance improvement ≥60% for 100+ materials

## Phase 3: Frontend Timeout Configuration (1-2 hours)

### Task 3.1: Add per-request timeout for clone operations
- [ ] Modify `clonePlan()` in `packing-plans.js` to set timeout: 300000
- [ ] Test that clone requests use 5-minute timeout
- [ ] Verify other requests still use 10-second timeout
- [ ] Test with actual long-running clone

**File**: `frontend/src/services/packing-plans.js` (line 170-172)

**Validation**: Clone requests have 5-minute timeout, others have 10-second timeout

### Task 3.2: Update timeout error handling
- [ ] Modify axios response interceptor in `api.js`
- [ ] Skip timeout warning for `/clone` endpoints
- [ ] Show special message if clone actually times out after 5 minutes
- [ ] Test error handling for clone vs other operations

**File**: `frontend/src/services/api.js` (lines 66-70)

**Validation**: No timeout warnings for normal clone operations

## Phase 4: Clone Success Dialog Enhancement (2-3 hours)

### Task 4.1: Implement modal success dialog
- [ ] Replace `ElMessage.success()` with `ElMessageBox.alert()`
- [ ] Format dialog message with clone statistics
- [ ] Add confirm button text "确定"
- [ ] Set dialog type to 'success'
- [ ] Test dialog appearance and functionality

**File**: `frontend/src/views/PackingPlans/components/PackingPlans/CloneDialog.vue` (lines 159-170)

**Validation**: Modal dialog appears with all statistics

### Task 4.2: Add loading progress indicator
- [ ] Add `v-loading` directive to el-dialog
- [ ] Create `loadingText` ref for progress message
- [ ] Update loading text when operation starts
- [ ] Show "正在克隆方案，这可能需要几分钟..." message
- [ ] Test loading indicator during clone

**File**: `frontend/src/views/PackingPlans/components/PackingPlans/CloneDialog.vue`

**Validation**: Loading indicator shows during clone operation

### Task 4.3: Implement auto-refresh after success
- [ ] Wait for user to click "确定" on success dialog
- [ ] Emit success event after dialog closes
- [ ] Parent component receives event and calls `loadPlans()`
- [ ] Clear selected plans after refresh
- [ ] Test complete workflow

**File**: `frontend/src/views/PackingPlans/IndexRefactored.vue` (line 384-390)

**Validation**: Plan list refreshes automatically after dialog closes

## Phase 5: Project Save Fix (2-4 hours)

### Task 5.1: Fix frontend data serialization
- [ ] Import `toRaw` from Vue
- [ ] Convert `projectForm` to plain object before sending
- [ ] Update `saveProject()` function
- [ ] Add detailed console logging
- [ ] Test project update with logging

**File**: `frontend/src/views/Projects/index.vue` (line 128-145)

**Validation**: Request payload contains plain object, not Proxy

### Task 5.2: Enhance error handling
- [ ] Add detailed error logging (status, data, message)
- [ ] Extract validation errors from response
- [ ] Display field-specific errors to user
- [ ] Keep dialog open on validation errors
- [ ] Test with various error scenarios

**Validation**: Errors displayed clearly with helpful messages

### Task 5.3: Add success feedback
- [ ] Replace `alert()` with `ElMessage.success()`
- [ ] Ensure `loadProjects()` is called after save
- [ ] Close dialog only after successful save
- [ ] Test complete save workflow
- [ ] Verify list refreshes

**Validation**: Success message appears and list updates

### Task 5.4: Verify backend endpoint
- [ ] Review backend project update route handler
- [ ] Check Pydantic schema matches frontend data
- [ ] Test endpoint with curl/Postman
- [ ] Fix any backend validation issues
- [ ] Document API contract

**File**: `backend/app/api/projects.py`

**Validation**: Backend accepts and processes updates correctly

## Phase 6: Integration Testing (2-3 hours)

### Task 6.1: Test clone performance improvements
- [ ] Clone small plan (10 materials) - verify speed
- [ ] Clone medium plan (50 materials) - verify improvement
- [ ] Clone large plan (200 materials) - verify 60%+ improvement
- [ ] Verify no timeout warnings appear
- [ ] Verify success dialog shows correct statistics

**Validation**: All clone sizes work correctly with good performance

### Task 6.2: Test clone user experience
- [ ] Initiate clone and verify loading indicator
- [ ] Wait for completion and verify success dialog
- [ ] Check statistics in success dialog
- [ ] Click "确定" and verify list refreshes
- [ ] Verify new plan appears in list

**Validation**: Complete user workflow works smoothly

### Task 6.3: Test project save operations
- [ ] Create new project - verify save works
- [ ] Edit existing project - verify update works
- [ ] Test validation errors - verify error display
- [ ] Test duplicate code - verify error handling
- [ ] Verify list refreshes after save

**Validation**: All project operations work correctly

### Task 6.4: Test error scenarios
- [ ] Disconnect network during clone - verify error message
- [ ] Send invalid data for project - verify validation
- [ ] Test with very large plan (500+ materials)
- [ ] Test concurrent clone operations
- [ ] Verify transaction rollback on errors

**Validation**: All error scenarios handled gracefully

## Phase 7: Documentation and Deployment (1-2 hours)

### Task 7.1: Update API documentation
- [ ] Document clone performance improvements
- [ ] Document extended timeout for clone
- [ ] Update project update endpoint docs
- [ ] Add performance metrics to docs

**Validation**: Documentation complete and accurate

### Task 7.2: Deploy to staging
- [ ] Deploy backend changes
- [ ] Deploy frontend changes
- [ ] Run smoke tests
- [ ] Verify all features work
- [ ] Get user feedback

**Validation**: Staging deployment successful

### Task 7.3: Production deployment
- [ ] Deploy backend to production
- [ ] Deploy frontend to production
- [ ] Monitor error logs
- [ ] Monitor performance metrics
- [ ] Gather user feedback

**Validation**: Production deployment successful

## Dependencies

- Phase 2 (Backend) should complete before Phase 6 (Integration Testing)
- Phase 3, 4, 5 can run in parallel
- Phase 6 requires all previous phases complete
- Phase 7 requires Phase 6 complete

## Parallel Work Opportunities

- **Backend Developer**: Phase 2 (Clone Optimization)
- **Frontend Developer 1**: Phase 3 & 4 (Clone Timeout & Feedback)
- **Frontend Developer 2**: Phase 5 (Project Save Fix)

## Total Estimated Time

- Investigation: 2-3 hours
- Backend: 4-6 hours
- Frontend Clone: 3-5 hours
- Frontend Project: 2-4 hours
- Testing: 2-3 hours
- Deployment: 1-2 hours

**Total: 14-23 hours (2-3 days)**

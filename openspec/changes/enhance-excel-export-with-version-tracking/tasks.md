## Tasks

### Phase 1: Database Schema Enhancement (2-3 hours)

- [ ] **Task 1.1**: Add `published_at` field to PackingPlan model
  - File: `backend/app/models/packing_plan.py`
  - Add: `published_at = Column(DateTime, nullable=True)`
  - Verify: Model definition includes the new field

- [ ] **Task 1.2**: Create database migration script
  - File: `backend/alembic/versions/xxx_add_published_at_to_packing_plans.py`
  - Actions:
    - Create new migration with alembic revision command
    - Add `published_at` column to `packing_plans` table
    - Backfill existing published plans: `UPDATE packing_plans SET published_at = created_at WHERE status = 'published'`
    - Add index on `published_at` for query optimization
  - Verify: Migration script runs successfully, index created

- [ ] **Task 1.3**: Run database migration
  - Command: `alembic upgrade head`
  - Verify:
    - Column exists in database
    - Historical data properly backfilled
    - Index created successfully

### Phase 2: Publish Logic Enhancement (1-2 hours)

- [ ] **Task 2.1**: Update publish service to set `published_at`
  - File: `backend/app/services/packing_plan_service.py`
  - Modify: `publish_plan()` method
  - Logic: Set `published_at = datetime.now()` when transitioning DRAFT → PUBLISHED (only if `published_at` is NULL)
  - Verify: New plans get `published_at` set on first publish

- [ ] **Task 2.2**: Add tests for publish logic
  - File: `backend/tests/test_packing_plan_service.py`
  - Tests:
    - Verify `published_at` is set on first publish
    - Verify `published_at` doesn't change on subsequent status changes
    - Verify `published_at` is NULL for draft plans
  - Verify: All tests pass

### Phase 3: Excel Export Enhancement - SQL Queries (3-4 hours)

- [ ] **Task 3.1**: Enhance packing list export SQL query
  - File: `backend/app/services/excel_service.py`
  - Method: `export_packing_list()`
  - Changes:
    - Replace `pp.created_at` with `pp.published_at` in date formatting
    - Join with `draft_changes` table to get change history
    - Add `change_type`, `old_data`, `new_data` columns to SELECT
    - Handle NULL values properly (COALESCE for text fields)
  - Verify: Query returns correct change data

- [ ] **Task 3.2**: Enhance container list export SQL query
  - File: `backend/app/services/excel_service.py`
  - Method: `export_container_list()`
  - Changes:
    - Replace `pp.created_at` with `pp.published_at`
    - Join with `draft_changes` table for container changes
    - Add change tracking columns
    - Handle NULL values in all text fields
  - Verify: Query returns correct container change data

- [ ] **Task 3.3**: Add query optimization
  - Files: `backend/app/services/excel_service.py`
  - Actions:
    - Add appropriate JOINs with draft_changes table
    - Optimize WHERE clauses with proper indexes
    - Test query performance with large datasets (>1000 records)
  - Verify: Query execution time <500ms for typical datasets

### Phase 4: Excel Formatting Logic (4-5 hours)

- [ ] **Task 4.1**: Implement NaN/NULL handling
  - File: `backend/app/services/excel_service.py`
  - Methods: `export_packing_list()`, `export_container_list()`
  - Logic:
    - Replace pandas NaN with empty string: `df.fillna('', inplace=True)`
    - Handle NULL from database: `COALESCE(field, '')` in SQL
  - Verify: Exported Excel shows empty cells instead of "nan"

- [ ] **Task 4.2**: Implement version remark formatting
  - File: `backend/app/services/excel_service.py`
  - Logic:
    - Format: `[v{version}] {upgrade_remark} ({publish_date})`
    - Apply to all rows with changes
    - Use `ppv.upgrade_remark` from packing_plan_versions table
  - Verify: Remarks correctly show in Excel

- [ ] **Task 4.3**: Implement material movement formatting (strikethrough + new row)
  - File: `backend/app/services/excel_service.py`
  - Method: `export_packing_list()`
  - Logic:
    - Detect `ASSIGNMENT_MOVED` change type
    - Apply strikethrough to old container row: `Font(strike=True)`
    - Add new row for new container with same material
    - Add remark to both rows
  - Verify: Excel shows strikethrough and new row correctly

- [ ] **Task 4.4**: Implement quantity change highlighting (orange background)
  - File: `backend/app/services/excel_service.py`
  - Method: `export_packing_list()`
  - Logic:
    - Detect `ASSIGNMENT_UPDATED` with quantity changes
    - Apply orange fill: `PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')`
    - Apply to quantity and packed_quantity cells
    - Add remark explaining the change
  - Verify: Orange background appears on quantity cells

- [ ] **Task 4.5**: Implement material addition formatting
  - File: `backend/app/services/excel_service.py`
  - Method: `export_packing_list()`
  - Logic:
    - Detect `MATERIAL_CREATED` + `ASSIGNMENT_CREATED`
    - Add material row with remark
    - Format: normal style with version remark
  - Verify: New material rows appear with remarks

- [ ] **Task 4.6**: Implement container addition/deletion formatting
  - File: `backend/app/services/excel_service.py`
  - Method: `export_container_list()`
  - Logic:
    - Detect `CONTAINER_CREATED`: Add row with remark
    - Detect `CONTAINER_DELETED`: Apply strikethrough font
    - Add version remark to both types
  - Verify: Container changes correctly formatted in Excel

### Phase 5: Helper Functions and Utilities (2-3 hours)

- [ ] **Task 5.1**: Create change detection helper function
  - File: `backend/app/services/excel_service.py`
  - Function: `_get_change_info(change_type, old_data, new_data) -> dict`
  - Returns: Dictionary with change details (type, old_value, new_value, description)
  - Verify: Correctly identifies all change types

- [ ] **Task 5.2**: Create remark formatting helper function
  - File: `backend/app/services/excel_service.py`
  - Function: `_format_version_remark(version, upgrade_remark, publish_date) -> str`
  - Returns: Formatted string `[v{version}] {upgrade_remark} ({publish_date})`
  - Verify: Correct format for all cases

- [ ] **Task 5.3**: Create cell styling helper functions
  - File: `backend/app/services/excel_service.py`
  - Functions:
    - `_apply_strikethrough(cell)`: Apply strikethrough font
    - `_apply_orange_fill(cell)`: Apply orange background
    - `_apply_change_remark(cell, remark)`: Set cell comment or value
  - Verify: Styles apply correctly to cells

### Phase 6: Integration and Testing (3-4 hours)

- [ ] **Task 6.1**: Integration testing - Material changes
  - Test scenarios:
    - Material added and assigned
    - Material moved between containers
    - Material quantity updated
    - Material deleted (with assignment)
  - Verify: All scenarios export correctly formatted Excel

- [ ] **Task 6.2**: Integration testing - Container changes
  - Test scenarios:
    - Container created
    - Container deleted
    - Container updated
  - Verify: Container list shows correct formatting

- [ ] **Task 6.3**: Integration testing - Version transitions
  - Test scenarios:
    - v00 → v01 with multiple change types
    - v01 → v02 with quantity updates
    - v02 → v03 with material movements
  - Verify: Excel shows complete change history

- [ ] **Task 6.4**: Performance testing
  - Test with large datasets:
    - 100+ materials
    - 50+ containers
    - Multiple version changes
  - Measure export time
  - Verify: Export completes in <2 seconds

- [ ] **Task 6.5**: Edge case testing
  - Test scenarios:
    - Plans with no changes (initial version)
    - Empty remarks
    - NULL published_at (draft plans)
    - Special characters in remarks
  - Verify: All edge cases handled gracefully

### Phase 7: Documentation and Cleanup (1-2 hours)

- [ ] **Task 7.1**: Update API documentation
  - File: Update docstrings in `backend/app/services/excel_service.py`
  - Document:
    - New formatting rules
    - Change type mapping
    - Performance considerations
  - Verify: Documentation is clear and complete

- [ ] **Task 7.2**: Create user guide for Excel changes
  - File: `docs/excel_export_version_tracking.md` (if needed)
  - Content:
    - Explanation of color coding
    - Strikethrough meaning
    - Version remark format
  - Verify: Guide is user-friendly

- [ ] **Task 7.3**: Code review and refactoring
  - Review:
    - Code duplication
    - Error handling
    - SQL query efficiency
  - Refactor as needed
  - Verify: Code quality meets standards

### Phase 8: Validation and Deployment Prep (1 hour)

- [ ] **Task 8.1**: Run OpenSpec validation
  - Command: `openspec validate enhance-excel-export-with-version-tracking --strict`
  - Fix any validation issues
  - Verify: Validation passes

- [ ] **Task 8.2**: Final testing checklist
  - [ ] Database migration tested on staging
  - [ ] All unit tests pass
  - [ ] Integration tests pass
  - [ ] Performance tests pass
  - [ ] Edge case tests pass
  - [ ] Manual QA completed

- [ ] **Task 8.3**: Deployment preparation
  - Create deployment checklist
  - Document rollback procedure
  - Prepare migration script
  - Verify: Ready for production deployment

## Estimated Total Time: 17-24 hours (3-4 working days)

## Dependencies
- **Blocking**: `track-draft-changes` must be completed and deployed
- **Required**: Database migration must run before code deployment
- **Optional**: User documentation can be created after deployment

## Verification Criteria

Each task must meet these criteria before marking as complete:
1. Code changes committed and reviewed
2. Tests written and passing
3. No linting errors
4. Performance benchmarks met
5. Documentation updated
6. Manual testing completed

## Notes
- Prioritize Phase 1-3 for basic functionality
- Phase 4 can be implemented incrementally
- Phase 5-6 are critical for production readiness
- Phase 7-8 ensure quality and maintainability

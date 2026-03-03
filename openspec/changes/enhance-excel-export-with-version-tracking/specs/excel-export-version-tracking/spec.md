# Excel Export Version Tracking Specification

## Overview

This specification defines how version changes and draft modifications are tracked and visualized in exported Excel files for packing plans. The system integrates with the change tracking system to provide a complete audit trail of plan evolution through visual formatting, remarks, and metadata.

---

## ADDED Requirements

### Requirement: Published Timestamp Tracking
The system MUST accurately record and use the actual publication timestamp for packing plans, separate from the creation timestamp. The system SHALL set `published_at` only on first publication and SHALL use this timestamp for all Excel exports.

**ID**: EXP-001
**Priority**: High
**Status**: New

#### Scenario: First-time plan publication

**Given**: A packing plan exists in DRAFT status with `created_at = 2025-10-20` and `published_at = NULL`
**When**: The plan is published on `2025-10-22`
**Then**:
- The `published_at` field is set to `2025-10-22` (current timestamp)
- Subsequent status changes do not modify `published_at`
- Excel exports use `published_at` for "首次发布时间" column
- Excel remarks show the publication date from `published_at`, not `created_at`

#### Scenario: Re-publishing a plan

**Given**: A plan was published on `2025-10-22` (`published_at = 2025-10-22`)
**When**: The plan is unpublished and republished on `2025-10-25`
**Then**:
- The `published_at` field remains `2025-10-22` (unchanged)
- Excel exports continue to show original publication date
- Audit trail shows re-publication action separately

#### Scenario: Historical data migration

**Given**: 100 existing plans with `status = 'published'` and `published_at = NULL`
**When**: The database migration script runs
**Then**:
- All published plans have `published_at` backfilled with `created_at` value
- Draft plans keep `published_at = NULL`
- No data loss occurs during migration

---

### Requirement: NULL Value Handling in Excel

**ID**: EXP-002
**Priority**: High
**Status**: New

The system MUST properly handle NULL and empty values when exporting to Excel, ensuring professional presentation without technical artifacts. Empty database fields SHALL be rendered as empty Excel cells, never as "nan", "None", or "NULL" strings.

#### Scenario: Empty material remarks

**Given**: A material exists with `notes = NULL` in the database
**When**: The packing list is exported to Excel
**Then**:
- The material's remark cell is completely empty (not "nan", "None", or "NULL")
- The cell value is an empty string `""`
- Cell formatting remains consistent with other cells

#### Scenario: Missing container descriptions

**Given**: A container exists with `container_name = ''` (empty string)
**When**: The container list is exported
**Then**:
- The container name cell displays as empty
- No placeholder text appears
- Excel formula references work correctly

#### Scenario: Data extraction from NULL fields

**Given**: Change history contains `old_data = {"notes": null}`
**When**: Generating Excel export
**Then**:
- Python code handles NULL gracefully with `COALESCE(notes, '')` in SQL
- Pandas DataFrame uses `df.fillna('', inplace=True)`
- No "nan" strings appear in final Excel file

---

### Requirement: Version Remark Integration

**ID**: EXP-003
**Priority**: High
**Status**: New

The system MUST display user-entered version upgrade remarks in Excel exports, providing context for all changes. Version remarks SHALL be formatted as `[v{version}] {upgrade_remark} ({publish_date})` and MUST appear in the dedicated remark column for all changed items.

#### Scenario: Upgrade with remark

**Given**:
- A plan is upgraded from v01 to v02
- User enters remark: "增加3台发电机的物料"
- Publication date is `2025-11-10`

**When**: The packing list or container list is exported
**Then**:
- All changed items in the Excel have remarks in format: `[v02] 增加3台发电机的物料 (2025-11-10)`
- The remark appears in a dedicated "备注" column
- The format is consistent across all change types

#### Scenario: Multiple versions with different remarks

**Given**:
- v01 → v02: "增加物料A"
- v02 → v03: "修改箱号规则"
- v03 → v04: "调整分配方案"

**When**: Exporting the final v04 version
**Then**:
- Each row shows the remark from the version where it was last modified
- A material added in v02 shows `[v02] 增加物料A (2025-10-22)`
- A container updated in v03 shows `[v03] 修改箱号规则 (2025-10-25)`

#### Scenario: Initial version without remark

**Given**: A plan is first published as v00 with no upgrade remark
**When**: Exporting the v00 version
**Then**:
- Initial items have no version remark (or show "初始版本")
- The publication date is still shown
- Format: `初始版本 (2025-10-20)`

---

### Requirement: Material Assignment Change Visualization

**ID**: EXP-004
**Priority**: Critical
**Status**: New

The system MUST visually indicate material assignment changes in Excel exports using formatting conventions. Material additions SHALL appear as new rows with version remarks, movements SHALL be shown with strikethrough for old container and new row in new container, and quantity changes SHALL be highlighted with orange background (RGB: 255, 200, 100) on affected cells.

#### Scenario: Material added to container

**Given**: In version v02, material "M001" is created and assigned to container "C01" with quantity 10
**When**: Exporting packing list for v02
**Then**:
- A new row appears for material M001 in container C01
- The row has remark: `[v02] 增加新物料 (2025-11-12)`
- No special formatting applied (normal row)
- The row appears in the correct container group

#### Scenario: Material moved between containers

**Given**:
- Material "M002" was in container "C01" (v01)
- In v02, M002 is moved to container "C02"
- Upgrade remark: "调整装箱方案"
- Publication date: 2025-11-15

**When**: Exporting packing list for v02
**Then**:
- In C01 section: M002 row has strikethrough font applied to all cells
- In C01 section: M002 remark shows `[v02] 调整装箱方案 (2025-11-15)`
- In C02 section: New M002 row appears without strikethrough
- In C02 section: M002 remark shows `[v02] 调整装箱方案 (2025-11-15)`
- Both rows are present in the Excel file

#### Scenario: Material quantity updated

**Given**:
- Material "M003" in container "C01" had `packed_quantity = 5` (v01)
- In v02, quantity changed to `packed_quantity = 8`
- No container change occurred
- Upgrade remark: "数量调整"

**When**: Exporting packing list for v02
**Then**:
- M003 row remains in C01 (no duplication)
- The "已装数量" cell has orange background (RGB: 255, 200, 100)
- The "分箱数量" cell also has orange background
- Remark column shows: `[v02] 数量调整 (2025-11-18)`
- Other cells in the row have normal formatting

#### Scenario: Multiple changes to same material

**Given**:
- v01: M004 in C01, quantity 10
- v02: M004 moved to C02, quantity 10 → remark "移动"
- v03: M004 in C02, quantity changed to 15 → remark "增量"

**When**: Exporting packing list for v03
**Then**:
- C01 shows strikethrough M004 with remark `[v02] 移动 (2025-11-20)`
- C02 shows M004 with orange quantity cells and remark `[v03] 增量 (2025-11-22)`
- Only the most recent change remark is shown (v03)

---

### Requirement: Container Change Visualization

**ID**: EXP-005
**Priority**: High
**Status**: New

The system MUST visually indicate container creation and deletion in Excel exports. Container additions SHALL appear as new rows with version remarks, deletions SHALL be shown with strikethrough formatting on all cells, and updates SHALL display version remarks without special formatting.

#### Scenario: Container added

**Given**: In version v02, container "C10" is created
**When**: Exporting container list for v02
**Then**:
- Container C10 appears as a new row in the container list
- Remark column shows: `[v02] 新增箱件 (2025-11-20)`
- No special formatting applied (normal row)
- All container properties are displayed

#### Scenario: Container deleted

**Given**:
- Container "C05" existed in v01
- In v02, C05 is deleted
- Upgrade remark: "移除空箱"

**When**: Exporting container list for v02
**Then**:
- Container C05 row remains in the Excel file
- All cells in the C05 row have strikethrough font
- Remark column shows: `[v02] 移除空箱 (2025-11-21)`
- Row is not physically removed from Excel

#### Scenario: Container properties updated

**Given**:
- Container "C03" existed with `net_weight = 100kg`
- In v02, `net_weight` changed to `120kg`
- Upgrade remark: "重量修正"

**When**: Exporting container list for v02
**Then**:
- Container C03 row shows updated weight value
- Remark column shows: `[v02] 重量修正 (2025-11-22)`
- No strikethrough or special formatting (updates don't use highlighting)

---

### Requirement: Change Type Detection and Mapping

**ID**: EXP-006
**Priority**: Critical
**Status**: New

The system MUST accurately detect change types from the draft_changes table and apply appropriate formatting rules. The system SHALL map each change_type value to a specific Excel formatting action and SHALL extract old and new values from old_data and new_data JSON fields.

#### Scenario: Change type mapping

**Given**: Draft changes table contains various change_type values
**When**: Processing changes for Excel export
**Then**:
- `MATERIAL_CREATED` + `ASSIGNMENT_CREATED` → New material row with remark
- `ASSIGNMENT_MOVED` → Strikethrough old row + new row in new container
- `ASSIGNMENT_UPDATED` (quantity change) → Orange background on quantity cells
- `CONTAINER_CREATED` → New container row with remark
- `CONTAINER_DELETED` → Strikethrough container row
- `CONTAINER_UPDATED` → Container row with remark only

#### Scenario: Extracting old and new values

**Given**:
- Change record has `old_data = {"packed_quantity": 5, "container_code": "C01"}`
- Change record has `new_data = {"packed_quantity": 8, "container_code": "C01"}`

**When**: Determining formatting rules
**Then**:
- System detects quantity changed from 5 to 8
- System detects container unchanged (both "C01")
- System applies orange background rule
- System does not apply movement rule

#### Scenario: Missing change data

**Given**: A material exists but has no entry in draft_changes table (created before tracking was implemented)
**When**: Exporting to Excel
**Then**:
- Material appears with normal formatting
- No remark is added (or shows "初始版本")
- No errors occur during export

---

### Requirement: Excel Formatting Standards

**ID**: EXP-007
**Priority**: Medium
**Status**: New

The system MUST use consistent and professional Excel formatting standards using openpyxl. Strikethrough formatting SHALL use `Font(strike=True)`, orange background SHALL use `PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')`, and all formatting SHALL preserve existing cell properties.

#### Scenario: Strikethrough formatting

**Given**: A row needs strikethrough formatting
**When**: Applying formatting with openpyxl
**Then**:
- Font style: `Font(strike=True)`
- Applied to all cells in the row
- Text remains readable
- Other font properties (size, family) are preserved

#### Scenario: Orange background formatting

**Given**: A quantity cell needs highlighting
**When**: Applying orange fill
**Then**:
- Fill style: `PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')`
- RGB values: (255, 200, 100)
- Only applied to specific cells (not entire row)
- Cell borders and text are preserved

#### Scenario: Column width and alignment

**Given**: Excel file is being generated
**When**: Formatting the worksheet
**Then**:
- All columns have appropriate width for content
- Text alignment is consistent with current implementation
- Headers are bold and centered
- No content is cut off or hidden

---

### Requirement: Performance and Scalability

**ID**: EXP-008
**Priority**: High
**Status**: New

The Excel export functionality MUST maintain acceptable performance even with large datasets and complex change histories. Export operations SHALL complete in less than 5 seconds for datasets with up to 500 materials and 50 containers, and SHALL maintain memory usage below 500MB during export.

#### Scenario: Large dataset export

**Given**:
- A packing plan with 500 materials
- 50 containers
- 3 version upgrades with 100+ changes each

**When**: Exporting to Excel
**Then**:
- Export completes in less than 5 seconds
- Memory usage remains below 500MB
- No timeout errors occur
- Excel file size is reasonable (<10MB)

#### Scenario: Complex change history

**Given**:
- 10 version upgrades (v00 → v10)
- Each version has 50+ changes
- Multiple materials moved multiple times

**When**: Generating Excel with full change visualization
**Then**:
- SQL query executes in <1 second
- Change detection logic completes in <500ms
- Formatting application completes in <2 seconds
- Total export time <5 seconds

#### Scenario: Concurrent exports

**Given**: 5 users export different plans simultaneously
**When**: Export requests are processed
**Then**:
- All exports complete successfully
- No database lock contentions occur
- Server remains responsive
- Each export maintains data integrity

---

### Requirement: Error Handling and Data Integrity

**ID**: EXP-009
**Priority**: High
**Status**: New

The system MUST handle errors gracefully and ensure data integrity during Excel export. Export operations SHALL continue despite missing or corrupted data, SHALL log all errors with sufficient context for debugging, and SHALL never return partial or corrupted Excel files to users.

#### Scenario: Missing version data

**Given**: A plan references a version that doesn't exist in packing_plan_versions table
**When**: Attempting to export
**Then**:
- Export continues without crashing
- Missing version data is skipped or shows default values
- Error is logged for debugging
- User sees a warning message

#### Scenario: Corrupted change data

**Given**: A change record has invalid JSON in `old_data` or `new_data` fields
**When**: Processing change for Excel export
**Then**:
- System logs the error with record ID
- Change is skipped or shown with basic information
- Export continues for other valid changes
- Data integrity is maintained

#### Scenario: Database connection failure

**Given**: Database connection is lost during export
**When**: Attempting to generate Excel
**Then**:
- User receives clear error message: "导出失败，请重试"
- Partial Excel file is not returned
- No corrupted data is generated
- Error is logged with full context

---

### Requirement: Backward Compatibility

**ID**: EXP-010
**Priority**: Medium
**Status**: New

The enhanced Excel export MUST maintain compatibility with existing systems and historical data. The system SHALL support plans created before the published_at field was added by falling back to created_at, SHALL work with plans that have no change tracking data, and SHALL maintain identical API signatures to ensure no frontend changes are required.

#### Scenario: Plans without published_at field

**Given**: Historical plans exist before `published_at` field was added
**When**: Exporting these plans
**Then**:
- System falls back to `created_at` if `published_at` is NULL
- Export completes successfully
- Remark shows fallback indicator (optional)
- No user-facing errors occur

#### Scenario: Plans without change tracking

**Given**: Plans created before draft_changes system was implemented
**When**: Exporting to Excel
**Then**:
- Export works as before (no formatting enhancements)
- All data is present and accurate
- No errors or warnings are shown
- User can still download Excel file

#### Scenario: API compatibility

**Given**: Frontend calls existing export API endpoint
**When**: Backend has new export logic
**Then**:
- API endpoint signature remains unchanged
- Response format is identical (Excel file download)
- No frontend code changes required
- Enhanced formatting is automatically applied

---

## Notes

### Implementation Notes
- Use `LEFT JOIN` for draft_changes to handle plans without change history
- Apply `COALESCE` and `fillna` at both SQL and Pandas levels for NULL handling
- Batch format operations in openpyxl for performance
- Use database indexes on `published_at`, `plan_id`, and `change_type` fields

### Testing Notes
- Create test fixtures with various change scenarios
- Include edge cases: empty plans, single-item plans, massive plans
- Test with different versions: v00, v01, v10, etc.
- Verify Excel file compatibility with Excel 2016, 2019, Office 365

### Future Enhancements
- Color-code different change types (not just orange for quantities)
- Add cell comments with detailed change explanations
- Support exporting specific version ranges
- Generate summary sheet with overall change statistics

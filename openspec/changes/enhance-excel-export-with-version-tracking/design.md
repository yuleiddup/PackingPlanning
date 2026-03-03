# Design Document: Excel Export with Version Tracking

## Executive Summary

This design document outlines the technical approach for enhancing Excel export functionality to include comprehensive version tracking and change visualization. The enhancement integrates with the existing `track-draft-changes` system to provide visual indicators (strikethrough, color highlighting) and contextual information (version remarks, publication dates) in exported Excel files.

## Goals and Non-Goals

### Goals
1. ✅ Accurately track and display publication timestamps separate from creation timestamps
2. ✅ Eliminate "nan" and NULL display issues in Excel exports
3. ✅ Visualize all change types (additions, deletions, movements, updates) with appropriate formatting
4. ✅ Integrate user-entered version remarks into Excel exports
5. ✅ Maintain export performance (<5s for typical datasets)
6. ✅ Ensure backward compatibility with existing plans and API

### Non-Goals
- ❌ Real-time Excel generation (batch processing is acceptable)
- ❌ Interactive Excel with macros or formulas
- ❌ Complete redesign of Excel template layout
- ❌ Frontend changes (purely backend enhancement)

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Vue.js)                         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Export Button → API Call (unchanged)                 │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              Backend API (FastAPI)                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  POST /api/export/packing-list                        │  │
│  │  POST /api/export/container-list                      │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│            ExcelService (excel_service.py)                   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ 1. Enhanced SQL Query (with JOIN to draft_changes)    │  │
│  │ 2. Data Processing (NULL handling, change detection)  │  │
│  │ 3. Excel Generation (openpyxl formatting)             │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   Database (MySQL)                           │
│  ┌───────────┬───────────────────┬────────────────────────┐ │
│  │  packing  │  packing_plan_    │    draft_changes       │ │
│  │  _plans   │  versions         │    (change tracking)   │ │
│  │           │                   │                        │ │
│  │  + pub    │  + upgrade_       │  + change_type         │ │
│  │  lished_  │    remark         │  + old_data            │ │
│  │  at       │  + created_at     │  + new_data            │ │
│  └───────────┴───────────────────┴────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

```
1. User clicks "导出Excel" in frontend
   │
2. Frontend sends POST request with plan_id
   │
3. Backend ExcelService.export_packing_list(plan_id)
   │
4. Execute enhanced SQL query:
   ├─ SELECT from material_assignments
   ├─ JOIN materials, containers, packing_plans
   ├─ LEFT JOIN packing_plan_versions (for upgrade_remark)
   ├─ LEFT JOIN draft_changes (for change tracking)
   └─ Use published_at (fallback to created_at if NULL)
   │
5. Process query results:
   ├─ Handle NULL values (fillna)
   ├─ Detect change types
   ├─ Group by container
   └─ Prepare formatting metadata
   │
6. Generate Excel with openpyxl:
   ├─ Create worksheet
   ├─ Write headers and data
   ├─ Apply formatting rules:
   │  ├─ Strikethrough for deletions/movements
   │  ├─ Orange fill for quantity changes
   │  └─ Version remarks in comment column
   └─ Save to BytesIO buffer
   │
7. Return Excel file as HTTP response
```

## Database Schema Changes

### New Field: `published_at`

```sql
-- Migration: Add published_at to packing_plans table
ALTER TABLE packing_plans
ADD COLUMN published_at DATETIME NULL
AFTER status;

-- Backfill existing published plans
UPDATE packing_plans
SET published_at = created_at
WHERE status = 'published' AND published_at IS NULL;

-- Add index for query optimization
CREATE INDEX idx_packing_plans_published_at
ON packing_plans(published_at);
```

**Rationale**:
- Separates publication timestamp from creation timestamp
- Allows accurate tracking of when a plan was first made available
- NULL for draft plans (never published)
- Indexed for efficient querying in export operations

### No Changes to Existing Tables
- `draft_changes`: Already has all necessary fields
- `packing_plan_versions`: Already has `upgrade_remark`
- `material_assignments`, `materials`, `containers`: No changes needed

## SQL Query Design

### Enhanced Packing List Query

```sql
SELECT
    m.material_code AS '物料编号',
    m.description AS '物料名称',
    -- ... other material fields ...
    c.container_code AS '箱号',
    ma.packed_quantity AS '已装数量',
    ma.small_box_quantity AS '分箱数量',

    -- Version and change tracking
    COALESCE(ppv.upgrade_remark, '') AS '版本备注',
    DATE_FORMAT(COALESCE(pp.published_at, pp.created_at), '%Y-%m-%d') AS '发布日期',
    dc.change_type AS 'change_type',
    dc.old_data AS 'old_data',
    dc.new_data AS 'new_data',

    -- Flag for deleted items
    CASE
        WHEN dc.change_type IN ('material_deleted', 'assignment_deleted') THEN 1
        ELSE 0
    END AS 'is_deleted'

FROM material_assignments ma
INNER JOIN materials m ON ma.material_id = m.id
INNER JOIN containers c ON ma.container_id = c.id
INNER JOIN packing_plans pp ON ma.plan_id = pp.id
LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
LEFT JOIN draft_changes dc ON (
    dc.plan_id = pp.id AND
    dc.entity_type = 'assignment' AND
    dc.entity_id = ma.id
)

WHERE pp.id = :plan_id
ORDER BY c.container_code, m.material_code;
```

**Key Features**:
- Uses `COALESCE` to handle NULL `published_at` gracefully
- LEFT JOIN to `draft_changes` ensures plans without changes still export
- Change detection via `change_type` field
- `old_data` and `new_data` JSON fields provide change details

### Change Detection Logic

```python
def _detect_change_type(change_type, old_data, new_data):
    """
    Determine the formatting rule based on change type and data.

    Returns:
        dict: {
            'format_type': 'strikethrough' | 'orange_fill' | 'new_row' | 'none',
            'description': str,
            'applies_to': list[str]  # cell names
        }
    """
    if change_type == 'assignment_moved':
        # Material moved to different container
        return {
            'format_type': 'strikethrough',
            'description': f"从 {old_data['container_code']} 移至 {new_data['container_code']}",
            'applies_to': ['all_cells']
        }

    elif change_type == 'assignment_updated':
        # Check if quantity changed
        old_qty = old_data.get('packed_quantity')
        new_qty = new_data.get('packed_quantity')

        if old_qty != new_qty:
            return {
                'format_type': 'orange_fill',
                'description': f"数量从 {old_qty} 改为 {new_qty}",
                'applies_to': ['已装数量', '分箱数量']
            }

    elif change_type in ['material_created', 'assignment_created']:
        return {
            'format_type': 'new_row',
            'description': '新增物料',
            'applies_to': []
        }

    return {
        'format_type': 'none',
        'description': '',
        'applies_to': []
    }
```

## Excel Formatting Implementation

### openpyxl Styling Strategy

```python
from openpyxl.styles import Font, PatternFill

# Strikethrough style for deletions/movements
strikethrough_font = Font(strike=True)

# Orange fill for quantity changes
orange_fill = PatternFill(
    start_color='FFC864',  # RGB(255, 200, 100)
    end_color='FFC864',
    fill_type='solid'
)

# Apply to cells
worksheet['A5'].font = strikethrough_font  # Entire row
worksheet['D5'].fill = orange_fill  # Specific cell
```

### Version Remark Formatting

```python
def _format_remark(version, upgrade_remark, publish_date):
    """
    Format version remark for Excel display.

    Args:
        version: str, e.g., '02'
        upgrade_remark: str, user-entered remark
        publish_date: datetime or str

    Returns:
        str: Formatted remark, e.g., '[v02] 增加物料 (2025-11-20)'
    """
    if not upgrade_remark:
        return f"初始版本 ({publish_date})"

    date_str = publish_date.strftime('%Y-%m-%d') if isinstance(publish_date, datetime) else publish_date
    return f"[v{version}] {upgrade_remark} ({date_str})"
```

### Material Movement Handling

For moved materials, we need to create two rows:
1. Old container row with strikethrough
2. New container row without strikethrough

```python
def _handle_material_movement(df, movement_change):
    """
    Process material movement by creating strikethrough row in old container
    and normal row in new container.

    Args:
        df: pandas DataFrame with material data
        movement_change: dict with old_data and new_data

    Returns:
        pandas DataFrame with additional row for movement
    """
    old_container = movement_change['old_data']['container_code']
    new_container = movement_change['new_data']['container_code']
    material_id = movement_change['entity_id']

    # Find the row for this material in new container
    material_row = df[df['entity_id'] == material_id].iloc[0].copy()

    # Create strikethrough row for old container
    old_row = material_row.copy()
    old_row['箱号'] = old_container
    old_row['_strikethrough'] = True  # Internal flag
    old_row['备注'] = movement_change['remark']

    # Insert old row before the material's current row
    df = pd.concat([df, pd.DataFrame([old_row])], ignore_index=True)

    # Sort by container code to group properly
    df = df.sort_values(by=['箱号', '物料编号'])

    return df
```

## NULL Handling Strategy

### Three-Layer Approach

```python
# Layer 1: SQL-level NULL handling
sql = """
    SELECT
        COALESCE(m.notes, '') AS '物料备注',
        COALESCE(ppv.upgrade_remark, '') AS '版本备注'
    FROM ...
"""

# Layer 2: Pandas DataFrame NULL handling
df = pd.read_sql(sql, conn)
df.fillna('', inplace=True)  # Replace NaN with empty string

# Layer 3: openpyxl cell value validation
for row_idx, row in df.iterrows():
    for col_name, value in row.items():
        cell_value = '' if pd.isna(value) or value is None else str(value)
        worksheet.cell(row=row_idx+2, column=col_idx+1, value=cell_value)
```

**Rationale**:
- **SQL COALESCE**: Prevents NULL from database layer
- **Pandas fillna**: Catches any NaN from join operations
- **openpyxl validation**: Final safety check before writing to Excel

## Performance Optimization

### Query Optimization

1. **Index Usage**
   - Index on `published_at` for date filtering
   - Composite index on `(plan_id, entity_type, entity_id)` in draft_changes

2. **Query Execution Plan**
   ```sql
   EXPLAIN SELECT ... FROM material_assignments ma
   LEFT JOIN draft_changes dc ...
   WHERE pp.id = 123;

   -- Expected: Using index, No full table scan
   ```

3. **Pagination for Large Datasets**
   ```python
   # For plans with >1000 materials, process in chunks
   CHUNK_SIZE = 500

   for offset in range(0, total_materials, CHUNK_SIZE):
       chunk_df = pd.read_sql(sql, conn,
                              params={'offset': offset, 'limit': CHUNK_SIZE})
       # Process chunk...
   ```

### Memory Management

```python
# Use iterator for large DataFrames
for chunk in pd.read_sql(sql, conn, chunksize=500):
    process_chunk(chunk)

# Close workbook properly to free memory
workbook.save(output)
workbook.close()
```

### Caching Strategy

```python
# Cache frequently accessed data
@lru_cache(maxsize=100)
def get_plan_versions(plan_id):
    """Cache plan version data for current export session"""
    return db.query(PackingPlanVersion).filter_by(plan_id=plan_id).all()
```

## Error Handling

### Graceful Degradation

```python
def export_packing_list(plan_id: int) -> BytesIO:
    try:
        # Attempt full enhanced export
        return _export_with_version_tracking(plan_id)

    except MissingVersionDataError as e:
        logger.warning(f"Version data missing for plan {plan_id}: {e}")
        # Fall back to basic export without version tracking
        return _export_basic(plan_id)

    except DatabaseError as e:
        logger.error(f"Database error during export: {e}")
        raise HTTPException(status_code=500,
                          detail="导出失败，请稍后重试")

    except Exception as e:
        logger.error(f"Unexpected error in export: {e}", exc_info=True)
        # Return basic export to prevent complete failure
        try:
            return _export_basic(plan_id)
        except:
            raise HTTPException(status_code=500,
                              detail="导出失败，请联系管理员")
```

### Data Validation

```python
def _validate_change_data(change_record):
    """Validate change record before processing"""
    required_fields = ['change_type', 'entity_type', 'entity_id']

    for field in required_fields:
        if field not in change_record:
            logger.warning(f"Missing field {field} in change record {change_record.id}")
            return False

    # Validate JSON fields
    try:
        old_data = json.loads(change_record.old_data) if change_record.old_data else {}
        new_data = json.loads(change_record.new_data) if change_record.new_data else {}
    except json.JSONDecodeError:
        logger.error(f"Invalid JSON in change record {change_record.id}")
        return False

    return True
```

## Testing Strategy

### Unit Tests

```python
class TestExcelExport(unittest.TestCase):

    def test_null_handling(self):
        """Test that NULL values are properly handled"""
        result = _handle_null_values(None)
        self.assertEqual(result, '')

    def test_version_remark_formatting(self):
        """Test version remark format"""
        remark = _format_remark('02', '增加物料', '2025-11-20')
        self.assertEqual(remark, '[v02] 增加物料 (2025-11-20)')

    def test_change_type_detection(self):
        """Test change type detection logic"""
        change = _detect_change_type('assignment_updated',
                                     {'packed_quantity': 5},
                                     {'packed_quantity': 8})
        self.assertEqual(change['format_type'], 'orange_fill')
```

### Integration Tests

```python
class TestExcelExportIntegration(IntegrationTestCase):

    def test_export_with_movements(self):
        """Test export with material movements"""
        # Setup: Create plan with material movement
        plan = create_test_plan()
        move_material(plan, material_id=1, from_container=1, to_container=2)

        # Export
        excel_file = export_packing_list(plan.id)

        # Verify: Check for strikethrough and new row
        wb = load_workbook(excel_file)
        ws = wb.active

        # Find old container row (should have strikethrough)
        old_row = find_row_by_container(ws, container_code='C01')
        self.assertTrue(old_row.font.strike)

        # Find new container row (should not have strikethrough)
        new_row = find_row_by_container(ws, container_code='C02')
        self.assertFalse(new_row.font.strike)
```

### Performance Tests

```python
def test_export_performance_large_dataset():
    """Test export performance with large dataset"""
    # Setup: Create plan with 500 materials, 50 containers, 100 changes
    plan = create_large_test_plan(materials=500, containers=50, changes=100)

    # Measure export time
    start_time = time.time()
    excel_file = export_packing_list(plan.id)
    end_time = time.time()

    # Verify: Export completes within 5 seconds
    export_time = end_time - start_time
    assert export_time < 5.0, f"Export took {export_time}s, expected <5s"
```

## Migration Strategy

### Phase 1: Database Schema (Non-Breaking)
1. Add `published_at` field to `packing_plans` table
2. Backfill existing published plans
3. Update publish service to set `published_at`

### Phase 2: Export Enhancement (Backward Compatible)
1. Update SQL queries to use `published_at` with COALESCE fallback
2. Add NULL handling at all layers
3. Deploy without formatting enhancements first

### Phase 3: Formatting Features (Progressive Enhancement)
1. Deploy version remark integration
2. Deploy strikethrough for deletions/movements
3. Deploy orange highlighting for quantity changes

### Rollback Plan
- Database migration is reversible (DROP COLUMN)
- Code changes can be reverted via git
- Old export logic preserved as `_export_basic()` fallback

## Security Considerations

### SQL Injection Prevention
- All queries use parameterized statements
- No string concatenation for SQL construction
- Input validation on `plan_id`

### Access Control
- Export endpoint requires authentication
- User can only export plans they have access to
- Role-based permission checks in API layer

### Data Privacy
- No sensitive data logged in export operations
- Excel files not cached on server
- Temporary files cleaned up after download

## Monitoring and Observability

### Metrics to Track
```python
# Export performance metrics
export_duration_histogram = Histogram('excel_export_duration_seconds')
export_error_counter = Counter('excel_export_errors_total')
export_size_histogram = Histogram('excel_export_size_bytes')

# Change tracking metrics
change_types_counter = Counter('excel_export_change_types', ['change_type'])
```

### Logging Strategy
```python
logger.info("Starting Excel export", extra={
    'plan_id': plan_id,
    'version': plan.version,
    'material_count': material_count,
    'change_count': change_count
})

# Log performance warnings
if export_duration > 3.0:
    logger.warning(f"Slow export detected: {export_duration}s for plan {plan_id}")
```

## Open Questions and Decisions

### Q1: Should deleted materials be physically removed from Excel?
**Decision**: No, keep deleted rows with strikethrough formatting to preserve complete change history.

### Q2: How to handle multiple changes to the same material across versions?
**Decision**: Show only the most recent change remark. Full history available via change tracking UI.

### Q3: Color scheme for different change types?
**Decision**: Use only orange for quantity changes. Other changes indicated by strikethrough or remarks only.

### Q4: Performance threshold for triggering pagination?
**Decision**: Auto-paginate when plan has >500 materials. Manual monitoring for now.

## Future Enhancements

1. **Enhanced Visualizations**
   - Color-coded change types (green for additions, red for deletions)
   - Cell comments with detailed change explanations
   - Change summary sheet with statistics

2. **Export Options**
   - User-selectable version range export
   - Option to exclude/include change tracking
   - Export format customization

3. **Performance Improvements**
   - Background export for very large plans
   - Email delivery for async exports
   - Cached export with invalidation on plan update

## Conclusion

This design provides a comprehensive, performant, and maintainable solution for integrating version tracking into Excel exports. The three-phase migration strategy ensures minimal risk, and the backward compatibility design allows gradual rollout. Performance optimization techniques ensure the enhancement doesn't degrade user experience, while comprehensive error handling maintains system reliability.

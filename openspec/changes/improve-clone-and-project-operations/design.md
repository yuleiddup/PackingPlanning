# Design Document: Improve Clone Performance and Fix Project Operations

## Overview

This design document outlines the technical approach for optimizing clone performance, improving user feedback, and fixing project save operations.

## Architecture Decisions

### 1. Backend Clone Optimization Strategy

#### Current Implementation Analysis

**File**: `backend/app/services/packing_plan_service.py` (lines 457-667)

**Current Flow**:
```python
for source_assignment in source_assignments:
    # Get source material (1 query per material)
    material_query = select(Material).where(Material.id == source_assignment.material_id)
    source_material = await db.execute(material_query)

    # Check if material exists (1 query per material)
    existing_material_query = select(Material).where(...)
    existing_material = await db.execute(existing_material_query)

    # Create or reuse material
    if not existing_material:
        new_material = Material(...)
        db.add(new_material)
        await db.flush()  # Flush per material

    # Create assignment
    new_assignment = MaterialAssignment(...)
    db.add(new_assignment)
```

**Performance Issues**:
- N+1 query problem for materials (1 query per assignment)
- Individual flush operations (N database round trips)
- Sequential processing prevents bulk optimizations

#### Optimized Implementation

**Strategy**: Batch and Bulk Operations

```python
# Phase 1: Collect all source material IDs
source_material_ids = [a.material_id for a in source_assignments if a.material_id]

# Phase 2: Bulk fetch all source materials (1 query)
materials_query = select(Material).where(Material.id.in_(source_material_ids))
materials_result = await db.execute(materials_query)
source_materials_map = {m.id: m for m in materials_result.scalars().all()}

# Phase 3: Bulk check existing materials (1 query)
material_codes = [m.material_code for m in source_materials_map.values()]
existing_query = select(Material).where(Material.material_code.in_(material_codes))
existing_result = await db.execute(existing_query)
existing_materials_map = {m.material_code: m for m in existing_result.scalars().all()}

# Phase 4: Prepare bulk inserts
materials_to_create = []
material_mapping = {}

for source_id, source_material in source_materials_map.items():
    if source_material.material_code in existing_materials_map:
        # Reuse existing
        material_mapping[source_id] = existing_materials_map[source_material.material_code].id
    else:
        # Prepare for bulk insert
        materials_to_create.append(Material(...))

# Phase 5: Bulk insert new materials (1 operation)
if materials_to_create:
    db.add_all(materials_to_create)
    await db.flush()

    # Map new material IDs
    for source_id, source_material in source_materials_map.items():
        for new_material in materials_to_create:
            if new_material.material_code == source_material.material_code:
                material_mapping[source_id] = new_material.id

# Phase 6: Bulk create assignments (1 operation)
assignments_to_create = [
    MaterialAssignment(
        plan_id=new_plan.id,
        container_id=container_mapping.get(a.container_id),
        material_id=material_mapping.get(a.material_id),
        ...
    )
    for a in source_assignments
    if a.material_id in material_mapping
]

db.add_all(assignments_to_create)
```

**Performance Improvement**:
- Reduces N queries to 2-3 bulk queries
- Eliminates N flush operations to 1-2 bulk operations
- Expected speedup: 60-80% for 100+ materials

### 2. Frontend Timeout Configuration

#### Current Implementation

**File**: `frontend/src/services/api.js` (line 9)

```javascript
const api = axios.create({
  baseURL: '/api',
  timeout: 10000  // Global 10 second timeout
})
```

**Problem**: Clone operations take 30-60 seconds, causing timeout errors.

#### Optimized Implementation

**Strategy**: Per-request timeout override

**File**: `frontend/src/services/packing-plans.js`

```javascript
// Clone with extended timeout
clonePlan(id, data) {
  return api.post(`/packing-plans/${id}/clone`, data, {
    timeout: 300000  // 5 minutes for clone operations
  })
}
```

**Rationale**:
- Keeps global timeout at 10 seconds for fast operations
- Allows long-running operations like clone to complete
- No changes to axios interceptors needed

#### Remove Timeout Error Display

**File**: `frontend/src/services/api.js` (lines 66-68)

**Current Code**:
```javascript
if (error.code === 'ECONNABORTED' && error.message.includes('timeout')) {
  ElMessage.error('请求超时，请检查网络连接或稍后重试')
}
```

**Proposed Change**: Skip timeout warning for clone operations

```javascript
if (error.code === 'ECONNABORTED' && error.message.includes('timeout')) {
  // Don't show timeout error for clone operations (they have extended timeout)
  if (!error.config?.url?.includes('/clone')) {
    ElMessage.error('请求超时，请检查网络连接或稍后重试')
  }
}
```

### 3. Clone Success Dialog Enhancement

#### Current Implementation

**File**: `frontend/src/views/PackingPlans/components/PackingPlans/CloneDialog.vue` (lines 164-170)

```javascript
ElMessage.success({
  message: `克隆成功！已创建新方案：${response.data.plan_code}`,
  duration: 3000  // Auto-dismisses after 3 seconds
})

emit('success', response.data)
handleClose()  // Immediately closes dialog
```

**Problems**:
- Message disappears quickly
- User might miss the new plan code
- List doesn't refresh automatically

#### Enhanced Implementation

**Strategy**: Modal confirmation with detailed results

```javascript
// Show modal dialog with clone results
await ElMessageBox.alert(
  `克隆成功！\n\n` +
  `新方案编号: ${response.data.plan_code}\n` +
  `新方案名称: ${response.data.plan_name}\n` +
  `复制箱件数: ${response.data.containers_cloned}\n` +
  `复制物料数: ${response.data.materials_cloned}\n` +
  `复制分配记录: ${response.data.assignments_cloned}`,
  '克隆完成',
  {
    confirmButtonText: '确定',
    type: 'success'
  }
)

// After user clicks OK, close dialog and refresh
emit('success', response.data)
handleClose()
```

**Benefits**:
- User must acknowledge success
- Shows detailed statistics
- Clear feedback before closing

#### Add Progress Indicator

**Strategy**: Show loading overlay with progress message

```vue
<template>
  <el-dialog v-loading="loading" :element-loading-text="loadingText">
    <!-- Dialog content -->
  </el-dialog>
</template>

<script setup>
const loading = ref(false)
const loadingText = ref('正在克隆方案，请稍候...')

const handleConfirm = async () => {
  loading.value = true
  loadingText.value = '正在克隆方案，这可能需要几分钟...'

  try {
    const response = await packingPlanApi.clonePlan(...)
    // Show success dialog
  } finally {
    loading.value = false
  }
}
</script>
```

### 4. Project Save Operation Fix

#### Investigation Required

**Current Code Analysis**:

**Frontend** (`Projects/index.vue` line 132):
```javascript
const response = await projectApi.updateProject(editingProject.value.id, projectForm)
```

**API Service** (`services/projects.js` line 20):
```javascript
updateProject(id, data) {
  return api.put(`/projects/${id}`, data)
}
```

**Potential Issues**:
1. `projectForm` is a reactive object - might need `.value` or object destructuring
2. Backend might expect different field names
3. Validation errors not properly displayed

#### Proposed Fix Strategy

**Step 1**: Log request payload
```javascript
const saveProject = async () => {
  console.log('Saving project:', editingProject.value?.id)
  console.log('Form data:', JSON.stringify(projectForm))

  const response = await projectApi.updateProject(
    editingProject.value.id,
    toRaw(projectForm)  // Convert reactive proxy to plain object
  )
}
```

**Step 2**: Verify backend endpoint accepts data
- Check backend route handler
- Verify Pydantic schema matches frontend data
- Ensure no required fields are missing

**Step 3**: Add proper error handling
```javascript
catch (error) {
  console.error('Save failed:', error)
  console.error('Response:', error.response?.data)

  let errorMessage = '保存失败'
  if (error.response?.data?.detail) {
    if (Array.isArray(error.response.data.detail)) {
      errorMessage = error.response.data.detail.map(e => e.msg).join(', ')
    } else {
      errorMessage = error.response.data.detail
    }
  }

  ElMessage.error(errorMessage)
}
```

**Step 4**: Add success feedback
```javascript
ElMessage.success('项目保存成功')
await loadProjects()
closeDialog()
```

## Database Optimization

### Bulk Insert Performance

**SQLAlchemy Bulk Operations**:
```python
# Instead of:
for item in items:
    db.add(item)
    await db.flush()  # N flushes

# Use:
db.add_all(items)  # Bulk insert
await db.flush()   # 1 flush
```

**Performance Characteristics**:
- `add_all()`: Inserts in batch, significantly faster
- Single `flush()`: One database round trip
- Transaction safety: All-or-nothing with rollback

### Query Optimization

**IN Clause for Bulk Lookups**:
```python
# Instead of:
for id in ids:
    result = await db.execute(select(Model).where(Model.id == id))

# Use:
result = await db.execute(select(Model).where(Model.id.in_(ids)))
```

## Error Handling Strategy

### Clone Operation Error Handling

**Transaction Rollback**:
```python
try:
    # Clone operations
    await db.commit()
except Exception as e:
    await db.rollback()
    logger.error(f"Clone failed: {e}")
    raise HTTPException(status_code=500, detail=str(e))
```

**Frontend Error Display**:
```javascript
catch (error) {
  loading.value = false

  let message = '克隆失败'
  if (error.response?.data?.detail) {
    message = error.response.data.detail
  } else if (error.code === 'ECONNABORTED') {
    message = '克隆操作超时，但可能仍在后台执行。请稍后刷新查看结果。'
  }

  ElMessage.error({ message, duration: 0, showClose: true })
}
```

## Testing Strategy

### Backend Performance Testing

**Test Script**:
```python
import time
import asyncio

async def test_clone_performance():
    # Create test plan with 500 materials
    test_plan = create_test_plan(material_count=500)

    # Time old implementation
    start = time.time()
    await clone_packing_plan_old(test_plan.id, ...)
    old_time = time.time() - start

    # Time new implementation
    start = time.time()
    await clone_packing_plan_new(test_plan.id, ...)
    new_time = time.time() - start

    improvement = ((old_time - new_time) / old_time) * 100
    print(f"Performance improvement: {improvement:.1f}%")
    assert improvement >= 60, "Should be at least 60% faster"
```

### Frontend Integration Testing

**Test Cases**:
1. Clone small plan (< 10 materials) - should complete quickly
2. Clone large plan (> 100 materials) - should not timeout
3. Clone with network issues - should show appropriate error
4. Success dialog - should show correct statistics
5. List refresh - should show new plan after close

## Rollout Plan

### Phase 1: Backend Optimization (Priority: High)
1. Implement bulk insert logic
2. Test with various plan sizes
3. Verify performance improvement
4. Deploy to staging

### Phase 2: Frontend Timeout Fix (Priority: High)
1. Add per-request timeout override
2. Update timeout error handling
3. Test with long-running operations
4. Deploy to staging

### Phase 3: Success Dialog Enhancement (Priority: Medium)
1. Implement modal success dialog
2. Add loading progress indicator
3. Test user workflow
4. Deploy to staging

### Phase 4: Project Save Fix (Priority: High)
1. Investigate root cause
2. Implement fix
3. Add error handling
4. Test save operations
5. Deploy to staging

### Phase 5: Production Deployment
1. Verify all features in staging
2. Deploy to production
3. Monitor performance metrics
4. Gather user feedback

## Success Metrics

1. **Clone Performance**: > 60% reduction in execution time
2. **Timeout Errors**: 0 timeout warnings during normal operations
3. **User Satisfaction**: Clear feedback on operation completion
4. **Project Save**: 100% success rate for valid data

## Future Enhancements

1. **WebSocket Progress Updates**: Real-time progress during clone
2. **Background Job Queue**: Async processing for very large plans
3. **Clone Preview**: Show what will be cloned before confirming
4. **Partial Clone**: Allow user to select which items to clone

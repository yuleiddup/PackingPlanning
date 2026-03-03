# Design Document: Plan Clone and Compare UI Integration

## Overview

This design document outlines the frontend UI implementation for integrating existing clone and compare components into the packing plans list interface. The backend APIs and core components (CloneDialog.vue, Compare.vue) already exist; this change focuses solely on UI integration and user interaction flows.

## Architecture Decisions

### 1. Multi-Selection State Management

**Decision**: Use component-level reactive state with `ref()` instead of Pinia store.

**Rationale**:
- Selection state is transient and page-specific
- No need to persist across navigation or components
- Simpler implementation without store boilerplate
- Follows existing pattern in index.vue/IndexRefactored.vue

**Implementation**:
```javascript
const selectedPlans = ref([])  // Array of plan IDs

const handleSelectPlan = (planId) => {
  const index = selectedPlans.value.indexOf(planId)
  if (index > -1) {
    selectedPlans.value.splice(index, 1)  // Deselect
  } else {
    selectedPlans.value.push(planId)  // Select
  }
}
```

**Alternative Considered**: Pinia store for selection state
- **Rejected**: Adds unnecessary complexity for simple, page-local state

### 2. Button Placement Strategy

**Decision**: Add clone and compare buttons to header action area, with optional action menu integration.

**Rationale**:
- Header buttons provide primary, always-visible access
- Consistent with existing "新建方案" and "导入装箱清单" buttons
- Action menu provides contextual secondary access
- Follows established UI patterns in the application

**Layout**:
```
Header Actions:
[新建方案] [导入装箱清单] [复制方案] [比较方案] [回收站]
```

**Alternative Considered**: Only action menu integration
- **Rejected**: Less discoverable, requires expanding menu per plan

### 3. Query Parameter Approach for Compare Navigation

**Decision**: Use query parameters `?source=X&target=Y` instead of route params `/compare/:sourceId/:targetId`.

**Rationale**:
- More flexible for optional parameters
- Easier to construct URLs programmatically
- Consistent with common web application patterns
- Simpler route configuration

**Implementation**:
```javascript
router.push({
  path: '/packing-plans/compare',
  query: {
    source: selectedPlans.value[0],
    target: selectedPlans.value[1]
  }
})
```

**Alternative Considered**: Route parameters
- **Rejected**: Less flexible, more complex route configuration

### 4. Clone Dialog Integration Pattern

**Decision**: Use existing CloneDialog component with v-model and event-based communication.

**Rationale**:
- CloneDialog already exists and is well-tested
- v-model pattern is Vue 3 standard for dialog visibility
- Event-based success handling is clean and decoupled
- No need to rebuild or modify core dialog logic

**Implementation**:
```vue
<CloneDialog
  v-model:visible="showCloneDialog"
  :plan="selectedPlanForClone"
  @success="handleCloneSuccess"
/>
```

**Alternative Considered**: Inline modal without component
- **Rejected**: Duplicates existing tested component

## Component Structure

### Updated index.vue/IndexRefactored.vue

**New State**:
- `selectedPlans: Ref<number[]>` - Array of selected plan IDs
- `showCloneDialog: Ref<boolean>` - Clone dialog visibility
- `selectedPlanForClone: Ref<Plan | null>` - Plan to clone

**New Computed**:
- `isCloneEnabled: ComputedRef<boolean>` - True when exactly 1 plan selected
- `isCompareEnabled: ComputedRef<boolean>` - True when exactly 2 plans selected
- `selectionCount: ComputedRef<number>` - Number of selected plans

**New Methods**:
- `handleSelectPlan(planId)` - Toggle plan selection
- `handleSelectAll()` - Select/deselect all visible plans
- `clearSelection()` - Clear all selections
- `handleCloneClick()` - Open clone dialog for selected plan
- `handleCompareClick()` - Navigate to compare with selected plans
- `handleCloneSuccess(newPlan)` - Refresh list after successful clone

### Updated Compare.vue

**New Functionality**:
- Read `route.query.source` and `route.query.target` on mount
- Auto-populate select dropdowns if query params present
- Auto-trigger `loadComparison()` if both params valid
- Add "返回列表" navigation button

**Implementation**:
```javascript
onMounted(async () => {
  await loadPlans()

  // Auto-load from query params
  const { source, target } = useRoute().query
  if (source && target) {
    sourceId.value = parseInt(source)
    targetId.value = parseInt(target)
    await loadComparison()
  }
})
```

## User Interaction Flows

### Flow 1: Clone Single Plan

```
1. User views plan list
2. User clicks checkbox to select one plan
3. "复制方案" button becomes enabled
4. User clicks "复制方案" button
5. CloneDialog opens with source plan info
6. User enters new plan name and selects target project
7. User clicks "确认克隆"
8. API call to /api/packing-plans/{id}/clone
9. Success message displayed
10. Dialog closes
11. Plan list refreshes with new cloned plan
12. Selection cleared
```

### Flow 2: Compare Two Plans

```
1. User views plan list
2. User clicks checkboxes to select two plans
3. "比较方案" button becomes enabled
4. Selection counter shows "已选择 2 个方案，可进行比较"
5. User clicks "比较方案" button
6. Navigation to /packing-plans/compare?source=X&target=Y
7. Compare view loads with pre-selected plans
8. Comparison data auto-loads and displays
```

### Flow 3: Clone from Action Menu

```
1. User views plan list
2. User expands action menu for specific plan
3. User clicks "复制" action
4. CloneDialog opens (same as Flow 1 from step 5)
```

## Visual Design Specifications

### Selection Visual Feedback

**Selected Row Styling**:
```css
.selected-row {
  background-color: #e3f2fd;
  border-left: 4px solid #2196f3;
}
```

**Checkbox Column**:
- Width: 60px
- Header: Select-all checkbox + label
- Body: Individual checkboxes aligned center

**Selection Counter Badge**:
```css
.selection-counter {
  display: inline-block;
  padding: 4px 12px;
  background: #e3f2fd;
  border-radius: 16px;
  color: #1976d2;
  font-size: 14px;
  margin-left: 12px;
}

.selection-counter.ready-to-compare {
  background: #c8e6c9;
  color: #2e7d32;
}
```

### Button States

**Clone Button**:
- Enabled: Primary blue (when 1 plan selected)
- Disabled: Gray (when 0 or >1 plans selected)
- Loading: Spinner icon (during API call)

**Compare Button**:
- Enabled: Success green (when exactly 2 plans selected)
- Disabled: Gray (when ≠ 2 plans selected)
- Tooltip on disabled: "请选择2个方案进行比较"

## Error Handling Strategy

### Clone Errors

**Validation Errors (400)**:
- Display field-specific errors inline in dialog
- Keep dialog open for correction
- Highlight invalid fields

**Duplicate Name Error**:
```javascript
if (error.response?.status === 400 &&
    error.response.data?.detail?.includes('already exists')) {
  ElMessage.error('方案名称已存在，请使用其他名称')
}
```

**Network Errors (500, timeout)**:
- Display generic error message
- Provide retry option
- Log detailed error to console

### Compare Errors

**Invalid Plan IDs**:
- Check plan existence before navigation
- Show error if plan deleted between selection and navigation
- Fallback to manual selection in Compare view

**API Errors**:
- Display error message in Compare view
- Keep plan selectors visible for retry
- Allow user to select different plans

## Performance Considerations

### Selection State Updates

**Optimization**: Use array operations efficiently
```javascript
// Efficient single operation
selectedPlans.value = selectedPlans.value.filter(id => id !== planId)

// Avoid: Multiple reactive updates
```

**Batch Updates**: For select-all, use single array assignment
```javascript
selectedPlans.value = filteredPlans.value.map(p => p.id)
```

### Compare Navigation

**Lazy Loading**: Only load comparison data after navigation
- Don't pre-load in list view
- Let Compare view handle data fetching

**Query Param Optimization**: Use integer IDs directly
```javascript
// Good
{ source: 123, target: 456 }

// Avoid: Stringification unless necessary
{ source: '123', target: '456' }
```

## Testing Strategy

### Unit Test Focus

**Selection Logic**:
- Test `handleSelectPlan()` for toggle behavior
- Test `handleSelectAll()` for batch selection
- Test selection state during filtering

**Button Enable Logic**:
- Test `isCloneEnabled` for exactly 1 selection
- Test `isCompareEnabled` for exactly 2 selections

### Integration Test Focus

**Clone Workflow**:
- Full flow from button click to list refresh
- Error handling scenarios
- Dialog close behavior

**Compare Workflow**:
- Navigation with query params
- Auto-load in Compare view
- Back navigation

### E2E Test Scenarios

1. Select plan → Clone → Verify new plan appears
2. Select 2 plans → Compare → Verify comparison displays
3. Error scenarios → Verify graceful handling

## Rollout Plan

### Phase 1: Multi-Selection Infrastructure (index.vue)
- Add checkbox column
- Implement selection state management
- Add visual feedback
- **Verification**: Selection works, state updates correctly

### Phase 2: Clone Integration (index.vue)
- Add clone button
- Integrate CloneDialog
- Handle success callback
- **Verification**: Clone workflow complete

### Phase 3: Compare Integration (index.vue)
- Add compare button
- Implement navigation
- **Verification**: Navigation works with correct params

### Phase 4: Compare View Enhancements
- Add query param handling
- Auto-load comparison
- Add back navigation
- **Verification**: Auto-load works from navigation

### Phase 5: IndexRefactored.vue (if needed)
- Replicate all features in refactored version
- Ensure feature parity
- **Verification**: Both implementations work identically

### Phase 6: Polish and Testing
- Add tooltips and visual polish
- Comprehensive testing
- Bug fixes and refinement
- **Verification**: All scenarios pass testing

## Future Enhancements

### Potential Future Features

1. **Bulk Clone**: Clone multiple plans at once
2. **Compare >2 Plans**: Multi-way comparison view
3. **Comparison History**: Save and recall past comparisons
4. **Quick Compare**: Right-click menu for fast comparison
5. **Keyboard Shortcuts**: Ctrl+C to clone, Ctrl+D to compare

These are out of scope for this change but documented for future consideration.

## Dependencies

### External Dependencies
- Element Plus (already in use)
- Vue Router (already in use)
- Existing backend APIs (already implemented)

### Internal Dependencies
- CloneDialog.vue component (exists)
- Compare.vue component (exists)
- packingPlanApi service (exists)

### No New Dependencies Required
This change uses only existing dependencies and components.

## Risks and Mitigation

### Risk: Selection State Complexity
**Mitigation**: Keep state simple with array of IDs, comprehensive testing

### Risk: Query Parameter Edge Cases
**Mitigation**: Validate all inputs, handle missing/invalid params gracefully

### Risk: Concurrent User Modifications
**Mitigation**: Check plan existence before operations, handle 404 errors

### Risk: Browser Back Button Behavior
**Mitigation**: Clear selection state on navigation, handle route changes properly

## Success Criteria

1. ✅ Users can select plans using checkboxes
2. ✅ Clone button enables when 1 plan selected
3. ✅ Compare button enables when 2 plans selected
4. ✅ CloneDialog opens and creates new plans successfully
5. ✅ Compare view auto-loads with query parameters
6. ✅ All error scenarios handled gracefully
7. ✅ Visual feedback is clear and helpful
8. ✅ Performance is acceptable (no lag on selection)
9. ✅ Code is maintainable and well-tested

## Conclusion

This design provides a comprehensive, user-friendly integration of clone and compare features into the packing plans list interface. By leveraging existing components and following established patterns, we minimize risk and complexity while delivering valuable functionality to users.

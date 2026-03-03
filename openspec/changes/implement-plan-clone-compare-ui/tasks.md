# Implementation Tasks for Plan Clone and Compare UI

## 1. Multi-Selection Infrastructure

- [ ] 1.1 Add checkbox column to plan table
  - Add checkbox column as first column in both index.vue and IndexRefactored.vue
  - Add header checkbox for select-all functionality
  - Style checkboxes for visibility and usability

- [ ] 1.2 Implement selection state management
  - Add `selectedPlans` reactive array to track selected plan IDs
  - Add `handleSelectPlan(planId)` method to toggle selection
  - Add `handleSelectAll()` method for header checkbox
  - Add `clearSelection()` method to reset selection state

- [ ] 1.3 Add visual feedback for selected rows
  - Apply `selected-row` class to selected plan rows
  - Add selection counter badge showing "已选择 X 个方案"
  - Update row styling to clearly indicate selection state

## 2. Clone Button Integration

- [ ] 2.1 Add clone button to header actions
  - Add "复制方案" button to header action buttons
  - Position after "新建方案" and "导入装箱清单" buttons
  - Disable when no plan is selected
  - Enable when exactly 1 plan is selected

- [ ] 2.2 Integrate CloneDialog component
  - Import CloneDialog component in index.vue/IndexRefactored.vue
  - Add CloneDialog to template with v-model for visibility
  - Add `showCloneDialog` ref to control dialog visibility
  - Add `selectedPlanForClone` ref to pass to CloneDialog

- [ ] 2.3 Implement clone button click handler
  - Add `handleCloneClick()` method
  - Set `selectedPlanForClone` to currently selected plan
  - Open CloneDialog by setting `showCloneDialog = true`

- [ ] 2.4 Handle clone success callback
  - Listen to CloneDialog `@success` event
  - Refresh plan list after successful clone
  - Show success notification
  - Clear selection state

- [ ] 2.5 Add clone action to expanded action menu
  - Add "复制" button to expanded actions in action menu
  - Use same handler as header clone button
  - Show for all plans regardless of status

## 3. Compare Button Integration

- [ ] 3.1 Add compare button to header actions
  - Add "比较方案" button to header action buttons
  - Disable when selection count !== 2
  - Enable when exactly 2 plans selected
  - Add tooltip: "请选择2个方案进行比较" when disabled

- [ ] 3.2 Implement compare button click handler
  - Add `handleCompareClick()` method
  - Validate exactly 2 plans selected
  - Extract first and second plan IDs from `selectedPlans`
  - Navigate to `/packing-plans/compare` with query params

- [ ] 3.3 Add compare action to expanded action menu
  - Add "与此方案比较" action when 1 other plan is already selected
  - Pre-select both plans and navigate to compare view
  - Show action only when another plan is selected

## 4. Compare View Query Parameter Handling

- [ ] 4.1 Update Compare.vue to accept query parameters
  - Import `useRoute` from vue-router
  - Read `source` and `target` from `route.query` on mount
  - Set `sourceId` and `targetId` from query params
  - Auto-trigger comparison if both params present

- [ ] 4.2 Add auto-load on mount with query params
  - Check for query params in `onMounted` hook
  - If both source and target present, call `loadComparison()` automatically
  - Show loading state during auto-load

- [ ] 4.3 Add navigation back button
  - Add "返回列表" button to Compare.vue header
  - On click, navigate back to `/packing-plans`
  - Clear any query parameters

## 5. Visual Feedback and User Guidance

- [ ] 5.1 Add selection counter badge
  - Display counter badge when plans are selected
  - Show "已选择 X 个方案" for any selection
  - Show "已选择 2 个方案，可进行比较" when exactly 2 selected
  - Position badge near header or selection actions

- [ ] 5.2 Add button tooltips
  - Add tooltip to clone button: "复制选中的方案"
  - Add tooltip to compare button (disabled): "请选择2个方案进行比较"
  - Add tooltip to compare button (enabled): "比较选中的两个方案"
  - Use Element Plus Tooltip component

- [ ] 5.3 Add loading states
  - Show loading spinner on clone button during API call
  - Disable all selection controls during clone operation
  - Show loading state in Compare view during auto-load

## 6. Error Handling

- [ ] 6.1 Handle clone errors gracefully
  - Catch API errors in clone handler
  - Display user-friendly error messages
  - Keep dialog open for user to correct errors
  - Handle specific error codes (400, 404, 500)

- [ ] 6.2 Handle compare navigation errors
  - Validate plan IDs before navigation
  - Handle case where selected plans no longer exist
  - Show error message if navigation fails
  - Provide fallback to manual selection in Compare view

- [ ] 6.3 Handle edge cases
  - Empty plan list: disable all selection features
  - Single plan available: disable compare, allow clone
  - Filter applied: maintain selection state correctly
  - Deleted plan in selection: automatically deselect

## 7. IndexRefactored.vue Integration (Alternative Implementation)

- [ ] 7.1 Implement same features in IndexRefactored.vue
  - Follow same pattern as index.vue
  - Use composable pattern for selection state
  - Create `useMultiSelection` composable if needed
  - Ensure feature parity with index.vue

## 8. Router Configuration

- [ ] 8.1 Verify compare route exists
  - Check `/packing-plans/compare` route in router/index.js
  - Ensure route component points to Compare.vue
  - Verify route accepts query parameters

- [ ] 8.2 Add route navigation guards if needed
  - Validate query parameters in beforeEnter guard
  - Redirect to list if invalid params provided

## 9. Testing and Validation

- [ ] 9.1 Test multi-selection functionality
  - Test individual checkbox selection
  - Test select-all checkbox
  - Test selection state during filtering
  - Test selection counter accuracy

- [ ] 9.2 Test clone functionality
  - Test clone button enable/disable logic
  - Test CloneDialog integration
  - Test successful clone workflow
  - Test clone error handling
  - Test clone from action menu

- [ ] 9.3 Test compare functionality
  - Test compare button enable/disable logic
  - Test navigation with query parameters
  - Test auto-load in Compare view
  - Test compare from action menu
  - Test compare error scenarios

- [ ] 9.4 Test edge cases
  - Empty plan list
  - Single plan available
  - All plans selected
  - Selection with filters applied
  - Concurrent user modifications

## 10. Code Review and Refinement

- [ ] 10.1 Review code quality
  - Ensure consistent coding style
  - Follow Vue 3 Composition API best practices
  - Use Element Plus components correctly
  - Maintain accessibility standards

- [ ] 10.2 Performance optimization
  - Optimize selection state updates
  - Minimize unnecessary re-renders
  - Use computed properties where appropriate

- [ ] 10.3 Documentation updates
  - Update CLAUDE.md with new features
  - Add inline code comments for complex logic
  - Document component props and events

## Implementation Notes

**Dependencies**:
- Tasks 2.x depend on task 1.x (selection infrastructure must exist)
- Tasks 3.x depend on task 1.x (selection infrastructure must exist)
- Task 4.x depends on task 3.x (compare navigation must trigger params)
- Task 9.x depends on all implementation tasks

**Parallelizable Work**:
- Tasks 1.x, 2.x, and 3.x can be developed in parallel after understanding requirements
- Task 4.x can be developed independently
- Task 7.x can be developed in parallel with tasks 1-6

**Priority Order**:
1. Multi-selection infrastructure (1.x) - Foundation for both features
2. Clone button integration (2.x) - Simpler, single-plan operation
3. Compare button integration (3.x) - Builds on selection infrastructure
4. Compare view enhancements (4.x) - Completes the workflow
5. Visual feedback (5.x) - Enhances user experience
6. Error handling (6.x) - Ensures robustness
7. Testing (9.x) - Validates everything works

**Risk Areas**:
- Selection state management complexity - careful state synchronization needed
- Query parameter handling - ensure proper encoding/decoding
- Route navigation edge cases - handle browser back/forward correctly
- Concurrent modifications - handle real-time plan changes gracefully

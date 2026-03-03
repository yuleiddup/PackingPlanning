# Implement Frontend UI for Plan Clone and Compare Features

## Why

The backend APIs for plan cloning and comparison are already implemented, and the frontend components (CloneDialog.vue, Compare.vue) exist but are not integrated into the main packing plans interface. Users currently cannot access these features through the UI because:

1. There are no buttons in the packing plans list to trigger clone functionality
2. There is no navigation or button to access the comparison view
3. Users cannot select multiple plans for comparison

This change will complete the frontend implementation by integrating existing components into the user workflow.

## What Changes

- **Add Clone Button**: Add a "复制方案" (Clone Plan) button to the packing plans list page header or action menu
- **Integrate CloneDialog**: Connect the CloneDialog component to the clone button click event
- **Add Compare Button**: Add a "比较方案" (Compare Plans) button that activates when 2 plans are selected
- **Multi-Selection Support**: Add checkbox-based multi-selection capability to the plan list table
- **Navigation to Compare View**: Navigate to `/packing-plans/compare` with pre-selected plan IDs
- **Action Menu Integration**: Add clone and compare actions to the expanded action menu for individual plans

## Impact

### Affected Specs
- `plan-ui-integration` - NEW: Frontend UI integration for clone and compare features
- `packing-plan-management` - MODIFIED: Enhanced with clone and compare UI controls

### Affected Code
- Frontend:
  - `frontend/src/views/PackingPlans/index.vue` - Add clone/compare buttons and multi-selection
  - `frontend/src/views/PackingPlans/IndexRefactored.vue` - Add clone/compare buttons (refactored version)
  - `frontend/src/views/PackingPlans/Compare.vue` - Accept query parameters for pre-selected plans
  - `frontend/src/router/index.js` - Ensure compare route exists and handles query params

### User Workflow
1. **Clone Single Plan**: User selects one plan → clicks "复制方案" button → CloneDialog opens → fills form → confirms → new plan created
2. **Compare Two Plans**: User selects two plans using checkboxes → clicks "比较方案" button → navigates to Compare view with both plans pre-selected → sees side-by-side comparison

### Database Impact
- No database changes required
- Uses existing clone and compare backend APIs

## Technical Approach

### Multi-Selection Implementation
- Add `selectedPlans` array to track selected plan IDs
- Add checkbox column to plan table
- Update selection state on checkbox change
- Enable/disable compare button based on selection count (must be exactly 2)

### Clone Button Integration
- Add "复制方案" button to header actions (always visible)
- Alternatively, add to expanded action menu (per-plan action)
- On click, open CloneDialog with selected plan as source
- On success, refresh plan list and show success message

### Compare Button Integration
- Add "比较方案" button to header actions
- Enable only when exactly 2 plans selected
- On click, navigate to `/packing-plans/compare?source={id1}&target={id2}`
- Compare view reads query params and auto-loads comparison

### Error Handling
- Validate plan selection before showing clone dialog
- Show warning if trying to compare with less than or more than 2 plans
- Handle API errors gracefully with user-friendly messages

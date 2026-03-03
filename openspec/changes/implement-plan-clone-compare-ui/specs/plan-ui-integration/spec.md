# Plan UI Integration Spec

## ADDED Requirements

### Requirement: Clone Plan UI Button Integration
The system SHALL provide a "复制方案" (Clone Plan) button in the packing plans list page that opens a CloneDialog component allowing users to create a copy of an existing plan with all its containers and materials.

#### Scenario: User clicks clone button for single selected plan
**Given** the user is viewing the packing plans list page
**And** one plan is selected
**When** the user clicks the "复制方案" (Clone Plan) button in the header
**Then** the CloneDialog component opens
**And** the dialog displays source plan information (plan_code, plan_name)
**And** the dialog has a form with fields: new_plan_name, target_project_id
**And** the dialog shows explanatory text about what will be cloned

#### Scenario: User clones plan successfully
**Given** the CloneDialog is open with a source plan
**When** the user enters a new plan name
**And** selects a target project
**And** clicks "确认克隆" (Confirm Clone)
**Then** the backend clone API is called with correct parameters
**And** a success message displays: "克隆成功！已创建新方案：{plan_code}"
**And** the dialog closes
**And** the plan list refreshes to show the new plan

#### Scenario: User clones plan with validation errors
**Given** the CloneDialog is open
**When** the user clicks "确认克隆" without entering required fields
**Then** validation error messages appear for missing fields
**And** the dialog remains open
**And** no API call is made

#### Scenario: Clone button in action menu
**Given** the user is viewing the packing plans list
**When** the user expands the action menu for a specific plan
**Then** a "复制" (Clone) action button is visible
**When** the user clicks the clone action
**Then** the CloneDialog opens with that plan as the source

### Requirement: Compare Plans UI Button Integration
The system SHALL provide a "比较方案" (Compare Plans) button that becomes enabled when exactly two plans are selected, and SHALL navigate to the comparison view with pre-selected plan IDs when clicked.

#### Scenario: User selects plans for comparison using checkboxes
**Given** the user is viewing the packing plans list page
**When** the user clicks checkboxes to select plans
**Then** the selected plan IDs are tracked in `selectedPlans` array
**And** the checkbox visual state updates to show selection
**And** the "比较方案" button state updates based on selection count

#### Scenario: Compare button enabled only for exactly 2 plans
**Given** the user is on the packing plans list page
**When** fewer than 2 plans are selected
**Then** the "比较方案" button is disabled
**When** exactly 2 plans are selected
**Then** the "比较方案" button is enabled
**When** more than 2 plans are selected
**Then** the "比较方案" button is disabled
**And** a tooltip shows "请选择2个方案进行比较"

#### Scenario: User navigates to compare view with pre-selected plans
**Given** the user has selected exactly 2 plans
**When** the user clicks the "比较方案" button
**Then** the app navigates to `/packing-plans/compare`
**And** query parameters include `source={firstPlanId}&target={secondPlanId}`
**And** the Compare view auto-loads with the selected plans
**And** the comparison data displays immediately

#### Scenario: Compare view reads query parameters on mount
**Given** the Compare view is mounted
**When** query parameters contain `source` and `target` plan IDs
**Then** the source and target select dropdowns are pre-populated
**And** the comparison loads automatically
**And** the comparison results display without additional user action

#### Scenario: User accesses compare from action menu
**Given** the user is viewing the packing plans list
**When** the user selects one plan using checkbox
**And** expands another plan's action menu
**Then** a "与此方案比较" action is visible
**When** the user clicks this action
**Then** both plans are selected for comparison
**And** navigation to compare view occurs with both plan IDs

### Requirement: Multi-Selection Capability
The system SHALL provide checkbox-based multi-selection functionality in the plan list table, allowing users to select one or more plans for batch operations including comparison.

#### Scenario: Checkbox column appears in plan table
**Given** the user is viewing the packing plans list
**Then** a checkbox column appears as the first column
**And** each plan row has a checkbox
**And** a header checkbox allows select-all functionality

#### Scenario: User selects individual plans
**Given** the packing plans list is displayed
**When** the user clicks a plan's checkbox
**Then** the checkbox shows checked state
**And** the plan ID is added to `selectedPlans` array
**And** the row visual state changes to indicate selection
**When** the user clicks the checkbox again
**Then** the checkbox shows unchecked state
**And** the plan ID is removed from `selectedPlans` array

#### Scenario: User selects all plans
**Given** the packing plans list is displayed
**When** the user clicks the header "select all" checkbox
**Then** all visible plan checkboxes become checked
**And** all visible plan IDs are added to `selectedPlans` array
**When** the user clicks the header checkbox again
**Then** all checkboxes become unchecked
**And** `selectedPlans` array is cleared

#### Scenario: Selection state persists during filtering
**Given** the user has selected 2 plans
**When** the user applies a search filter
**Then** selected plans remain selected if they match the filter
**And** selected plans not matching the filter remain in `selectedPlans` array
**And** the compare button remains enabled if 2 plans are still selected

### Requirement: Navigation and Routing
The system SHALL support navigation from the packing plans list to the comparison view using query parameters to pass selected plan IDs, and the Compare view SHALL automatically load comparison data when query parameters are present.

#### Scenario: Compare route accepts query parameters
**Given** the route `/packing-plans/compare` is configured
**When** the URL includes query params `?source=123&target=456`
**Then** the Compare component receives these params
**And** the params are accessible via `useRoute().query`

#### Scenario: User navigates back from compare view
**Given** the user is viewing the comparison results
**When** the user clicks browser back button or "返回" button
**Then** the app navigates back to the packing plans list
**And** previous selection state is cleared
**And** the plan list shows the current state

### Requirement: Visual Feedback and User Guidance
The system SHALL provide clear visual feedback including loading states, selection counters, tooltips, and distinct styling for selected rows to guide users through clone and compare operations.

#### Scenario: Clone button shows loading state
**Given** the CloneDialog is open
**When** the user clicks "确认克隆"
**And** the API request is in progress
**Then** the confirm button shows loading state
**And** the button is disabled
**And** the user cannot close the dialog

#### Scenario: Selected plans visual indicator
**Given** plans are selected via checkboxes
**Then** selected plan rows have distinct background color or border
**And** a selection counter shows "已选择 X 个方案"
**When** exactly 2 plans are selected
**Then** the counter shows "已选择 2 个方案，可进行比较"

#### Scenario: Button tooltips provide guidance
**Given** the user hovers over the "比较方案" button
**When** the button is disabled
**Then** a tooltip appears explaining "请选择2个方案进行比较"
**When** the button is enabled
**Then** a tooltip appears with "比较选中的两个方案"

### Requirement: Error Handling and Edge Cases
The system SHALL handle all error conditions gracefully, including API failures, validation errors, deleted plans, and empty lists, by displaying user-friendly error messages and maintaining a usable UI state.

#### Scenario: Clone fails due to duplicate name
**Given** the CloneDialog is open
**When** the user enters a plan name that already exists
**And** clicks "确认克隆"
**Then** the API returns a 400 error
**And** an error message displays: "方案名称已存在，请使用其他名称"
**And** the dialog remains open for correction

#### Scenario: Compare fails due to deleted plan
**Given** the user has selected 2 plans for comparison
**When** one plan is deleted by another user before navigation
**And** the user clicks "比较方案"
**Then** the Compare view loads
**And** an error message displays: "方案不存在或已被删除"
**And** the user can select different plans

#### Scenario: No plans available for selection
**Given** the packing plans list is empty
**Then** the "比较方案" button is disabled
**And** checkboxes are not shown
**And** a message displays: "暂无可用方案"

## MODIFIED Requirements

None - This is a new capability being added to the existing packing plan management system.

## REMOVED Requirements

None - No existing functionality is being removed.

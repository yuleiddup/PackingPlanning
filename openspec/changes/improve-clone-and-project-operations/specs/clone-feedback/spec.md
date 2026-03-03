# Clone User Feedback Enhancement Spec

## ADDED Requirements

### Requirement: Clone operations SHALL have extended timeout configuration
The system SHALL configure clone API requests with an extended timeout of 5 minutes to accommodate long-running operations, while maintaining the standard 10-second timeout for other operations.

#### Scenario: Clone request with extended timeout
**Given** a user initiates a clone operation
**When** the frontend makes the clone API request
**Then** the request SHALL have a timeout of 300 seconds (5 minutes)
**And** other API requests SHALL continue to use the default 10-second timeout
**And** the timeout SHALL be configured per-request, not globally

#### Scenario: No timeout warning for clone operations
**Given** a clone operation is in progress for 30 seconds
**When** the operation is still running
**Then** the system SHALL NOT display a timeout warning message
**And** the loading indicator SHALL continue to show
**And** the user SHALL NOT see any error messages

#### Scenario: Actual timeout after 5 minutes
**Given** a clone operation has been running for 5 minutes
**When** the request exceeds the 300-second timeout
**Then** the system SHALL display an error message: "克隆操作超时，但可能仍在后台执行。请稍后刷新查看结果。"
**And** the dialog SHALL remain open
**And** the user SHALL be able to retry or cancel

### Requirement: System SHALL show modal success dialog with detailed clone results
After a successful clone operation, the system SHALL display a modal dialog that shows detailed statistics and requires user acknowledgment before closing.

#### Scenario: Display clone success dialog with statistics
**Given** a clone operation completes successfully
**When** the API returns the clone result
**Then** the system SHALL display a modal alert dialog
**And** the dialog SHALL show the new plan code
**And** the dialog SHALL show the new plan name
**And** the dialog SHALL show the number of containers cloned
**And** the dialog SHALL show the number of materials cloned
**And** the dialog SHALL show the number of assignments cloned
**And** the dialog SHALL have a title "克隆完成"
**And** the dialog SHALL have a "确定" button

#### Scenario: User acknowledges clone success
**Given** the clone success dialog is displayed
**When** the user clicks the "确定" button
**Then** the clone dialog SHALL close
**And** the plan list SHALL refresh automatically
**And** the new cloned plan SHALL appear in the list
**And** any selected plans SHALL be cleared
**And** the user SHALL see the updated plan list

#### Scenario: Clone success dialog prevents accidental dismissal
**Given** the clone success dialog is displayed
**When** the user clicks outside the dialog
**Then** the dialog SHALL NOT close
**And** the user MUST click the "确定" button to close
**And** this ensures the user sees the clone results

### Requirement: System SHALL show progress indicator during clone operations
The clone dialog SHALL display a loading overlay with descriptive text to inform users that the operation is in progress and may take time.

#### Scenario: Show loading overlay during clone
**Given** a user clicks "确认克隆"
**When** the clone operation starts
**Then** the dialog SHALL display a loading overlay
**And** the loading text SHALL say "正在克隆方案，这可能需要几分钟..."
**And** the user SHALL NOT be able to interact with the form
**And** the "确认克隆" button SHALL show a loading spinner

#### Scenario: Hide loading overlay after completion
**Given** the clone operation completes (success or failure)
**When** the API request finishes
**Then** the loading overlay SHALL be removed
**And** the form SHALL become interactive again
**And** the "确认克隆" button SHALL return to normal state

### Requirement: System SHALL handle clone errors with clear feedback
Clone operation failures SHALL display appropriate error messages with detailed information to help users understand and resolve issues.

#### Scenario: Display clone validation errors
**Given** the clone request fails with validation errors (HTTP 422)
**When** the error response contains field-level validation details
**Then** the system SHALL extract the validation error messages
**And** SHALL display each field error clearly
**And** SHALL keep the clone dialog open for correction
**And** SHALL NOT close the dialog automatically

#### Scenario: Display clone server errors
**Given** the clone operation fails with a server error (HTTP 500)
**When** the error response contains an error detail
**Then** the system SHALL display the error message from the server
**And** SHALL prefix it with "克隆失败："
**And** SHALL show the message with `duration: 0` (manual dismiss)
**And** SHALL provide a close button for the user

#### Scenario: Display clone network errors
**Given** the clone request fails due to network issues
**When** no response is received from the server
**Then** the system SHALL display "克隆失败：网络连接失败"
**And** SHALL suggest the user check their connection
**And** SHALL keep the clone dialog open for retry

## MODIFIED Requirements

### Requirement: Clone success message SHALL display in modal dialog instead of auto-dismiss toast
Previously, the clone success message displayed for 3 seconds and auto-dismissed. Now it SHALL display in a modal dialog requiring user acknowledgment with detailed statistics.

#### Scenario: Modal dialog replaces auto-dismiss toast message
**Given** a clone operation completes successfully
**When** the success response is received
**Then** the system SHALL NOT display an auto-dismissing ElMessage toast
**And** SHALL display a modal ElMessageBox.alert dialog instead
**And** the dialog SHALL remain visible until user clicks "确定"
**And** the dialog SHALL show detailed clone statistics
**And** the previous 3-second auto-dismiss behavior SHALL be removed

## REMOVED Requirements

None - All existing functionality is preserved, only enhanced.

# Project Save Operation Fix Spec

## ADDED Requirements

### Requirement: Project update operations SHALL successfully persist changes to the database
The system SHALL ensure that when a user edits and saves a project, all changes are correctly sent to the backend, validated, and persisted to the database with appropriate success feedback.

#### Scenario: Successfully update project information
**Given** a user is editing an existing project
**When** the user modifies project fields (name, code, factory, description)
**And** clicks the "保存" button
**Then** the system SHALL send a PUT request to `/api/projects/{id}`
**And** the request body SHALL contain all modified fields
**And** the backend SHALL validate and update the project record
**And** the system SHALL display "项目保存成功" message
**And** the project list SHALL refresh to show updated data
**And** the edit dialog SHALL close

#### Scenario: Display validation errors during project update
**Given** a user is editing a project
**When** the user enters invalid data (e.g., empty required fields)
**And** clicks the "保存" button
**Then** the system SHALL send the update request
**And** the backend SHALL return HTTP 422 with validation errors
**And** the system SHALL display each validation error clearly
**And** the edit dialog SHALL remain open for correction
**And** invalid fields SHALL be highlighted

#### Scenario: Handle duplicate project code during update
**Given** a user is editing a project
**When** the user changes the project_code to one that already exists
**And** clicks the "保存" button
**Then** the backend SHALL return HTTP 400 with error "项目编号已存在"
**And** the system SHALL display the error message
**And** the edit dialog SHALL remain open
**And** the user SHALL be able to correct the code

### Requirement: Frontend SHALL convert reactive form data to plain objects before sending
The system SHALL properly serialize reactive Vue objects (Proxy) to plain JavaScript objects when sending project update requests to prevent serialization issues.

#### Scenario: Convert reactive proxy to plain object
**Given** the project form uses Vue reactive (Proxy)
**When** preparing the update request
**Then** the system SHALL convert the reactive object to a plain object using `toRaw()`
**And** the request body SHALL contain only serializable data
**And** no Proxy metadata SHALL be included in the request

### Requirement: System SHALL provide comprehensive error logging for project save failures
When project save operations fail, the system SHALL log detailed error information to help diagnose and fix issues.

#### Scenario: Log project save errors with details
**Given** a project save operation fails
**When** an error occurs
**Then** the system SHALL log the project ID being saved
**And** SHALL log the request payload (form data)
**And** SHALL log the HTTP status code
**And** SHALL log the response error message
**And** SHALL log the full error object to console
**And** developers SHALL be able to diagnose the issue from logs

### Requirement: Project list SHALL refresh after successful save
After a successful project update, the system SHALL automatically refresh the project list to reflect the changes without requiring manual page reload.

#### Scenario: Auto-refresh project list after save
**Given** a project has been successfully updated
**When** the success message is displayed
**Then** the system SHALL call `loadProjects()` to fetch updated data
**And** the project list SHALL update to show the modified project
**And** the user SHALL see the changes immediately
**And** no manual refresh SHALL be required

## ADDED Requirements (Backend Investigation)

### Requirement: Backend SHALL accept and process project update requests correctly
The backend project update endpoint SHALL properly accept PUT requests, validate data, and update database records.

#### Scenario: Backend accepts valid project update
**Given** a valid PUT request to `/api/projects/{id}`
**When** the request body contains valid project data
**Then** the backend SHALL validate the data using Pydantic schema
**And** SHALL update the project record in the database
**And** SHALL return HTTP 200 with updated project data
**And** the response SHALL include all updated fields

#### Scenario: Backend validates required fields
**Given** a PUT request to `/api/projects/{id}`
**When** required fields are missing or empty
**Then** the backend SHALL return HTTP 422
**And** the response SHALL include field-specific validation errors
**And** each error SHALL specify the field name and error message

#### Scenario: Backend prevents duplicate project codes
**Given** a PUT request attempts to change project_code
**When** the new project_code already exists for another project
**Then** the backend SHALL return HTTP 400
**And** the error message SHALL be "项目编号已存在"
**And** the project SHALL NOT be updated

## MODIFIED Requirements

None - This fixes broken functionality to work as originally intended.

## REMOVED Requirements

None - All existing functionality is preserved.

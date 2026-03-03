## ADDED Requirements

### Requirement: Packing Plan Clone

The system SHALL provide functionality to clone an existing packing plan, creating a complete copy with all materials and containers while allowing customization of basic plan information.

#### Scenario: Successful plan clone

- **WHEN** user selects an existing packing plan and initiates clone operation
- **AND** user provides new plan name and target project
- **THEN** system creates a new packing plan with unique plan_code
- **AND** system copies all containers with identical specifications
- **AND** system copies all material assignments with identical quantities and relationships
- **AND** system creates new materials under the target project if they don't exist
- **AND** new plan status is set to DRAFT
- **AND** created_by is set to current user

#### Scenario: Clone with project-specific material creation

- **WHEN** user clones a plan to a different project
- **AND** target project doesn't have the source plan's materials
- **THEN** system creates copies of all materials under the target project
- **AND** material codes are preserved or adjusted to avoid conflicts
- **AND** new material_assignments reference the newly created project materials

#### Scenario: Clone validation

- **WHEN** user attempts to clone a plan
- **THEN** system validates that plan_code and plan_name are unique
- **AND** system validates that target project exists
- **AND** system prevents cloning if validation fails with clear error messages

#### Scenario: Clone permission check

- **WHEN** user attempts to clone a plan
- **THEN** system verifies user has permission to create plans
- **AND** system verifies user has access to source and target projects
- **AND** system denies operation if permissions are insufficient

### Requirement: Clone Atomicity

The system SHALL ensure clone operations are atomic, preventing partial clones in case of errors.

#### Scenario: Clone transaction rollback

- **WHEN** an error occurs during clone operation
- **THEN** system rolls back all database changes
- **AND** no partial plan, containers, or materials are created
- **AND** user receives descriptive error message
- **AND** system logs the error for debugging

### Requirement: Clone Audit Trail

The system SHALL maintain audit trail for clone operations.

#### Scenario: Clone operation logging

- **WHEN** plan clone operation completes successfully
- **THEN** system records operation in audit log
- **AND** log includes source plan_id, new plan_id, user_id, and timestamp
- **AND** log includes count of cloned containers and materials

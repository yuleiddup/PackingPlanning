# Clone Performance Optimization Spec

## ADDED Requirements

### Requirement: Backend SHALL optimize clone operations using bulk database operations
The system SHALL use bulk insert and bulk query operations when cloning packing plans to significantly reduce database round trips and improve performance by at least 60% for plans with 100+ materials.

#### Scenario: Bulk fetch source materials
**Given** a source packing plan has 100 material assignments
**When** the clone operation begins
**Then** the system SHALL fetch all source materials in a single database query using IN clause
**And** materials SHALL be mapped to a dictionary for O(1) lookup
**And** no more than 1 query SHALL be executed to fetch all materials

#### Scenario: Bulk check existing materials
**Given** source materials have been fetched
**When** checking if materials exist in the database
**Then** the system SHALL query all material codes in a single database query
**And** results SHALL be mapped by material_code for efficient lookup
**And** no more than 1 query SHALL be executed to check existence

#### Scenario: Bulk create new materials
**Given** some materials need to be created
**When** inserting new materials
**Then** the system SHALL collect all materials to create in a list
**And** SHALL use `db.add_all()` to insert all materials in one operation
**And** SHALL execute only 1 flush operation for all materials
**And** SHALL NOT execute individual flushes per material

#### Scenario: Bulk create material assignments
**Given** materials have been created or reused
**When** creating material assignments
**Then** the system SHALL prepare all assignments in a list
**And** SHALL use `db.add_all()` to insert all assignments in one operation
**And** SHALL execute only 1 flush operation for all assignments

#### Scenario: Performance improvement validation
**Given** a packing plan with 100 materials
**When** the clone operation completes
**Then** the total execution time SHALL be at least 60% faster than the previous implementation
**And** the number of database queries SHALL be reduced from O(N) to O(1)
**And** the number of flush operations SHALL be reduced from O(N) to 2-3 total

### Requirement: System SHALL maintain transaction safety during bulk operations
The clone operation SHALL use database transactions to ensure all-or-nothing semantics, rolling back all changes if any error occurs during the bulk operations.

#### Scenario: Successful bulk clone with transaction commit
**Given** all clone operations succeed
**When** all materials and assignments are created
**Then** the system SHALL commit the transaction
**And** all new records SHALL be persisted to the database
**And** the new plan SHALL be fully functional

#### Scenario: Failed bulk clone with transaction rollback
**Given** an error occurs during material or assignment creation
**When** the bulk operation fails
**Then** the system SHALL rollback the entire transaction
**And** no partial data SHALL be left in the database
**And** the source plan SHALL remain unchanged
**And** an HTTP 500 error SHALL be returned with error details

### Requirement: System SHALL log performance metrics for clone operations
The clone service SHALL log execution time, material counts, and query counts to enable performance monitoring and optimization validation.

#### Scenario: Log clone operation metrics
**Given** a clone operation is executing
**When** the operation completes successfully
**Then** the system SHALL log total execution time in seconds
**And** SHALL log number of materials created vs reused
**And** SHALL log number of containers cloned
**And** SHALL log number of assignments created
**And** SHALL log query count for validation purposes

## MODIFIED Requirements

None - This is a performance optimization that doesn't change existing functionality.

## REMOVED Requirements

None - All existing clone functionality is preserved.

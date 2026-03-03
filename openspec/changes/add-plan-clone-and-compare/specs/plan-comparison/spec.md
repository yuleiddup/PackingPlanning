## ADDED Requirements

### Requirement: Plan Comparison View

The system SHALL provide a side-by-side comparison view for two packing plans, displaying materials and containers with visual difference indicators.

#### Scenario: Comparison view initialization

- **WHEN** user selects two packing plans for comparison
- **THEN** system displays plans side-by-side with source plan on left and target plan on right
- **AND** system loads all materials and containers for both plans
- **AND** system displays plan metadata (name, version, project, status) at the top
- **AND** system provides tabs or sections for materials and containers comparison

#### Scenario: Material comparison display

- **WHEN** user views material comparison
- **THEN** system displays materials from both plans in aligned rows
- **AND** system matches materials by material_code or similar identifier
- **AND** system shows material details: code, description, category, quantity
- **AND** system highlights differences in material properties
- **AND** system shows materials unique to each plan

#### Scenario: Container comparison display

- **WHEN** user views container comparison
- **THEN** system displays containers from both plans in aligned rows
- **AND** system matches containers by container_code or sequence
- **AND** system shows container details: code, name, dimensions, weight
- **AND** system highlights differences in container properties
- **AND** system shows containers unique to each plan

### Requirement: Visual Difference Indicators

The system SHALL use color coding and visual markers to indicate differences between compared plans.

#### Scenario: Addition highlighting

- **WHEN** material or container exists only in target plan (right side)
- **THEN** system highlights the row with green background color
- **AND** system displays "NEW" or addition icon
- **AND** corresponding source plan (left side) row shows empty or placeholder

#### Scenario: Deletion highlighting

- **WHEN** material or container exists only in source plan (left side)
- **THEN** system highlights the row with red background color
- **AND** system displays "REMOVED" or deletion icon
- **AND** corresponding target plan (right side) row shows empty or placeholder

#### Scenario: Modification highlighting

- **WHEN** material or container exists in both plans but with different properties
- **THEN** system highlights the row with yellow/orange background color
- **AND** system displays "MODIFIED" or change icon
- **AND** system highlights specific changed fields within the row
- **AND** system shows old and new values for changed fields

#### Scenario: No difference display

- **WHEN** material or container is identical in both plans
- **THEN** system displays row with normal/white background
- **AND** no special indicators are shown

### Requirement: Comparison Editing

The system SHALL allow users to edit unpublished plans during comparison.

#### Scenario: Edit capability check

- **WHEN** user views plan comparison
- **THEN** system enables edit controls only for plans with DRAFT status
- **AND** system disables edit controls for PUBLISHED or ARCHIVED plans
- **AND** system displays edit permission indicators clearly

#### Scenario: Material quantity edit in comparison

- **WHEN** user edits material quantity in DRAFT plan during comparison
- **THEN** system updates the quantity in database
- **AND** system refreshes comparison view to reflect changes
- **AND** system updates difference highlighting if change affects comparison
- **AND** system validates quantity is non-negative

#### Scenario: Container property edit in comparison

- **WHEN** user edits container properties in DRAFT plan during comparison
- **THEN** system updates the container in database
- **AND** system refreshes comparison view to reflect changes
- **AND** system updates difference highlighting if change affects comparison

### Requirement: Comparison Filtering and Navigation

The system SHALL provide filtering and navigation tools for efficient comparison.

#### Scenario: Difference filtering

- **WHEN** user applies "Show only differences" filter
- **THEN** system hides rows where items are identical
- **AND** system shows only additions, deletions, and modifications
- **AND** user can toggle filter on/off

#### Scenario: Search in comparison

- **WHEN** user searches for specific material or container code
- **THEN** system filters comparison view to matching items
- **AND** system maintains difference highlighting for filtered results
- **AND** system shows match count

#### Scenario: Export comparison report

- **WHEN** user requests comparison report export
- **THEN** system generates report in selected format (PDF, Excel)
- **AND** report includes all visible comparisons with color coding
- **AND** report includes summary statistics (total additions, deletions, modifications)

### Requirement: Comparison Performance

The system SHALL ensure comparison operations perform efficiently for large plans.

#### Scenario: Large plan comparison

- **WHEN** comparing plans with more than 1000 materials or containers
- **THEN** system loads comparison within 3 seconds
- **AND** system uses pagination or virtual scrolling for display
- **AND** system provides progress indicator during loading

#### Scenario: Real-time update performance

- **WHEN** user edits item during comparison
- **THEN** system updates view within 500ms
- **AND** system maintains scroll position and context
- **AND** system doesn't cause UI freezing or lag

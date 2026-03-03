## ADDED Requirements

### Requirement: Responsive Panel Layout

The editor SHALL implement a flexible panel layout with draggable splitters that adapts to different screen sizes and user preferences.

#### Scenario: Default panel layout on standard monitor
- **Given** a user opens the plan editor on a 1920x1080 monitor
- **When** the editor loads with default settings
- **Then** the materials panel SHALL occupy 40% of viewport width
- **And** the containers panel SHALL occupy 60% of viewport width
- **And** both panels SHALL have minimum width of 300px

#### Scenario: User adjusting panel sizes
- **Given** the editor with draggable splitter between panels
- **When** the user drags the splitter to resize panels
- **Then** the splitter SHALL move smoothly without lag
- **And** panel sizes SHALL adjust in real-time
- **And** minimum width constraints (300px) SHALL be enforced
- **And** maximum width SHALL not exceed 50% of viewport

#### Scenario: Persisting panel size preferences
- **Given** a user adjusts panel sizes to custom layout
- **When** the user closes and reopens the editor
- **Then** the system SHALL restore previous panel sizes from localStorage
- **And** apply same layout across all plans for that user
- **And** provide "reset to default" option to restore 40/60 split

#### Scenario: Double-click to reset splitter
- **Given** customized panel sizes different from default
- **When** the user double-clicks the splitter
- **Then** the panels SHALL animate back to default 40/60 split
- **And** animation SHALL complete within 200ms
- **And** new sizes SHALL be saved to localStorage

#### Scenario: Responsive behavior on small screens
- **Given** a user opens editor on screen width less than 1024px
- **When** the layout is constrained by screen size
- **Then** the system SHALL switch to single-column stacked layout
- **And** provide tabs or accordion to switch between materials and containers
- **And** maintain full functionality in mobile view

---

### Requirement: Compact Material Card Design

Material list items SHALL use a compact card design that displays essential information efficiently while supporting expansion for details.

#### Scenario: Material card in compact state
- **Given** a material entry in the list
- **When** displayed in default compact mode
- **Then** the card SHALL be 48px in height
- **And** display material code in bold 14px font (primary)
- **And** display truncated material name in 12px font (secondary)
- **And** show quantity badge right-aligned
- **And** show color-coded status indicator (green/orange/gray dot)
- **And** include expand icon on hover

#### Scenario: Text truncation with tooltip
- **Given** a material name longer than available card width
- **When** the text overflows the container
- **Then** the system SHALL truncate text with CSS ellipsis (...)
- **And** show full text in tooltip on hover after 500ms delay
- **And** tooltip SHALL remain visible while cursor over card
- **And** tooltip SHALL dismiss when cursor leaves

#### Scenario: Status indicator color coding
- **Given** materials with different assignment statuses
- **When** displaying status indicators
- **Then** fully assigned materials SHALL show green dot (#67C23A)
- **And** partially assigned materials SHALL show orange dot (#E6A23C)
- **And** unassigned materials SHALL show gray dot (#909399)
- **And** status SHALL update in real-time when assignments change

#### Scenario: Material list in grid view mode
- **Given** user selects grid view mode toggle
- **When** switching from list to grid layout
- **Then** materials SHALL display in 3-column responsive grid
- **And** each card SHALL maintain compact 48px height
- **And** grid SHALL reflow based on panel width
- **And** maintain all compact state information

---

### Requirement: Expandable Material Details

Material cards SHALL support expansion to show detailed information without navigating away from the list.

#### Scenario: Expanding material for details
- **Given** a material card in compact state
- **When** the user clicks the expand icon or card body
- **Then** the card SHALL smoothly expand with 200ms ease transition
- **And** reveal full material name without truncation
- **And** show category and specifications fields
- **And** display list of assigned containers with quantities
- **And** show notes and attachments section

#### Scenario: Single-expand mode
- **Given** one material card already expanded
- **When** the user expands a different material card
- **Then** the system SHALL automatically collapse the previously expanded card
- **And** transitions SHALL be synchronized for smooth UX
- **And** scroll position SHALL adjust to keep new expanded card visible

#### Scenario: Keyboard navigation for expand/collapse
- **Given** a material card has keyboard focus
- **When** the user presses Enter key
- **Then** the card SHALL toggle between expanded and collapsed states
- **And** focus SHALL remain on the card after toggle
- **And** Escape key SHALL collapse expanded card

#### Scenario: Smooth scrolling to expanded item
- **Given** a material card off-screen or partially visible
- **When** the user expands the card programmatically or via search
- **Then** the system SHALL smoothly scroll the card into view
- **And** position the card near top of visible area
- **And** complete scroll animation within 300ms

---

### Requirement: Enhanced Visual Hierarchy

The editor SHALL implement a clear visual hierarchy using typography, color, spacing, and depth to improve information readability.

#### Scenario: Typography scale application
- **Given** material cards and container nodes displaying text
- **When** rendering different information levels
- **Then** primary information (codes, names) SHALL use 14px font-weight 600, color #303133
- **And** secondary information (descriptions, categories) SHALL use 12px font-weight 400, color #606266
- **And** tertiary information (metadata, timestamps) SHALL use 11px font-weight 400, color #909399
- **And** minimum touch target size of 44x44px for interactive elements

#### Scenario: Consistent spacing scale
- **Given** UI components in the editor layout
- **When** applying margins, padding, and gaps
- **Then** the system SHALL use consistent spacing scale: 4px, 8px, 12px, 16px, 24px
- **And** maintain 8px baseline grid alignment
- **And** ensure adequate white space for visual breathing room

#### Scenario: Depth and elevation with shadows
- **Given** interactive cards and panels
- **When** displaying layered UI elements
- **Then** elevated elements SHALL use subtle box-shadow for depth
- **And** hover states SHALL increase elevation slightly
- **And** active/selected states SHALL use stronger shadow
- **And** maintain WCAG contrast requirements

---

### Requirement: Loading States and Progress Indicators

The system SHALL provide clear feedback during asynchronous operations using appropriate loading states and progress indicators.

#### Scenario: Initial page load with skeleton screens
- **Given** a user navigating to plan editor for first time
- **When** initial data is being fetched
- **Then** the system SHALL display skeleton screens with animated gradients
- **And** skeleton structure SHALL match actual content layout
- **And** transition smoothly to real content when loaded
- **And** complete transition within 150ms

#### Scenario: Search operation with inline spinner
- **Given** a user typing in search input with debouncing
- **When** search request is in progress (taking >100ms)
- **Then** the system SHALL display inline spinner in search field
- **And** disable search input during request
- **And** show "Searching..." text for accessibility
- **And** spinner SHALL disappear when results load

#### Scenario: Long-running operation with progress bar
- **Given** an operation expected to take more than 1 second (e.g., bulk import)
- **When** the operation is processing
- **Then** the system SHALL display modal with progress bar
- **And** show percentage complete if available
- **And** provide cancel button for user control
- **And** update progress in real-time without flickering

#### Scenario: Optimistic UI updates for assignments
- **Given** a user assigns material to container via drag-and-drop
- **When** the assignment API request is sent
- **Then** the UI SHALL immediately update to show assignment
- **And** display subtle loading indicator during save
- **And** revert changes with error message if save fails
- **And** retry failed operation with user confirmation

#### Scenario: Toast notifications for operation feedback
- **Given** user completes an operation (save, delete, assign)
- **When** the operation succeeds or fails
- **Then** the system SHALL show toast notification with appropriate icon
- **And** success toasts SHALL auto-dismiss after 3 seconds
- **And** error toasts SHALL remain until user dismisses
- **And** position toasts in top-right corner without blocking content

---

### Requirement: User Customization Options

The editor SHALL provide customization options for user preferences including view modes, panel density, and column visibility.

#### Scenario: View mode toggle (list vs. grid)
- **Given** material panel with view mode toggle buttons
- **When** the user clicks grid view icon
- **Then** the materials SHALL switch from list to 3-column grid layout
- **And** view mode preference SHALL save to localStorage
- **And** all plans SHALL use selected view mode by default
- **And** transition animation SHALL complete within 200ms

#### Scenario: Density settings (compact vs. comfortable)
- **Given** settings panel with density options
- **When** the user selects "comfortable" density
- **Then** material cards SHALL increase to 64px height
- **And** padding and spacing SHALL increase by 4px
- **And** font sizes SHALL remain unchanged
- **And** preference SHALL persist across sessions

#### Scenario: Customizable column visibility
- **Given** material list in table layout mode
- **When** the user opens column settings dialog
- **Then** the system SHALL show checkboxes for each available column
- **And** allow user to toggle visibility of non-essential columns
- **And** maintain at least 3 essential columns (code, name, quantity)
- **And** save column preferences per user

#### Scenario: Settings reset to defaults
- **Given** customized settings for panel sizes, density, and columns
- **When** the user clicks "Reset to Defaults" button
- **Then** the system SHALL confirm before resetting
- **And** restore all settings to system defaults
- **And** clear localStorage preferences
- **And** reload editor with default layout

#### Scenario: Settings export and import
- **Given** fully customized editor settings
- **When** the user exports settings to file
- **Then** the system SHALL generate JSON file with all preferences
- **And** allow user to import settings on different machine
- **And** validate imported settings before applying
- **And** provide clear error messages for invalid imports

---

### Requirement: Keyboard Navigation and Shortcuts

The editor SHALL support comprehensive keyboard navigation and shortcuts for power users.

#### Scenario: Arrow key navigation in materials list
- **Given** a material card with keyboard focus
- **When** the user presses Down arrow key
- **Then** focus SHALL move to next material in list
- **And** scroll container to keep focused item visible
- **And** provide visual focus indicator (2px solid #409EFF border)
- **And** Up arrow key SHALL move focus to previous material

#### Scenario: Keyboard shortcuts for common actions
- **Given** the editor is active with focus
- **When** the user presses keyboard shortcuts
- **Then** `Ctrl+F` SHALL focus search input
- **And** `Ctrl+S` SHALL save current changes
- **And** `Escape` SHALL clear selection or close dialogs
- **And** `Tab` SHALL move focus between panels
- **And** `Ctrl+Z` SHALL undo last action (if implemented)

#### Scenario: Keyboard shortcut reference panel
- **Given** the user wants to learn available shortcuts
- **When** the user presses `?` key
- **Then** the system SHALL display modal with shortcut reference
- **And** group shortcuts by category (navigation, editing, views)
- **And** show OS-specific key combinations (Ctrl/Cmd)
- **And** allow dismissal with Escape key

#### Scenario: Focus trap in modal dialogs
- **Given** a modal dialog is open (settings, confirmations)
- **When** the user navigates with Tab key
- **Then** focus SHALL cycle only within modal elements
- **And** prevent focus from reaching background content
- **And** return focus to trigger element when modal closes

---

### Requirement: Accessibility Compliance (WCAG 2.1 AA)

The editor SHALL meet WCAG 2.1 Level AA accessibility standards for users with disabilities.

#### Scenario: ARIA labels on interactive elements
- **Given** interactive elements (buttons, links, inputs)
- **When** rendering the editor interface
- **Then** all interactive elements SHALL have descriptive ARIA labels
- **And** icon-only buttons SHALL have aria-label attributes
- **And** form inputs SHALL have associated label elements
- **And** complex widgets SHALL use appropriate ARIA roles

#### Scenario: ARIA live regions for dynamic content
- **Given** dynamic content updates (search results, notifications)
- **When** content changes without page reload
- **Then** the system SHALL use aria-live regions to announce changes
- **And** important updates SHALL use aria-live="assertive"
- **And** non-critical updates SHALL use aria-live="polite"
- **And** provide sufficient text descriptions for screen readers

#### Scenario: Color contrast validation
- **Given** all text and interactive elements in the editor
- **When** validating color combinations
- **Then** normal text SHALL have minimum 4.5:1 contrast ratio
- **And** large text (18px+) SHALL have minimum 3:1 contrast ratio
- **And** interactive elements SHALL have minimum 3:1 contrast with background
- **And** no information SHALL be conveyed by color alone

#### Scenario: Focus indicators for keyboard navigation
- **Given** interactive elements receiving keyboard focus
- **When** user navigates with Tab key
- **Then** focused elements SHALL display visible focus indicator
- **And** focus indicator SHALL be 2px solid border in theme color (#409EFF)
- **And** focus outline SHALL not be removed by CSS
- **And** focus indicators SHALL have 3:1 contrast with background

#### Scenario: Screen reader announcements for operations
- **Given** user performs operations (assign, delete, save)
- **When** operations complete successfully or with errors
- **Then** screen readers SHALL announce operation results
- **And** use descriptive text like "Material assigned to Container A"
- **And** error messages SHALL include corrective guidance
- **And** announcements SHALL not interrupt user workflow

#### Scenario: Alternative keyboard interactions for drag-and-drop
- **Given** material assignment using drag-and-drop
- **When** keyboard-only user needs to assign materials
- **Then** the system SHALL provide keyboard alternative workflow
- **And** allow selection with Space key
- **And** move focus to target container with arrow keys
- **And** confirm assignment with Enter key

---

## UI/UX Targets

### Requirement: Visual Design Targets
- **Font Scale**: 11px (tertiary), 12px (secondary), 14px (primary)
- **Spacing Scale**: 4px, 8px, 12px, 16px, 24px (8px baseline grid)
- **Color Contrast**: Minimum 4.5:1 for normal text, 3:1 for large text
- **Touch Targets**: Minimum 44x44px for interactive elements
- **Animation Duration**: 150-300ms for state transitions

### Requirement: Layout Targets
- **Panel Minimum Width**: 300px per panel
- **Panel Maximum Width**: 50% of viewport per panel
- **Compact Card Height**: 48px (collapsed), dynamic (expanded)
- **Grid Columns**: 3 columns in grid view (responsive)
- **Responsive Breakpoint**: 1024px for mobile/desktop layouts

### Requirement: Interaction Targets
- **Hover Delay**: 500ms before showing tooltips
- **Tooltip Persistence**: Visible while cursor over element
- **Expand Animation**: 200ms ease transition
- **Scroll Animation**: 300ms smooth scroll
- **Focus Indicator**: 2px solid border, 3:1 contrast minimum

---

## Accessibility Testing Requirements

### Automated Accessibility Testing

#### Scenario: axe DevTools audit with zero violations
- **Given** the plan editor fully rendered
- **When** running axe DevTools accessibility audit
- **Then** the audit SHALL report zero violations
- **And** all best practices SHALL be followed
- **And** provide remediation guidance for any warnings

### Manual Accessibility Testing

#### Scenario: Screen reader testing with NVDA
- **Given** NVDA screen reader active on Windows
- **When** navigating the editor with keyboard only
- **Then** all content SHALL be accessible and understandable
- **And** interactive elements SHALL announce their purpose
- **And** dynamic updates SHALL be announced appropriately
- **And** no information SHALL be inaccessible

#### Scenario: Keyboard-only navigation test
- **Given** a keyboard-only user (no mouse)
- **When** attempting to complete all editor workflows
- **Then** all functionality SHALL be accessible via keyboard
- **And** focus order SHALL be logical and predictable
- **And** no keyboard traps SHALL exist
- **And** skip navigation links SHALL be available

---

## Browser Compatibility

### Requirement: Target Browser Support

The editor SHALL function correctly on all major modern browsers.

#### Scenario: Cross-browser functionality
- **Given** the plan editor deployed to production
- **When** testing on target browsers
- **Then** full functionality SHALL work on Chrome/Edge latest 2 versions
- **And** full functionality SHALL work on Firefox latest 2 versions
- **And** full functionality SHALL work on Safari latest 2 versions
- **And** graceful degradation for older browsers

#### Scenario: Progressive enhancement fallbacks
- **Given** a browser without support for modern features
- **When** advanced features are not available
- **Then** virtual scrolling SHALL fallback to regular scrolling
- **And** drag-and-drop SHALL offer keyboard alternative
- **And** CSS Grid SHALL fallback to Flexbox automatically
- **And** core functionality SHALL remain accessible

---

## Performance and UX Metrics

### Requirement: User Experience Metrics

The system SHALL track and optimize user experience metrics.

#### Scenario: Interaction responsiveness tracking
- **Given** performance monitoring enabled
- **When** users interact with the editor
- **Then** the system SHALL measure time-to-interactive for all controls
- **And** track input lag for search and filters
- **And** monitor animation frame rates
- **And** report metrics aggregated per session

#### Scenario: User satisfaction feedback
- **Given** optional feedback mechanism in editor
- **When** users complete major workflows
- **Then** the system SHALL prompt for satisfaction rating
- **And** collect qualitative feedback on pain points
- **And** analyze feedback to prioritize improvements
- **And** target 90%+ user satisfaction score

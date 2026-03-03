# Add Packing Plan Clone and Comparison Features

## Why

Users need to efficiently create variations of existing packing plans without manual re-entry and compare different plan versions to identify changes in materials and containers. Currently, creating similar plans requires complete manual recreation, and comparing plans requires manual side-by-side inspection, which is time-consuming and error-prone.

## What Changes

- **Plan Cloning**: Add ability to clone existing packing plans with all materials and containers, requiring only new basic information (name, project)
- **Material Creation**: Automatically create project-specific materials when cloning plans to ensure data isolation
- **Plan Comparison**: Add side-by-side visual comparison of two plans showing material and container differences
- **Visual Indicators**: Use color coding to highlight additions, deletions, and modifications
- **Edit Capability**: Allow users to modify unpublished plans during comparison

## Impact

### Affected Specs
- `packing-plan-management` - NEW: Adding clone functionality to existing packing plan operations
- `plan-comparison` - NEW: Adding new comparison capability

### Affected Code
- Backend:
  - `backend/app/api/packing_plans.py` - Add clone endpoint
  - `backend/app/services/packing_plan_service.py` - Add clone service logic
  - `backend/app/api/materials.py` - Material creation logic for cloned plans
  - `backend/app/schemas/packing_plan.py` - Add clone request/response schemas

- Frontend:
  - `frontend/src/views/PackingPlans/index.vue` - Add clone action button
  - `frontend/src/views/PackingPlans/components/` - Add CloneDialog component
  - `frontend/src/views/PackingPlans/Compare.vue` - NEW: Add comparison view
  - `frontend/src/services/packing-plans.js` - Add clone and comparison API calls
  - `frontend/src/router/index.js` - Add comparison route

### Database Impact
- No schema changes required
- New records in existing tables: packing_plans, materials, containers, material_assignments

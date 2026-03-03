# Proposal: Improve Clone Performance and Fix Project Operations

## Change ID
`improve-clone-and-project-operations`

## Problem Statement

Currently, there are three critical issues affecting user experience:

1. **Slow Clone Performance**: Cloning packing plans is slow because materials are copied one-by-one with individual database operations
2. **Timeout Warnings**: The clone operation shows timeout warnings even though it's a long-running operation by design
3. **Broken Project Save**: Editing and saving project information fails silently without updating the database

These issues create a poor user experience, especially for large plans with many materials.

## Proposed Solution

### 1. Optimize Clone Performance (Backend)

**Current Implementation**:
- Materials are inserted one-by-one in a loop
- Each material triggers a separate `db.flush()` operation
- Assignment creation also happens sequentially

**Proposed Optimization**:
- Use bulk insert operations for materials and assignments
- Batch database operations to reduce round trips
- Optimize material lookup with single query instead of per-material queries

**Expected Performance Improvement**: 60-80% faster for plans with 100+ materials

### 2. Remove Timeout Warning for Clone Operations (Frontend)

**Current Issue**:
- Global axios timeout is 10 seconds (line 9 in `api.js`)
- Clone operations can take 30-60 seconds for large plans
- Users see timeout error messages even though operation succeeds

**Proposed Solution**:
- Add per-request timeout configuration for clone operations
- Set clone timeout to 300 seconds (5 minutes)
- Keep global timeout at 10 seconds for other operations

### 3. Add Clone Success Feedback (Frontend)

**Current Behavior**:
- Success message shows briefly (3 seconds)
- Dialog closes automatically
- User must manually refresh to see new plan

**Proposed Enhancement**:
- Show modal dialog with clone result (new plan code, statistics)
- User must click "确定" to close
- Automatically refresh plan list after dialog closes
- Show progress indicator during cloning

### 4. Fix Project Save Operation (Backend/Frontend)

**Investigation Needed**:
- Current code calls `projectApi.updateProject(id, data)`
- Need to verify backend endpoint accepts data correctly
- Check if data validation or schema mismatch causes silent failure

**Proposed Fix**:
- Investigate backend `/projects/{id}` PUT endpoint
- Fix any data validation issues
- Ensure frontend sends correct data format
- Add proper error handling and success feedback

## Impact Analysis

### User Impact
- ✅ Significantly faster clone operations
- ✅ No more confusing timeout errors
- ✅ Clear feedback when clone completes
- ✅ Project editing works reliably

### Technical Impact
- ✅ Backend: Optimized database operations
- ✅ Frontend: Better timeout handling
- ✅ Frontend: Improved user feedback
- ⚠️ Minimal risk: Changes are isolated to specific operations

### Database Impact
- ✅ No schema changes required
- ✅ Better performance with bulk operations
- ✅ Reduced transaction time

## Success Criteria

1. Clone operations complete 60-80% faster for large plans
2. No timeout warnings appear during clone operations
3. Clone success dialog appears with detailed results
4. Plan list refreshes automatically after clone
5. Project save operations work correctly with proper feedback

## Dependencies

- None - all changes are self-contained

## Risks and Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Bulk insert fails for some materials | Medium | Wrap in transaction, rollback on error |
| Long timeout allows hung requests | Low | Add server-side timeout limits |
| Dialog blocks UI during clone | Low | Show progress indicator, allow background |

## Alternatives Considered

1. **Client-side batching**: Rejected - server-side bulk operations are more efficient
2. **WebSocket progress updates**: Deferred - adds complexity, can be future enhancement
3. **Background job queue**: Deferred - overkill for current scale

## Timeline Estimate

- Investigation: 2 hours
- Backend optimization: 4-6 hours
- Frontend timeout fix: 1-2 hours
- Frontend dialog enhancement: 2-3 hours
- Project save fix: 2-4 hours
- Testing: 3-4 hours

**Total**: 14-21 hours (2-3 days)

## Next Steps

1. Validate this proposal with `openspec validate`
2. Create detailed spec documents
3. Create implementation tasks
4. Begin implementation

## Related Changes

- `add-plan-clone-and-compare`: Original clone functionality
- `implement-plan-clone-compare-ui`: UI integration for clone (just completed)
- `optimize-data-performance`: Related performance improvements

# PackingPlanning - Generator Packing Plan Management System

## What This Is

A web-based packing plan management system for generator components. Engineers use it to create, edit, and manage packing lists that define how generator parts are organized into shipping containers/boxes. Built with FastAPI backend and Vue 3 frontend, supporting version control, Excel import/export, and visual drag-and-drop editing.

## Core Value

Engineers can efficiently create and manage accurate packing plans for generator shipments, with full version history and Excel compatibility to integrate with existing workflows.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. Inferred from existing codebase. -->

- [x] User authentication with JWT tokens and role-based access (ADMIN, OPERATOR)
- [x] Project management - create and manage generator projects
- [x] Packing plan CRUD with version control (v00, v01, v02... auto-increment)
- [x] Plan status workflow: DRAFT -> PUBLISHED -> ARCHIVED
- [x] Container/box management within packing plans
- [x] Material/component management with project-scoped unique codes
- [x] Material-to-container assignment with drag-and-drop visual editor
- [x] Real-time quantity editing and validation in assignments
- [x] Excel import - parse existing packing lists to auto-generate plans (.xlsx, .xls)
- [x] Excel export - generate formatted packing list spreadsheets
- [x] Box coding rules and container prefix management
- [x] Version history tracking with change logs and audit trail
- [x] Operation logging for audit purposes
- [x] Responsive UI with Element Plus components (Chinese language)
- [x] File upload handling with validation (max 10MB)
- [x] Redis caching with graceful fallback
- [x] GZip compression middleware for API responses
- [x] Virtual scrolling for large material lists

### Active

<!-- Current scope. No new features planned yet. -->

(None yet - system is in maintenance/stabilization mode)

### Out of Scope

<!-- Explicit boundaries. -->

- Mobile native app - web-first approach, responsive design sufficient
- Multi-language i18n - system is Chinese-only by design
- Real-time collaboration - single-user editing per plan is sufficient

## Context

- This is a brownfield project with a working frontend and backend
- Primary users are engineers managing generator packing for shipment
- The system integrates with existing Excel-based workflows
- Currently deployed for internal use
- Tech stack: Python 3.12 + FastAPI, Vue 3 + Element Plus, MySQL 8.0, Redis
- Codebase has accumulated some technical debt and cleanup scripts in root directory
- No formal test suite in place yet

## Constraints

- **Tech Stack**: FastAPI + Vue 3 + MySQL - established, no migration planned
- **Language**: All UI text must be in Chinese (Simplified)
- **Compatibility**: Must support both .xlsx and .xls Excel formats
- **Database**: MySQL 8.0+ with async operations via aiomysql
- **Browser**: Modern browsers (Chrome, Edge, Firefox)

## Key Decisions

<!-- Decisions that constrain future work. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| FastAPI + Vue 3 stack | Modern async Python + reactive frontend | -- Pending |
| MySQL over PostgreSQL | Team familiarity and existing infrastructure | -- Pending |
| Element Plus UI library | Comprehensive Chinese-friendly component library | -- Pending |
| JWT authentication | Stateless auth suitable for API-first architecture | -- Pending |
| Redis optional (graceful fallback) | Simplifies deployment, not critical for small scale | -- Pending |
| GSD + SuperClaude for future development | Structured planning and execution workflow | -- Pending |

---
*Last updated: 2026-03-02 after initialization*

-- Check and add performance indexes if they don't exist

-- Materials project_id index
CREATE INDEX IF NOT EXISTS idx_materials_project_id ON materials(project_id);

-- Containers plan_id index
CREATE INDEX IF NOT EXISTS idx_containers_plan_id ON containers(plan_id);

-- Material assignments indexes
CREATE INDEX IF NOT EXISTS idx_assignments_plan_id ON material_assignments(plan_id);
CREATE INDEX IF NOT EXISTS idx_assignments_container_id ON material_assignments(container_id);
CREATE INDEX IF NOT EXISTS idx_assignments_material_id ON material_assignments(material_id);

-- Packing plans indexes
CREATE INDEX IF NOT EXISTS idx_plans_project_id ON packing_plans(project_id);
CREATE INDEX IF NOT EXISTS idx_plans_status ON packing_plans(status);

-- Composite index for container queries
CREATE INDEX IF NOT EXISTS idx_containers_plan_code ON containers(plan_id, container_code);

-- Show all indexes for verification
SELECT
    TABLE_NAME,
    INDEX_NAME,
    GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) as COLUMNS
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'packing_planning'
    AND INDEX_NAME LIKE 'idx_%'
GROUP BY TABLE_NAME, INDEX_NAME
ORDER BY TABLE_NAME, INDEX_NAME;

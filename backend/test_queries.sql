-- ============================================
-- Excel导出增强功能 - 数据库验证SQL脚本
-- ============================================
-- 用法: 在MySQL客户端中执行这些查询
-- 或者: mysql -u root -p packing_planning < test_queries.sql

-- ============================================
-- 1. 检查published_at字段是否正确添加
-- ============================================
SELECT
    '1. 检查published_at字段' as test_name,
    CASE
        WHEN COUNT(*) > 0 THEN 'PASS - 字段已添加'
        ELSE 'FAIL - 字段不存在'
    END as result
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'packing_planning'
  AND TABLE_NAME = 'packing_plans'
  AND COLUMN_NAME = 'published_at';

-- ============================================
-- 2. 检查published_at索引是否创建
-- ============================================
SELECT
    '2. 检查published_at索引' as test_name,
    CASE
        WHEN COUNT(*) > 0 THEN 'PASS - 索引已创建'
        ELSE 'FAIL - 索引不存在'
    END as result
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'packing_planning'
  AND TABLE_NAME = 'packing_plans'
  AND INDEX_NAME = 'idx_packing_plans_published_at';

-- ============================================
-- 3. 检查测试方案的published_at时间差
-- ============================================
SELECT
    '3. 测试方案时间差检查' as test_name,
    plan_code,
    version,
    status,
    DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') as created_time,
    DATE_FORMAT(published_at, '%Y-%m-%d %H:%i:%s') as published_time,
    TIMESTAMPDIFF(SECOND, created_at, published_at) as time_diff_seconds,
    CASE
        WHEN published_at IS NULL AND status = 'published' THEN 'FAIL - 已发布但无发布时间'
        WHEN published_at IS NULL AND status != 'published' THEN 'OK - 未发布'
        WHEN published_at = created_at THEN 'WARNING - 时间相同(可能是旧数据)'
        WHEN TIMESTAMPDIFF(SECOND, created_at, published_at) > 0 THEN 'PASS - 时间差正常'
        ELSE 'FAIL - 发布时间早于创建时间'
    END as validation_result
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
ORDER BY created_at DESC;

-- ============================================
-- 4. 检查所有已发布方案是否都有published_at
-- ============================================
SELECT
    '4. 已发布方案完整性检查' as test_name,
    COUNT(*) as total_published,
    COUNT(published_at) as has_published_at,
    COUNT(*) - COUNT(published_at) as missing_published_at,
    CASE
        WHEN COUNT(*) - COUNT(published_at) = 0 THEN 'PASS - 所有已发布方案都有发布时间'
        ELSE CONCAT('FAIL - 缺失', COUNT(*) - COUNT(published_at), '个发布时间')
    END as validation_result
FROM packing_plans
WHERE status = 'published';

-- ============================================
-- 5. 检查版本升级后published_at是否保持
-- ============================================
SELECT
    '5. 版本升级时间保持检查' as test_name,
    SUBSTRING_INDEX(plan_code, '_v', 1) as base_plan_code,
    GROUP_CONCAT(version ORDER BY version) as versions,
    COUNT(DISTINCT published_at) as distinct_published_times,
    CASE
        WHEN COUNT(DISTINCT published_at) = 1 THEN 'PASS - 同一方案各版本发布时间一致'
        WHEN COUNT(DISTINCT published_at) > 1 THEN 'FAIL - 同一方案不同版本发布时间不同'
        ELSE 'N/A - 未发布或单版本'
    END as validation_result
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
  AND published_at IS NOT NULL
GROUP BY SUBSTRING_INDEX(plan_code, '_v', 1)
HAVING COUNT(*) > 1;

-- ============================================
-- 6. 检查draft_changes表的变更记录
-- ============================================
SELECT
    '6. 变更记录检查' as test_name,
    pp.plan_code,
    pp.version,
    dc.change_type,
    dc.entity_type,
    COUNT(*) as change_count,
    DATE_FORMAT(MIN(dc.created_at), '%Y-%m-%d %H:%i:%s') as first_change,
    DATE_FORMAT(MAX(dc.created_at), '%Y-%m-%d %H:%i:%s') as last_change
FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
GROUP BY pp.plan_code, pp.version, dc.change_type, dc.entity_type
ORDER BY pp.plan_code, pp.version, dc.change_type;

-- ============================================
-- 7. 检查ASSIGNMENT_UPDATED变更的数据完整性
-- ============================================
SELECT
    '7. 数量变更记录完整性' as test_name,
    dc.id as change_id,
    pp.plan_code,
    dc.entity_id as assignment_id,
    JSON_EXTRACT(dc.old_data, '$.packed_quantity') as old_quantity,
    JSON_EXTRACT(dc.new_data, '$.packed_quantity') as new_quantity,
    CASE
        WHEN dc.old_data IS NULL OR dc.new_data IS NULL THEN 'FAIL - 缺少old_data或new_data'
        WHEN JSON_EXTRACT(dc.old_data, '$.packed_quantity') IS NULL THEN 'FAIL - old_data缺少packed_quantity'
        WHEN JSON_EXTRACT(dc.new_data, '$.packed_quantity') IS NULL THEN 'FAIL - new_data缺少packed_quantity'
        WHEN JSON_EXTRACT(dc.old_data, '$.packed_quantity') = JSON_EXTRACT(dc.new_data, '$.packed_quantity') THEN 'WARNING - 数量未变化'
        ELSE 'PASS - 数据完整'
    END as validation_result
FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
  AND dc.change_type = 'ASSIGNMENT_UPDATED'
ORDER BY dc.created_at DESC;

-- ============================================
-- 8. 检查删除类变更记录
-- ============================================
SELECT
    '8. 删除类变更记录检查' as test_name,
    dc.change_type,
    COUNT(*) as delete_count,
    CASE
        WHEN COUNT(*) > 0 THEN 'PASS - 有删除记录'
        ELSE 'INFO - 无删除记录'
    END as validation_result
FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
  AND dc.change_type IN ('MATERIAL_DELETED', 'ASSIGNMENT_DELETED', 'CONTAINER_DELETED')
GROUP BY dc.change_type;

-- ============================================
-- 9. 测试数据统计汇总
-- ============================================
SELECT
    '9. 测试数据统计' as test_name,
    '装箱方案' as item_type,
    COUNT(*) as count
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '9. 测试数据统计',
    '物料',
    COUNT(*)
FROM materials
WHERE material_code LIKE 'M-%'
UNION ALL
SELECT
    '9. 测试数据统计',
    '箱件',
    COUNT(*)
FROM containers c
JOIN packing_plans pp ON c.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '9. 测试数据统计',
    '物料分配',
    COUNT(*)
FROM material_assignments ma
JOIN packing_plans pp ON ma.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '9. 测试数据统计',
    '变更记录',
    COUNT(*)
FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

-- ============================================
-- 10. 详细的测试方案信息
-- ============================================
SELECT
    '10. 测试方案详细信息' as test_name,
    pp.id,
    pp.plan_code,
    pp.plan_name,
    pp.version,
    pp.status,
    DATE_FORMAT(pp.created_at, '%Y-%m-%d %H:%i:%s') as created_at,
    DATE_FORMAT(pp.published_at, '%Y-%m-%d %H:%i:%s') as published_at,
    TIMESTAMPDIFF(SECOND, pp.created_at, pp.published_at) as time_diff_seconds,
    (SELECT COUNT(*) FROM containers WHERE plan_id = pp.id) as container_count,
    (SELECT COUNT(DISTINCT material_id) FROM material_assignments WHERE plan_id = pp.id) as material_count,
    (SELECT COUNT(*) FROM material_assignments WHERE plan_id = pp.id) as assignment_count,
    (SELECT COUNT(*) FROM draft_changes WHERE plan_id = pp.id) as change_count
FROM packing_plans pp
WHERE pp.plan_code LIKE 'TEST-%'
ORDER BY pp.created_at DESC;

-- ============================================
-- 11. 验证清单版本备注的SQL逻辑
-- ============================================
-- 模拟Excel导出中的CASE语句
SELECT
    '11. 清单版本备注格式验证' as test_name,
    pp.plan_code,
    pp.version,
    CASE
        WHEN pp.version = '00' OR pp.version IS NULL OR pp.version = '' THEN
            CONCAT('首次发布，', DATE_FORMAT(COALESCE(pp.published_at, pp.created_at), '%Y-%m-%d'))
        WHEN dc.change_type IS NOT NULL THEN
            CONCAT('[v', pp.version, '] ', COALESCE(ppv.upgrade_remark, '升级备注'), ' (',
                   DATE_FORMAT(COALESCE(pp.published_at, pp.created_at), '%Y-%m-%d'), ')')
        ELSE
            COALESCE(ppv.upgrade_remark, '无备注')
    END as expected_remark_format
FROM packing_plans pp
LEFT JOIN packing_plan_versions ppv ON ppv.plan_id = pp.id AND ppv.version = pp.version
LEFT JOIN draft_changes dc ON dc.plan_id = pp.id AND dc.entity_type = 'assignment'
WHERE pp.plan_code LIKE 'TEST-%'
GROUP BY pp.id, pp.plan_code, pp.version, pp.published_at, pp.created_at, ppv.upgrade_remark
ORDER BY pp.plan_code, pp.version;

-- ============================================
-- 12. 检查物料备注字段是否有"nan"
-- ============================================
SELECT
    '12. 物料备注nan检查' as test_name,
    COUNT(*) as total_materials,
    COUNT(CASE WHEN notes = 'nan' THEN 1 END) as nan_count,
    COUNT(CASE WHEN notes LIKE '%nan%' THEN 1 END) as contains_nan_count,
    CASE
        WHEN COUNT(CASE WHEN notes = 'nan' OR notes LIKE '%nan%' THEN 1 END) = 0 THEN 'PASS - 无nan字符串'
        ELSE 'FAIL - 发现nan字符串'
    END as validation_result
FROM materials
WHERE material_code LIKE 'M-%';

-- ============================================
-- 总结报告
-- ============================================
SELECT
    '============================================' as separator
UNION ALL
SELECT
    '验证完成 - 请检查上述各项测试结果' as summary
UNION ALL
SELECT
    'PASS表示测试通过，FAIL表示测试失败，需要修复' as summary
UNION ALL
SELECT
    '============================================' as separator;

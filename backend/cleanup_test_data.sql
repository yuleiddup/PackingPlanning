-- ============================================
-- Excel导出增强功能 - 清理测试数据脚本
-- ============================================
-- 警告: 此脚本会删除所有测试数据，请谨慎执行！
--
-- 用法:
-- 1. 在MySQL客户端中执行此脚本
-- 2. 默认会执行ROLLBACK（不提交），需要手动COMMIT
--
-- mysql -u root -p packing_planning < cleanup_test_data.sql

-- ============================================
-- 开始事务
-- ============================================
START TRANSACTION;

-- ============================================
-- 显示将要删除的数据统计
-- ============================================
SELECT '即将删除以下测试数据:' as message;

SELECT
    '装箱方案' as table_name,
    COUNT(*) as will_delete
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '物料',
    COUNT(*)
FROM materials
WHERE material_code LIKE 'M-%'
UNION ALL
SELECT
    '箱件',
    COUNT(*)
FROM containers c
JOIN packing_plans pp ON c.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '物料分配',
    COUNT(*)
FROM material_assignments ma
JOIN packing_plans pp ON ma.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '版本记录',
    COUNT(*)
FROM packing_plan_versions ppv
JOIN packing_plans pp ON ppv.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '变更记录',
    COUNT(*)
FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

-- ============================================
-- 步骤 1: 删除测试方案的物料分配
-- ============================================
DELETE ma FROM material_assignments ma
JOIN packing_plans pp ON ma.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条物料分配记录') as step_1;

-- ============================================
-- 步骤 2: 删除测试方案的箱件
-- ============================================
DELETE c FROM containers c
JOIN packing_plans pp ON c.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条箱件记录') as step_2;

-- ============================================
-- 步骤 3: 删除测试方案的版本记录
-- ============================================
DELETE ppv FROM packing_plan_versions ppv
JOIN packing_plans pp ON ppv.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条版本记录') as step_3;

-- ============================================
-- 步骤 4: 删除测试方案的变更记录
-- ============================================
DELETE dc FROM draft_changes dc
JOIN packing_plans pp ON dc.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条变更记录') as step_4;

-- ============================================
-- 步骤 5: 删除测试装箱方案
-- ============================================
DELETE FROM packing_plans
WHERE plan_code LIKE 'TEST-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条装箱方案记录') as step_5;

-- ============================================
-- 步骤 6: 删除测试物料
-- ============================================
DELETE FROM materials
WHERE material_code LIKE 'M-%';

SELECT CONCAT('✓ 删除了 ', ROW_COUNT(), ' 条物料记录') as step_6;

-- ============================================
-- 验证删除结果
-- ============================================
SELECT '验证删除结果:' as message;

SELECT
    '装箱方案' as table_name,
    COUNT(*) as remaining_count,
    CASE
        WHEN COUNT(*) = 0 THEN 'PASS - 已清理'
        ELSE 'FAIL - 仍有残留数据'
    END as status
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '物料',
    COUNT(*),
    CASE
        WHEN COUNT(*) = 0 THEN 'PASS - 已清理'
        ELSE 'FAIL - 仍有残留数据'
    END
FROM materials
WHERE material_code LIKE 'M-%'
UNION ALL
SELECT
    '箱件',
    COUNT(*),
    CASE
        WHEN COUNT(*) = 0 THEN 'PASS - 已清理'
        ELSE 'FAIL - 仍有残留数据'
    END
FROM containers c
JOIN packing_plans pp ON c.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '物料分配',
    COUNT(*),
    CASE
        WHEN COUNT(*) = 0 THEN 'PASS - 已清理'
        ELSE 'FAIL - 仍有残留数据'
    END
FROM material_assignments ma
JOIN packing_plans pp ON ma.plan_id = pp.id
WHERE pp.plan_code LIKE 'TEST-%';

-- ============================================
-- 结束事务提示
-- ============================================
SELECT '============================================' as separator;
SELECT '清理操作已准备就绪！' as message;
SELECT '请检查上述删除结果，确认无误后执行以下命令之一:' as instruction;
SELECT '' as blank;
SELECT '1. 确认删除: COMMIT;' as option_1;
SELECT '2. 取消删除: ROLLBACK;' as option_2;
SELECT '' as blank;
SELECT '⚠️ 默认会执行ROLLBACK，数据不会被删除' as warning;
SELECT '⚠️ 如需删除，请手动执行COMMIT' as warning2;
SELECT '============================================' as separator;

-- ============================================
-- 默认回滚（安全模式）
-- ============================================
-- 如果确认要删除，请注释掉下面这行，并取消注释COMMIT行
ROLLBACK;

-- 如果确认要删除，请取消注释下面这行
-- COMMIT;

-- ============================================
-- 清理完成后的验证查询
-- ============================================
-- 取消注释以下查询以验证清理是否成功
/*
SELECT
    '清理后验证' as check_name,
    'TEST方案' as item,
    COUNT(*) as count
FROM packing_plans
WHERE plan_code LIKE 'TEST-%'
UNION ALL
SELECT
    '清理后验证',
    'M-开头物料',
    COUNT(*)
FROM materials
WHERE material_code LIKE 'M-%';
*/

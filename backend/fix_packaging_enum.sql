-- 修复包装设置枚举值问题
-- 问题：数据库中的enum值和Python代码中的enum值不匹配

-- 1. 首先查看当前enum的定义
-- 从错误日志看，数据库中的enum值可能被截断或格式不对

-- 2. 检查现有数据
SELECT 
    setting_type,
    COUNT(*) as count,
    GROUP_CONCAT(DISTINCT `key`) as sample_keys
FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier', 'PACKAGING_METHOD', 'PACKAGING_SUPPLIER')
GROUP BY setting_type;

-- 3. 如果存在数据，先备份
CREATE TABLE settings_backup_packaging AS 
SELECT * FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier', 'PACKAGING_METHOD', 'PACKAGING_SUPPLIER');

-- 4. 删除可能有问题的数据
DELETE FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier', 'PACKAGING_METHOD', 'PACKAGING_SUPPLIER');

-- 5. 重新创建enum类型 (如果需要)
-- 注意：这可能需要根据具体的数据库系统调整

-- 6. 插入测试数据，使用正确的enum值
INSERT INTO settings (
    `key`, 
    `value`, 
    `description`, 
    `setting_type`, 
    `is_active`,
    `created_at`,
    `updated_at`
) VALUES 
-- 包装方式
('packaging_method_1', '木箱', '传统木制包装箱，适用于重型设备', 'packaging_method', 1, NOW(), NOW()),
('packaging_method_2', '铁木箱', '铁木混合材质包装箱，强度更高', 'packaging_method', 1, NOW(), NOW()),
('packaging_method_3', '纸箱', '纸质包装箱，适用于轻型物品', 'packaging_method', 1, NOW(), NOW()),
-- 包装供方
('packaging_supplier_1', '封闭装箱', '密封式装箱服务', 'packaging_supplier', 1, NOW(), NOW()),
('packaging_supplier_2', '厂内装箱', '工厂内部装箱服务', 'packaging_supplier', 1, NOW(), NOW());

-- 7. 验证插入结果
SELECT 
    id,
    `key`,
    `value`,
    `description`,
    `setting_type`,
    `is_active`
FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier')
ORDER BY setting_type, id;

-- 8. 统计结果
SELECT 
    setting_type,
    COUNT(*) as count
FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier')
GROUP BY setting_type;
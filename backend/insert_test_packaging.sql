-- 插入测试包装设置数据
-- 删除可能存在的旧数据
DELETE FROM settings WHERE setting_type IN ('packaging_method', 'packaging_supplier');

-- 插入包装方式测试数据
INSERT INTO settings (
    `key`, 
    `value`, 
    `description`, 
    `setting_type`, 
    `is_active`,
    `created_at`,
    `updated_at`
) VALUES 
('packaging_method_test_1', '木箱', '传统木制包装箱，适用于重型设备', 'packaging_method', 1, NOW(), NOW()),
('packaging_method_test_2', '铁木箱', '铁木混合材质包装箱，强度更高', 'packaging_method', 1, NOW(), NOW()),
('packaging_method_test_3', '纸箱', '纸质包装箱，适用于轻型物品', 'packaging_method', 1, NOW(), NOW());

-- 插入包装供方测试数据
INSERT INTO settings (
    `key`, 
    `value`, 
    `description`, 
    `setting_type`, 
    `is_active`,
    `created_at`,
    `updated_at`
) VALUES 
('packaging_supplier_test_1', '封闭装箱', '密封式装箱服务', 'packaging_supplier', 1, NOW(), NOW()),
('packaging_supplier_test_2', '厂内装箱', '工厂内部装箱服务', 'packaging_supplier', 1, NOW(), NOW());

-- 验证插入结果
SELECT 'packaging_method' as type, COUNT(*) as count FROM settings WHERE setting_type = 'packaging_method' AND is_active = 1
UNION ALL
SELECT 'packaging_supplier' as type, COUNT(*) as count FROM settings WHERE setting_type = 'packaging_supplier' AND is_active = 1;

-- 查看插入的数据
SELECT id, `key`, `value`, `description`, setting_type, is_active 
FROM settings 
WHERE setting_type IN ('packaging_method', 'packaging_supplier') 
ORDER BY setting_type, id;
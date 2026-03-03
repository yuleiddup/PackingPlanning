-- 修复包装设置数据结构
-- 删除现有的JSON格式设置
DELETE FROM settings WHERE `key` IN ('packaging_method_options', 'packaging_supplier_options');

-- 插入独立的包装方式记录
INSERT INTO settings (`key`, `value`, `description`, `setting_type`, `is_active`) VALUES 
('packaging_method_1', '木箱', '传统木制包装箱，适用于重型设备', 'packaging_method', 1),
('packaging_method_2', '铁木箱', '铁木混合材质包装箱，强度更高', 'packaging_method', 1),
('packaging_method_3', '盖板', '简单盖板包装，适用于平整设备', 'packaging_method', 1),
('packaging_method_4', '纸箱', '纸质包装箱，适用于轻型物品', 'packaging_method', 1),
('packaging_method_5', '裸装', '不使用包装，直接运输', 'packaging_method', 1);

-- 插入独立的包装供方记录
INSERT INTO settings (`key`, `value`, `description`, `setting_type`, `is_active`) VALUES 
('packaging_supplier_1', '封闭装箱', '密封式装箱服务', 'packaging_supplier', 1),
('packaging_supplier_2', '厂内装箱', '工厂内部装箱服务', 'packaging_supplier', 1),
('packaging_supplier_3', '第三方物流', '外包给专业物流公司', 'packaging_supplier', 1),
('packaging_supplier_4', '客户自提', '客户自行安排装箱运输', 'packaging_supplier', 1);

-- 验证插入结果
SELECT COUNT(*) as packaging_methods_count FROM settings WHERE setting_type = 'packaging_method' AND is_active = 1;
SELECT COUNT(*) as packaging_suppliers_count FROM settings WHERE setting_type = 'packaging_supplier' AND is_active = 1;
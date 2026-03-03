#!/usr/bin/env python
"""
Diagnostic script for packaging options issue
"""
import asyncio
from sqlalchemy import text
from app.core.database import get_db
from app.models.settings import SettingType

async def diagnose():
    """Check packaging settings in database"""
    async for db in get_db():
        print("=" * 60)
        print("PACKAGING OPTIONS DIAGNOSTIC")
        print("=" * 60)

        # Check if table exists
        try:
            result = await db.execute(text("SHOW TABLES LIKE 'settings'"))
            table_exists = result.fetchone()
            if not table_exists:
                print("ERROR: settings table does not exist!")
                return
            print("OK: settings table exists")
        except Exception as e:
            print(f"ERROR checking table: {e}")
            return

        # Check packaging methods
        print("\n" + "-" * 60)
        print("1. PACKAGING METHODS")
        print("-" * 60)
        try:
            result = await db.execute(text(
                "SELECT id, `key`, value, setting_type, is_active FROM settings WHERE setting_type = 'packaging_method'"
            ))
            methods = result.fetchall()
            print(f"Total records: {len(methods)}")
            for row in methods:
                print(f"  ID={row[0]}, Key={row[1]}, Value={row[2]}, Type={row[3]}, Active={row[4]}")
        except Exception as e:
            print(f"ERROR: {e}")

        # Check packaging suppliers
        print("\n" + "-" * 60)
        print("2. PACKAGING SUPPLIERS")
        print("-" * 60)
        try:
            result = await db.execute(text(
                "SELECT id, `key`, value, setting_type, is_active FROM settings WHERE setting_type = 'packaging_supplier'"
            ))
            suppliers = result.fetchall()
            print(f"Total records: {len(suppliers)}")
            for row in suppliers:
                print(f"  ID={row[0]}, Key={row[1]}, Value={row[2]}, Type={row[3]}, Active={row[4]}")
        except Exception as e:
            print(f"ERROR: {e}")

        # Test enum conversion
        print("\n" + "-" * 60)
        print("3. ENUM CONVERSION TEST")
        print("-" * 60)
        test_values = ['packaging_method', 'PACKAGING_METHOD', 'packaging_supplier', 'PACKAGING_SUPPLIER']
        for test_val in test_values:
            try:
                if hasattr(SettingType, test_val):
                    enum_obj = getattr(SettingType, test_val)
                    print(f"  '{test_val}' -> hasattr=True, value={enum_obj.value}")
                else:
                    try:
                        enum_obj = SettingType(test_val)
                        print(f"  '{test_val}' -> hasattr=False, SettingType(val)={enum_obj}, value={enum_obj.value}")
                    except ValueError as e:
                        print(f"  '{test_val}' -> FAILED: {e}")
            except Exception as e:
                print(f"  '{test_val}' -> ERROR: {e}")

        # Initialize default data if needed
        print("\n" + "-" * 60)
        print("4. AUTO-INITIALIZATION CHECK")
        print("-" * 60)

        # Check if we need to initialize packaging methods
        result = await db.execute(text(
            "SELECT COUNT(*) FROM settings WHERE setting_type = 'packaging_method' AND is_active = true"
        ))
        method_count = result.scalar()

        if method_count == 0:
            print("WARNING: No active packaging methods found. Initializing defaults...")
            default_methods = ["木箱", "铁木箱", "盖板", "纸箱", "裸装"]
            for i, method in enumerate(default_methods):
                await db.execute(text("""
                    INSERT INTO settings (`key`, value, description, setting_type, is_active, created_by, created_at, updated_at)
                    VALUES (:key, :value, :description, :setting_type, :is_active, :created_by, NOW(), NOW())
                """), {
                    "key": f"packaging_method_{i+1}",
                    "value": method,
                    "description": f"包装方式选项: {method}",
                    "setting_type": "packaging_method",
                    "is_active": True,
                    "created_by": 1
                })
            await db.commit()
            print(f"SUCCESS: Initialized {len(default_methods)} packaging methods")
        else:
            print(f"OK: Found {method_count} active packaging methods")

        # Check if we need to initialize packaging suppliers
        result = await db.execute(text(
            "SELECT COUNT(*) FROM settings WHERE setting_type = 'packaging_supplier' AND is_active = true"
        ))
        supplier_count = result.scalar()

        if supplier_count == 0:
            print("WARNING: No active packaging suppliers found. Initializing defaults...")
            default_suppliers = ["封闭装箱", "厂内装箱"]
            for i, supplier in enumerate(default_suppliers):
                await db.execute(text("""
                    INSERT INTO settings (`key`, value, description, setting_type, is_active, created_by, created_at, updated_at)
                    VALUES (:key, :value, :description, :setting_type, :is_active, :created_by, NOW(), NOW())
                """), {
                    "key": f"packaging_supplier_{i+1}",
                    "value": supplier,
                    "description": f"包装供方选项: {supplier}",
                    "setting_type": "packaging_supplier",
                    "is_active": True,
                    "created_by": 1
                })
            await db.commit()
            print(f"SUCCESS: Initialized {len(default_suppliers)} packaging suppliers")
        else:
            print(f"OK: Found {supplier_count} active packaging suppliers")

        print("\n" + "=" * 60)
        print("DIAGNOSTIC COMPLETE")
        print("=" * 60)
        break

if __name__ == "__main__":
    asyncio.run(diagnose())

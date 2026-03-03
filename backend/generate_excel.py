# -*- coding: utf-8 -*-
"""
Generate Excel files for review
生成Excel文件供查看
"""
import asyncio
import sys
import os
from datetime import datetime
from sqlalchemy import text
from app.core.database import async_session
from app.services.excel_service import ExcelService

async def generate_excel_files():
    """Generate Excel files and save to disk"""
    print("\n" + "="*80)
    print("生成Excel文件")
    print("="*80)

    # Create output directory
    output_dir = "excel_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"\n[创建] 输出目录: {output_dir}")

    async with async_session() as db:
        # Find published packing plans
        query = text("""
            SELECT id, plan_name, version, status
            FROM packing_plans
            WHERE status = 'published'
            ORDER BY id DESC
            LIMIT 5
        """)
        result = await db.execute(query)
        plans = result.fetchall()

        if not plans:
            print("\n[错误] 没有找到已发布的装箱方案")
            return

        print(f"\n找到 {len(plans)} 个已发布的方案:\n")
        for idx, (plan_id, name, version, status) in enumerate(plans, 1):
            print(f"  {idx}. ID={plan_id}, 名称={name}, 版本=v{version}")

        # Export each plan
        for plan_id, name, version, status in plans[:3]:  # Export first 3
            print(f"\n" + "-"*80)
            print(f"导出方案: {name} (v{version})")
            print("-"*80)

            try:
                # Export packing list
                print(f"[导出] 装箱清单...")
                packing_excel = await ExcelService.export_packing_list(db, plan_id)

                # Generate filename
                safe_name = name.replace("/", "_").replace("\\", "_").replace(":", "_")
                packing_filename = f"{safe_name}_v{version}_装箱清单.xlsx"
                packing_path = os.path.join(output_dir, packing_filename)

                # Save file
                with open(packing_path, 'wb') as f:
                    f.write(packing_excel.getvalue())

                file_size = os.path.getsize(packing_path)
                print(f"[保存] {packing_path}")
                print(f"       文件大小: {file_size:,} bytes")

                # Export container list
                print(f"[导出] 箱件清单...")
                container_excel = await ExcelService.export_container_list(db, plan_id)

                container_filename = f"{safe_name}_v{version}_箱件清单.xlsx"
                container_path = os.path.join(output_dir, container_filename)

                with open(container_path, 'wb') as f:
                    f.write(container_excel.getvalue())

                file_size = os.path.getsize(container_path)
                print(f"[保存] {container_path}")
                print(f"       文件大小: {file_size:,} bytes")

            except Exception as e:
                print(f"[错误] 导出失败: {str(e)}")
                import traceback
                traceback.print_exc()

        print("\n" + "="*80)
        print("导出完成!")
        print("="*80)
        print(f"\n所有Excel文件已保存到: {os.path.abspath(output_dir)}")
        print(f"\n您可以打开以下目录查看:")
        print(f"  {os.path.abspath(output_dir)}")

        # List all files
        files = os.listdir(output_dir)
        if files:
            print(f"\n生成的文件列表:")
            for idx, filename in enumerate(sorted(files), 1):
                filepath = os.path.join(output_dir, filename)
                size = os.path.getsize(filepath)
                print(f"  {idx}. {filename} ({size:,} bytes)")

if __name__ == "__main__":
    # Set UTF-8 encoding for console output
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    asyncio.run(generate_excel_files())

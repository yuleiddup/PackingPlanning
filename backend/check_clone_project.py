import asyncio
from app.core.database import async_session
from sqlalchemy import text

async def check_clone_plans():
    async with async_session() as session:
        # 查找名称包含'副本'的方案
        result = await session.execute(text('''
            SELECT pp.id, pp.plan_name, pp.plan_code, pp.project_id,
                   p.project_code, p.project_name
            FROM packing_plans pp
            LEFT JOIN projects p ON pp.project_id = p.id
            WHERE pp.plan_name LIKE '%副本%'
            ORDER BY pp.id DESC
            LIMIT 10
        '''))
        plans = result.fetchall()

        if plans:
            print('\n找到包含"副本"的方案:')
            print('=' * 80)
            for plan in plans:
                print(f'方案ID: {plan[0]}')
                print(f'方案名称: {plan[1]}')
                print(f'方案编号: {plan[2]}')
                print(f'project_id: {plan[3]}')
                print(f'项目编号: {plan[4]}')
                print(f'项目名称: {plan[5]}')

                if not plan[3]:
                    print('❌ 问题: project_id为NULL - 克隆时未正确关联项目')
                elif not plan[4]:
                    print(f'❌ 问题: 项目ID {plan[3]} 在projects表中不存在或已删除')
                else:
                    print('✅ 正常: 项目关联正确')
                print('-' * 80)
        else:
            print('\n未找到包含"副本"的方案')

        # 检查所有项目
        print('\n\n所有项目列表:')
        print('=' * 80)
        projects_result = await session.execute(text('''
            SELECT id, project_code, project_name
            FROM projects
            ORDER BY id DESC
        '''))
        projects = projects_result.fetchall()
        for proj in projects:
            print(f'项目ID: {proj[0]}, 项目编号: {proj[1]}, 项目名称: {proj[2]}')

if __name__ == "__main__":
    asyncio.run(check_clone_plans())

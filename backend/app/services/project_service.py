from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import Optional
from fastapi import HTTPException, status
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectListResponse, ProjectResponse

class ProjectService:
    @staticmethod
    async def get_projects(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        search: Optional[str] = None
    ) -> ProjectListResponse:
        """获取项目列表"""
        query = select(Project).options(selectinload(Project.creator))

        # 过滤条件
        filters = []
        if status:
            filters.append(Project.status == status)

        if search:
            filters.append(
                Project.project_name.contains(search) |
                Project.project_code.contains(search)
            )

        if filters:
            query = query.where(*filters)

        # 获取总数
        count_query = select(func.count()).select_from(select(Project).where(*filters).subquery() if filters else Project)
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # 获取数据
        query = query.offset(skip).limit(limit).order_by(Project.created_at.desc())
        result = await db.execute(query)
        projects = result.scalars().all()

        # 转换为包含 created_by_name 的响应
        items = []
        for project in projects:
            # 优先使用 full_name，如果没有则使用 username
            creator_name = None
            if project.creator:
                creator_name = project.creator.full_name or project.creator.username

            item = ProjectResponse(
                id=project.id,
                project_code=project.project_code,
                project_name=project.project_name,
                description=project.description,
                factory=project.factory,
                status=project.status,
                created_by=project.created_by,
                created_by_name=creator_name,
                created_at=project.created_at,
                updated_at=project.updated_at
            )
            items.append(item)

        return ProjectListResponse(
            items=items,
            total=total,
            page=(skip // limit) + 1,
            size=limit,
            pages=(total + limit - 1) // limit
        )

    @staticmethod
    async def create_project(db: AsyncSession, project: ProjectCreate, user_id: int = None) -> Project:
        """创建项目"""
        # 检查项目编号是否已存在
        query = select(Project).where(Project.project_code == project.project_code)
        result = await db.execute(query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Project code {project.project_code} already exists"
            )

        project_data = project.dict()
        if user_id:
            project_data['created_by'] = user_id

        db_project = Project(**project_data)
        db.add(db_project)
        await db.commit()
        await db.refresh(db_project)
        return db_project

    @staticmethod
    async def get_project(db: AsyncSession, project_id: int) -> Optional[Project]:
        """获取项目详情"""
        query = select(Project).options(selectinload(Project.creator)).where(Project.id == project_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_project(
        db: AsyncSession, project_id: int, project: ProjectUpdate
    ) -> Optional[Project]:
        """更新项目"""
        db_project = await ProjectService.get_project(db, project_id)
        if not db_project:
            return None

        update_data = project.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_project, field, value)

        await db.commit()
        await db.refresh(db_project)
        return db_project

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: int) -> bool:
        """删除项目"""
        db_project = await ProjectService.get_project(db, project_id)
        if not db_project:
            return False

        await db.delete(db_project)
        await db.commit()
        return True
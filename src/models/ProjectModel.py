from .BaseDataModel import BaseDataModel
from .db_schemes import Project
from .enums.DataBaseEnum import DataBaseEnum
from sqlalchemy.future import select
from sqlalchemy import func


class ProjectModel(BaseDataModel):

    def __init__(self,db_client:object):
        super().__init__(db_client=db_client)
        self.db_client = db_client
        
    # static function to call instractor and call async function to create indexes
    @classmethod
    async def create_instance(cls,db_client:object):
        instance = cls(db_client)
        return instance

    async def create_project(self,project:Project):
        async with self.db_client() as session:
            async with session.begin():
                session.add(project)

            await session.commit()
            await session.refresh(project)
            return project

    async def get_project_or_create_one(self,project_id:str):
        async with self.db_client() as session:
            async with session.begin():
                query = await session.execute(
                    select(Project).where(Project.id == int(project_id))
                )
                project = query.scalar_one_or_none()
                if project is None:
                    # create new Project by using Data Model 
                    project = Project(id=project_id)
                    project = await self.create_project(project=project)                  
                return project


    async def get_all_projects(self,page:int=1,page_size:int=10):
        async with self.db_client() as session:
            async with session.begin():
                total_count = await session.execute(
                    select(func.count(Project.id)
                )).scalar_one() # scalar_one to excute 

                total_pages = total_count // page_size

                if total_count % page_size > 0:
                    total_pages += 1

                query = select(Project).offset((page - 1) * page_size).limit(page_size)
                result = await session.execute(query)
                projects = result.scalars().all()
                return projects , total_pages
            
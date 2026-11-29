from .minirag_base import SQLAlchecmyBase
from sqlalchemy import Column , Integer , DateTime , func


class Project(SQLAlchecmyBase):

    __tablename__ = "projects"

    project_id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    updated_at = Column(DateTime(timezone=True),onupdate=func.now(),nullable=True)
    
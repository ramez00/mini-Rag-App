from .minirag_base import SQLAlchecmyBase
from sqlalchemy import Column , Integer , DateTime , func
from sqlalchemy.orm import relationship


class Project(SQLAlchecmyBase):

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    updated_at = Column(DateTime(timezone=True),onupdate=func.now(),nullable=True)

    chunks = relationship("data_chunk", back_populates="project")
    assets = relationship("Asset", back_populates="project")
    
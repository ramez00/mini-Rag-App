from .minirag_base import SQLAlchecmyBase
from sqlalchemy import Column , Integer , DateTime , func , String , ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship


class Assets(SQLAlchecmyBase):

    __tablename__ = "assets"

    asset_id = Column(Integer, primary_key=True, autoincrement=True)

    asset_type = Column(String , nullable = False)
    asset_name = Column(String , nullable = False)
    asset_size = Column(Integer , nullable = False)
    asset_config = Column(JSONB, nullable = True)

    created_at = Column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    updated_at = Column(DateTime(timezone=True),onupdate=func.now(),nullable=True)
    
    # Relation 
    asset_project_id = Column(Integer , ForeignKey("projects.project_id"),nullable = False)

    project = relationship("Project", back_populates="assets")
    chunks = relationship("Chunk", back_populates="assets")

    # create Indexes 

    __table_args__ = (
        Index("ix_asset_project_id",asset_project_id),
        Index("ix_asset_type",asset_type)
    )


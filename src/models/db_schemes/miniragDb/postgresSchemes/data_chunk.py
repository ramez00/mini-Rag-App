from .minirag_base import SQLAlchecmyBase
from sqlalchemy import Column , Integer , DateTime , func ,String, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from pydantic import BaseModel

class data_chunk(SQLAlchecmyBase):

    __tablename__ = "chunks"

    chunk_id = Column(Integer, primary_key=True, autoincrement=True)

    chunk_text = Column(String,nullable = False)
    chunk_metadata = Column(JSONB, nullable = True)
    chunk_order = Column(Integer,nullable=False)

    created_at = Column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    updated_at = Column(DateTime(timezone=True),onupdate=func.now(),nullable=True)
    

    chunk_project_id = Column(Integer , ForeignKey("projects.project_id"),nullable=False)
    chunk_asset_id = Column(Integer, ForeignKey("assets.asset_id"),nullable=False)

    project = relationship("Project", back_populates="chunks")
    asset = relationship("Asset", back_populates="chunks")

    __table_args__ = (
        Index("ix_chunk_project_id",chunk_project_id),
        Index("ix_chunk_asset_id",chunk_asset_id)
    )

class RetrievedDocument(BaseModel):
     text:str
     score: float

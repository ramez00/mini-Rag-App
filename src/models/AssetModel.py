from .BaseDataModel import BaseDataModel
from .db_schemes import Assets
from .enums.DataBaseEnum import DataBaseEnum
from bson import ObjectId
from sqlalchemy.future import select


class AssetModel(BaseDataModel):

    def __init__(self, db_client: object):
        super().__init__(db_client=db_client)
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        return instance

    async def create_asset(self, asset: Assets):
        async with self.db_client() as session:
            async with session.begin():
                session.add(asset)
            await session.commit()
            await session.refresh(asset)
            return asset

    async def get_all_project_assets(self, asset_project_id: str, asset_type: str):
        async with self.db_client() as session:
            result = await session.execute(
                select(Assets).where(
                    Assets.asset_project_id == int(asset_project_id),
                    Assets.asset_type == asset_type
                )
            )
            assets = result.scalars().all()
        return assets

    async def get_asset_record(self, asset_project_id: str, asset_name: str):
        async with self.db_client() as session:
            result = await session.execute(
                select(Assets).where(
                    Assets.asset_project_id == int(asset_project_id),
                    Assets.asset_name == asset_name
                )
            )
            asset = result.scalar_one_or_none()
        return asset
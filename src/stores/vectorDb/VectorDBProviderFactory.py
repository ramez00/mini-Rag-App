from .providers import QdrantDB , PgVectorProvider
from .VectorDBEnums import VectorDBEnums
from controllers.BaseController import BaseController
from sqlalchemy.orm import sessionmaker

class VectorDBProviderFactory():
    def __init__(self,config, db_client: sessionmaker):
        self.config = config
        self.base_controller = BaseController()
        self.db_client = db_client


    def create(self, provider: str):
        if provider == VectorDBEnums.QDRANT.value:
            qdrant_db_client = self.base_controller.get_database_path(self.config.VECTOR_DB_PATH)
            return QdrantDB(
                db_client = qdrant_db_client,
                default_vector_size = self.config.VECTOR_DB_DEFAULT_VECTOR_SIZE,
                distance_method = self.config.VECTOR_DB_DISTANCE_METHOD,
                index_threshold = self.config.VECTOR_DB_PGVECTOR_INDEX_THRESHOLD
            )

        if provider == VectorDBEnums.PGVECTOR.value:
            return PgVectorProvider(
                db_client = self.db_client,
                default_vector_size = self.config.VECTOR_DB_DEFAULT_VECTOR_SIZE,
                distance_method = self.config.VECTOR_DB_DISTANCE_METHOD,
                index_threshold = self.config.VECTOR_DB_PGVECTOR_INDEX_THRESHOLD
            )

from ..VectorDBInterface import VectorDBInterface
from ..VectorDBEnums import DistanceMethodEnums , PgVectorTableSchemaEnums, PgVectorDistanceMethodEnums, PgVectorIndexTypeEnums
from typing import List, Dict
from models.db_schemes import RetrievedDocument
from sqlalchemy import text as sql_text
import logging
import json 

class PgVectorProvider(VectorDBInterface):
    def __init__(self, db_client: str, default_vector_size: int = 786,
                  distance_method: str = None,index_threshold: int = 100):
        
        self.db_client = db_client
        self.default_vector_size = default_vector_size
        self.distance_method = distance_method
        self.index_threshold = index_threshold

        self.pgvector_table_prefix = PgVectorTableSchemaEnums._PREFIX.value
        self.logger = logging.getLogger("uvicorn")
        self.default_index_name = lambda collection_name: f"{collection_name}_vector_idx"

    async def connect(self):
        async with self.db_client.connect() as session:
            self.logger.info("Connected to PostgreSQL database.")
            async with session.begin():
                await session.execute(sql_text(f"CREATE EXTENSION IF NOT EXISTS vector;"))
                await session.commit()

    async def disconnect(self):
        pass

    async def is_collection_existed(self, collection_name:str):
        table_exists = None
        async with self.db_client.connect() as session:
            async with session.begin():
                list_tbl = sql_text(f"SELECT tablename FROM pg_tables WHERE tablename = :collection_name")
                result = await session.execute(list_tbl, {"collection_name": collection_name})
                table_exists = result.scalar_one_or_none()
        return table_exists

    async def list_all_collection(self):
        collections = []
        async with self.db_client.connect() as session:
            async with session.begin():
                list_tbl = sql_text(f"SELECT tablename FROM pg_tables WHERE tablename LIKE :prefix")
                result = await session.execute(list_tbl, {"prefix": f"{self.pgvector_table_prefix}%"})
                collections = result.scalars().all()
        return collections

    async def get_collection_info(self, collection_name:str):
        collection_info = {}
        async with self.db_client.connect() as session:
            async with session.begin():
                list_tbl = sql_text(f"SELECT * FROM pg_tables WHERE tablename = :collection_name")
                result = await session.execute(list_tbl, {"collection_name": collection_name})
                table_info = result.fetchone()
                if table_info:
                    collection_info["tablename"] = table_info.tablename
                    collection_info["schemaname"] = table_info.schemaname
                    collection_info["tableowner"] = table_info.tableowner
                    collection_info["tablespace"] = table_info.tablespace
                    collection_info["hasindexes"] = table_info.hasindexes

        return collection_info

    async def delete_collection(self, collection_name:str):
        async with self.db_client.connect() as session:
            async with session.begin():
                drop_tbl = sql_text(f"DROP TABLE IF EXISTS :collection_name;")
                await session.execute(drop_tbl, {"collection_name": collection_name})
                await session.commit()

    async def create_collection(self, collection_name:str,
                                embedding_size:int,
                                do_reset: bool = False):
        async with self.db_client.connect() as session:
            async with session.begin():
                if do_reset:
                    drop_tbl = sql_text(f"DROP TABLE IF EXISTS :collection_name;")
                    await session.execute(drop_tbl, {"collection_name": collection_name})
                create_tbl = sql_text(f"""
                    CREATE TABLE IF NOT EXISTS :collection_name (
                        id SERIAL PRIMARY KEY,
                        text TEXT,
                        vector VECTOR(:embedding_size),
                        metadata JSONB
                    );
                """)
                await session.execute(create_tbl, {"collection_name": collection_name, "embedding_size": embedding_size})
            await session.commit()

    async def delete_collection(self, collection_name:str):
        async with self.db_client.connect() as session:
            async with session.begin():
                self.logger.info(f"Deleting collection: {collection_name}")
                drop_tbl = sql_text(f"DROP TABLE IF EXISTS :collection_name;")
                await session.execute(drop_tbl, {"collection_name": collection_name})
                await session.commit()
        return True

    async def create_collection(self, collection_name:str,
                                embedding_size:int,
                                do_reset: bool = False):
        if do_reset:
            _ = await self.delete_collection(collection_name)

        is_existed = await self.is_collection_existed(collection_name)
        if is_existed:
            self.logger.info(f"Collection '{collection_name}' already exists. Skipping creation.")
            return False    
        
        async with self.db_client.connect() as session:
            async with session.begin():
                create_tbl = sql_text(f"""
                CREATE TABLE IF NOT EXISTS {collection_name} (
                    {PgVectorTableSchemaEnums.ID.value} BIGSERIAL PRIMARY KEY,
                    {PgVectorTableSchemaEnums.TEXT.value} TEXT,
                    {PgVectorTableSchemaEnums.VECTOR.value} VECTOR({embedding_size}),
                    {PgVectorTableSchemaEnums.METADATA.value} JSONB DEFAULT '{{}}'::jsonb,
                    {PgVectorTableSchemaEnums.CHUNK_ID.value} INTEGER,
                    FOREIGN KEY ({PgVectorTableSchemaEnums.CHUNK_ID.value}) REFERENCES chunks(chunk_id) ON DELETE CASCADE
                )
                """)
                await session.execute(create_tbl)
                await session.commit()
        return True

    async def is_index_existed(self, collection_name:str):
        index_name = self.default_index_name(collection_name)

        index_exists = None
        async with self.db_client.connect() as session:
            async with session.begin():
                list_idx = sql_text(f"SELECT indexname FROM pg_indexes WHERE tablename = :collection_name AND indexname = :index_name")
                result = await session.execute(list_idx, {"collection_name": collection_name, "index_name": index_name})
                index_exists = result.scalar_one_or_none()
        return bool(index_exists)

    async def create_index(self, collection_name:str,
                            index_type:str = PgVectorIndexTypeEnums.HNSW.value):

        is_index_existed = await self.is_index_existed(collection_name)
        if is_index_existed:
            self.logger.info(f"Index for collection '{collection_name}' already exists. Skipping index creation.")
            return False

        async with self.db_client.connect() as session:
            async with session.begin():
                count_query = sql_text(f"SELECT COUNT(*) FROM {collection_name}")
                result = await session.execute(count_query)
                row_count = result.scalar_one()

                if row_count < self.index_threshold:
                    self.logger.info(f"Collection '{collection_name}' has {row_count} rows, which is below the index threshold of {self.index_threshold}. Skipping index creation.")
                    return False

                index_name = self.default_index_name(collection_name)
                create_idx = sql_text(f"""
                    CREATE INDEX {index_name} ON {collection_name}
                    USING {index_type} ({PgVectorTableSchemaEnums.VECTOR.value} {self.distance_method})
                """)
                await session.execute(create_idx)
                await session.commit()

    async def reset_vector_index(self, collection_name:str,
                            index_type:str = PgVectorIndexTypeEnums.HNSW.value):

        is_index_existed = await self.is_index_existed(collection_name)
        if not is_index_existed:
            self.logger.info(f"Index for collection '{collection_name}' does not exist. Skipping index deletion.")
            return False
        
        index_name = self.default_index_name(collection_name)

        async with self.db_client.connect() as session:
            async with session.begin():
                drop_idx = sql_text(f"DROP INDEX IF EXISTS {index_name}")
                await session.execute(drop_idx)
                await session.commit()

        return await self.create_index(collection_name, index_type=index_type)
    
    async def insert_one(self, collection_name: str, text: str, vector: list,
                          metadata: dict = None, record_id: str = None):
        
        is_collection_existed = await self.is_collection_existed(collection_name)

        if not is_collection_existed:
                        self.logger.error(f"Collection '{collection_name}' does not exist. Please create the collection first.")
                        return False

        if not record_id:
            self.logger.error("Record ID is required for inserting a record.")
            return False
        
        async with self.db_client.connect() as session:
            async with session.begin():
                insert_query = sql_text(f"""
                    INSERT INTO {collection_name} ({PgVectorTableSchemaEnums.TEXT.value},
                      {PgVectorTableSchemaEnums.VECTOR.value}, 
                      {PgVectorTableSchemaEnums.METADATA.value},
                      {PgVectorTableSchemaEnums.CHUNK_ID.value})
                    VALUES (:text, :vector, :metadata, :chunk_id)
                """)
                await session.execute(insert_query, {
                    "text": text,
                    "vector": "[" + ",".join(map(str, vector)) + "]",  # Convert list to string representation
                    "metadata": json.dumps(metadata) if metadata else None, #metadata with default value of None
                    "chunk_id": record_id})
                await session.commit()
        return True

    async def insert_many(self, collection_name: str, texts: list,
                          vectors: list, metadata: list = None,
                          record_ids: list = None, batch_size: int = 50):
        
        is_collection_existed = await self.is_collection_existed(collection_name)

        if not is_collection_existed:
            self.logger.error(f"Collection '{collection_name}' does not exist. Please create the collection first.")
            return False

        if not record_ids or len(record_ids) != len(vectors) or len(record_ids) != len(texts):
            self.logger.error("Record IDs are required for inserting records and must match the number of texts / vectors.")
            return False
        
        async with self.db_client.connect() as session:
            async with session.begin():
                for i in range(0, len(texts), batch_size):
                    batch_texts = texts[i:i + batch_size]
                    batch_vectors = vectors[i:i + batch_size]
                    batch_metadata = metadata[i:i + batch_size] if metadata else [None] * len(batch_texts)
                    batch_record_ids = record_ids[i:i + batch_size]

                    insert_query = sql_text(f"""
                        INSERT INTO {collection_name} ({PgVectorTableSchemaEnums.TEXT.value},
                          {PgVectorTableSchemaEnums.VECTOR.value}, 
                          {PgVectorTableSchemaEnums.METADATA.value},
                          {PgVectorTableSchemaEnums.CHUNK_ID.value})
                        VALUES (:text, :vector, :metadata, :chunk_id)
                    """)
                    for text, vector, meta, record_id in zip(batch_texts, batch_vectors, batch_metadata, batch_record_ids):
                        await session.execute(insert_query, {
                            "text": text,
                            "vector": "[" + ",".join(map(str, vector)) + "]",  # Convert list to string representation
                            "metadata": json.dumps(meta) if meta else None,
                            "chunk_id": record_id})
                await session.commit()

        return True

    async def search_by_vector(self, collection_name:str, vector: list , limit: int):

        is_collection_existed = await self.is_collection_existed(collection_name)

        if not is_collection_existed:
            self.logger.error(f"Collection '{collection_name}' does not exist. Please create the collection first.")
            return []

        distance_method = self.distance_method or PgVectorDistanceMethodEnums.L2.value

        async with self.db_client.connect() as session:
            async with session.begin():
                search_query = sql_text(f"""
                    SELECT 
                           {PgVectorTableSchemaEnums.TEXT.value}, 
                           1 - {PgVectorTableSchemaEnums.VECTOR.value} @> :vector AS similarity 
                    FROM {collection_name}
                    ORDER BY similarity DESC
                    LIMIT :limit
                """)
                result = await session.execute(search_query, {
                    "vector": "[" + ",".join(map(str, vector)) + "]",  # Convert list to string representation
                    "limit": limit})
                rows = result.fetchall()

        retrieved_documents = []
        for row in rows:
            retrieved_documents.append(RetrievedDocument(
                text=row[0],
                score=row[1]
            ))

        return retrieved_documents
            
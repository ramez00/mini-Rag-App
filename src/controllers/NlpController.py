from .BaseController import BaseController
from models.db_schemes import Project , data_chunk
from stores.llm.LLMEnums import DocumentTypeEnum
from typing import List
import logging
import json

logger = logging.getLogger("uvicorn")

class NlpController(BaseController):

    def __init__(self, vectordb_client, generation_client , embedding_client , template_parser):
        super().__init__()

        self.vectordb_client = vectordb_client
        self.generation_client = generation_client
        self.embedding_client = embedding_client
        self.template_parser = template_parser

    def create_collection_name(self, project_id:str):
        return f"collection_{self.vectordb_client.default_vector_size}_{project_id}".strip()

    async def reset_vector_db_collection(self, project: Project):
        collection_name = self.create_collection_name(project.id)
        return await self.vectordb_client.delete_collection(collection_name)

    async def get_vector_db_collection_info(self, project: Project):
        collection_name = self.create_collection_name(project.id)
        collection_info = await self.vectordb_client.get_collection_info(collection_name)

        return json.loads(
            json.dumps(collection_info,default=lambda x: x.__dict__)
        )

    async def index_into_vector_db(self, project: Project , chunks: List[data_chunk],chunks_ids : List[int],do_reset:bool=False):
        
        collection_name = self.create_collection_name(project.id)

        texts = [ c.chunk_text for c in chunks ]
        metadata = [ c.chunk_metadata for c in  chunks]

        try:
            vectors = self.embedding_client.embed_text(text=texts,
                                                        document_type=DocumentTypeEnum.DOCUMENT.value)
        except Exception as e:
            logger.error(f"Embedding failed during indexing: {e}")
            return False

         # Create collection if not exists
        _ =  await self.vectordb_client.create_collection(
            collection_name=collection_name,
            embedding_size=self.embedding_client.embedding_size,
            do_reset=do_reset,
        )

         # Insert into vector db
        _ = await self.vectordb_client.insert_many(
            collection_name=collection_name,
            texts=texts,
            metadata=metadata,
            vectors=vectors,
            record_ids=chunks_ids,
        )

        return True

    async def search_vector_db_collection(self,project:Project , text:str ,limit: int = 10):
        
        collection_name = self.create_collection_name(project.id)
        query_vector = None

        try:
            vectors = self.embedding_client.embed_text(text=text,document_type = DocumentTypeEnum.QUERY.value)
        except Exception as e:
            logger.error(f"Embedding failed during search: {e}")
            return False

        if not vectors or len(vectors) == 0 or not vectors[0] or len(vectors[0]) == 0:
            return False

        if isinstance(vectors, list) and len(vectors) > 0:
            query_vector = vectors[0]

        result = await self.vectordb_client.search_by_vector(
            collection_name = collection_name,
            vector = query_vector,
            limit = limit
        )

        if not result:
            return False

        return  result

    async def answer_rag_question(self,project:Project , query:str ,limit: int = 10):

        answer , full_prompt , chat_history = None , None , None

        retrieved_data = await self.search_vector_db_collection(
            project=project,
            text=query,
            limit=limit
        )

        if not retrieved_data or len(retrieved_data) == 0 :
            return answer , full_prompt , chat_history

        system_prompt = self.template_parser.get("rag","system_prompt")

        documents_prompt = "\n".join([
            self.template_parser.get("rag","document_prompt",{
                "doc_num": idx + 1,
                "chunk_text": self.generation_client.process_text(doc.text),
            })
            for idx , doc in enumerate(retrieved_data)
        ])

        footer_prompt = self.template_parser.get("rag","footer_prompt",{ 
            "query" : query 
            })

        chat_history = [
            self.generation_client.construct_prompt(
                prompt = system_prompt,
                role = self.generation_client.enums.SYSTEM.value
            )
        ]

        full_prompt = "\n\n".join([ documents_prompt , footer_prompt])

        try:
            answer = self.generation_client.generate_text(
                prompt = full_prompt,
                chat_history = chat_history
            )
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            return None, None, None

        return answer , full_prompt , chat_history

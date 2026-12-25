from celery_app import celery_app , get_setup_utils
from helpers.config import get_settings
import asyncio

from fastapi.responses import JSONResponse
from controllers import NlpController
from models import ResponseConstants
from models.ProjectModel import ProjectModel 
from models.ChunkModel import ChunkModel
from tqdm.auto import tqdm 

import logging
logger = logging.getLogger(__name__)

@celery_app.task(
                 bind=True, name="tasks.data_indexing.index_data_content",
                 autoretry_for=(Exception,),
                 retry_kwargs={'max_retries': 3, 'countdown': 60}
                )

def index_data_content(self, project_id:int, do_reset:int):
    
    return asyncio.run(
        _index_data_content(self, project_id, do_reset)
    )

async def _index_data_content(task_instance, project_id:int, do_reset:int):

    db_engine, vectordb_client = None, None
        
    try:
            (db_engine, db_client, llm_provider_factory, 
            vectordb_provider_factory,
            generation_client, embedding_client,
            vectordb_client, template_parser) = await get_setup_utils()

            project_model = await ProjectModel.create_instance(db_client=db_client)
        
            chunk_model = await ChunkModel.create_instance(db_client=db_client)
            
            project = await project_model.get_project_or_create_one(project_id=project_id)
        
            if not project:
                  
                logger.warning(f"No files found for project_id: {project_id}")
                task_instance.update_state(
                  state="FAILURE",
                  meta={
                        "signal": ResponseConstants.PROJECT_NOT_FOUND_ERROR.value,
                    }
                )
                raise Exception(f"No files found for project_id: {project_id}")
                  
            nlp_controller = NlpController(
                vectordb_client = vectordb_client,
                generation_client = generation_client,
                embedding_client = embedding_client,
                template_parser=template_parser
            )
        
            has_record = True
            page_no = 1
            inserted_item_count = 0
            idx = 0
        
            collection_name = nlp_controller.create_collection_name(project_id=project_id)
        
            _ = await vectordb_client.create_collection(
                    collection_name=collection_name,
                    embedding_size=embedding_client.embedding_size,
                    do_reset=do_reset
                )

            logger.warning("setup utils were loaded! ")
        
            total_chunks = await chunk_model.count_project_chunks(project_id=project.id)
            logger.info(f"Total chunks to index for project {project_id}: {total_chunks}")
            pbar = tqdm(total=total_chunks, desc=f"Indexing chunks for project {project_id}", position=0)
        
        
            while has_record:
                page_chunks = await chunk_model.get_project_chunks(project.id,page_no=page_no)
                if len(page_chunks):
                    page_no += 1
        
                if not page_chunks or len(page_chunks) == 0:
                    has_record = False
                    break
        
                chunks_ids = [c.chunk_id for c in page_chunks]
        
        
                is_inserted = await nlp_controller.index_into_vector_db(
                    project=project,
                    chunks=page_chunks,
                    chunks_ids = chunks_ids
                )
        
                if not is_inserted:
                    logger.warning(f"No files found for project_id: {project_id}")
                    task_instance.update_state(
                    state="FAILURE",
                    meta={
                            "signal": ResponseConstants.PROJECT_NOT_FOUND_ERROR.value,
                        }
                    )
                    raise Exception(f"No files found for project_id: {project_id}")
        
                inserted_item_count += len(page_chunks)
                pbar.update(len(page_chunks))
        
            pbar.close()

            task_instance.update_state(
                state="SUCCESS",
                meta={
                    "signal": ResponseConstants.INSERT_INTO_DATABASE_SUCCESS.value,
                    "inserted_item" : inserted_item_count
                }
            )

            return {
                 "signal":ResponseConstants.INSERT_INTO_DATABASE_SUCCESS.value,
                 "inserted_item" : inserted_item_count
            }


    except Exception as e:
            logger.error(f"Task failed: {str(e)}")
            raise
    finally:
        try:
            if db_engine:
                await db_engine.dispose()
                    
            if vectordb_client:
                await vectordb_client.disconnect()
        except Exception as e:
                    logger.error(f"Task failed while cleaning: {str(e)}")

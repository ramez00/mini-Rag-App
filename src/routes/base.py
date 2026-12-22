from fastapi import FastAPI , APIRouter , Depends
from helpers import get_settings , Settings
from time import sleep
import logging

logger = logging.getLogger("uvicorn.error")

base_router = APIRouter(
    prefix="/api/v1",
    tags=["api_v1"],
)


@base_router.get("/")
async def welcome(settings: Settings = Depends(get_settings)):
    app_name = settings.APP_NAME
    app_version = settings.APP_VERSION
    return {
        "message": "Welcome to the application!",
        "app_name": app_name,
        "app_version": app_version
    }

@base_router.get("/send_report")
async def send_report(app_settings: Settings = Depends(get_settings)):

    for ix in range(10):
        logger.info(f"Send Email to user : {ix}")
        sleep(3)

    return {
        "success" : True,
        "message" : "send 10 emails."
    }  
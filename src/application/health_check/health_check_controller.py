from datetime import datetime

from fastapi import APIRouter

from src.core.utils.config_reader import ConfigReader
from .dtos.health_check_dto import HealthCheckDto


class HealthCheckController:
    def __init__(self):
        super(HealthCheckController, self).__init__()
        self._config = ConfigReader()

    def api(self):
        router = APIRouter(
            prefix="",
            tags=["Health Check"],
            responses={404: {"description": "Not found"}},
        )

        @router.get("/version", response_model=HealthCheckDto)
        async def get_version():
            return HealthCheckDto(version=self._config.get_app_version(),
                                  datetime=datetime.now().isoformat())

        return router

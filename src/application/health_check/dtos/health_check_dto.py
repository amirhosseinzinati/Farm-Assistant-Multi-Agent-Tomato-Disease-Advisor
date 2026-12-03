from pydantic import BaseModel


class HealthCheckDto(BaseModel):
    version: str
    datetime: str

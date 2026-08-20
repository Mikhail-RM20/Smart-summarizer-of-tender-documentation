from typing import Optional

from pydantic import BaseModel, Field


class TenderOut(BaseModel):
    result: bool = Field(
        ...,
        title="Ответ, после получения тендера.",
        description="При успешном получении тендера возвращается True, иначе False.",
    )

    description: Optional[str] = Field(
        ...,
        title="Описание ответа, после получения тендера.",
        description="При успешном/не успешном получении твита придет ответ с объяснением причины.",
    )
    data: Optional[dict] = None


class TenderCreate(BaseModel):
    filename: str = (
        Field(
            ...,
            min_length=1,
            max_length=250,
        ),
    )

    filepath: str = Field(
        ...,
        min_length=1,
        max_length=500,
    )

import re
import uuid
from typing import List, Optional

from pydantic import BaseModel, Field, computed_field, field_validator


class DefaultImage(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    image_link: str

    @field_validator("image_link", mode="before")
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("must be a non-empty string")
        return v.strip()


class LocalizedImage(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    product_id: str
    brief_id: str

    image_link: str
    image_link_landscape: str
    image_link_portrait: str
    target_region_market: str
    target_audience: str
    campaign_message: str
    generation_prompt: str
    model_used: str

    @field_validator(
        "brief_id",
        "image_link",
        "image_link_landscape",
        "image_link_portrait",
        "target_region_market",
        "target_audience",
        "campaign_message",
        "generation_prompt",
        "model_used",
        mode="before",
    )
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("must be a non-empty string")
        return v.strip()


class Product(BaseModel):
    name: str
    description: str
    default_image: Optional[uuid.UUID] = None

    @computed_field
    @property
    def id(self) -> str:
        return re.sub(r"[^a-z0-9]+", "_", self.name.lower()).strip("_")

    @field_validator("name", "description", mode="before")
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("must be a non-empty string")
        return v.strip()


class Brief(BaseModel):
    name: str
    product_ids: List[str]
    target_region_market: str
    target_audience: str
    campaign_message: str

    @computed_field
    @property
    def id(self) -> str:
        return re.sub(r"[^a-z0-9]+", "_", self.name.lower()).strip("_")

    @field_validator(
        "name",
        "target_region_market",
        "target_audience",
        "campaign_message",
        mode="before",
    )
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("must be a non-empty string")
        return v.strip()

    @field_validator("product_ids", mode="after")
    @classmethod
    def require_at_least_one_product(cls, v: List[uuid.UUID]) -> List[uuid.UUID]:
        if len(v) == 0:
            raise ValueError("must contain at least one product ID")
        return v

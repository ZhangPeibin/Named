from pydantic import BaseModel, ConfigDict, Field

from discovery.schemas import DiscoveryOut


class PhotoObject(BaseModel):
    model_config = ConfigDict(extra="ignore")

    label_en: str = Field(min_length=1, max_length=120)
    label_zh: str = Field(min_length=1, max_length=120)
    confidence: float = Field(ge=0, le=1)
    box: list[float] = Field(min_length=4, max_length=4)
    reason: str = Field(default="", max_length=300)


class PhotoScanOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    objects: list[PhotoObject] = Field(default_factory=list, max_length=10)
    warnings: list[str] = Field(default_factory=list)


class PhotoObjectOut(BaseModel):
    id: str
    label_en: str
    label_zh: str
    confidence: float
    box: list[float]


class PhotoScanOut(BaseModel):
    id: str
    width: int
    height: int
    image_url: str
    objects: list[PhotoObjectOut] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class PhotoScanAddRequest(BaseModel):
    object_ids: list[str] = Field(min_length=1, max_length=10)


class PhotoScanAddOut(BaseModel):
    items: list[DiscoveryOut] = Field(default_factory=list)

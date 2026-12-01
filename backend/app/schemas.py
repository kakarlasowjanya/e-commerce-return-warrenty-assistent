from pydantic import BaseModel
from pydantic import Field, field_validator, model_validator


class HealthResponse(BaseModel):
    status: str
    service: str


class DocumentUploadResponse(BaseModel):
    document_id: str
    brand_name: str
    source_document: str
    chunks_indexed: int
    page_numbers: list[int]


class BrandsResponse(BaseModel):
    brands: list[str]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    brand_name: str = Field(min_length=1, max_length=100)

    @field_validator("question", "brand_name")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field cannot be blank.")
        return normalized


class PolicySource(BaseModel):
    brand_name: str
    source_document: str
    page_number: int | None = None


class AnswerResponse(BaseModel):
    brand_name: str
    answer: str
    sources: list[PolicySource]


class CompareRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    brand_names: list[str] = Field(min_length=2, max_length=5)

    @field_validator("question")
    @classmethod
    def reject_blank_question(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Question cannot be blank.")
        return normalized

    @field_validator("brand_names")
    @classmethod
    def normalize_brands(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]
        if any(not value for value in normalized):
            raise ValueError("Brand names cannot be blank.")
        return normalized

    @model_validator(mode="after")
    def require_unique_brands(self) -> "CompareRequest":
        if len({brand.casefold() for brand in self.brand_names}) != len(
            self.brand_names
        ):
            raise ValueError("Choose each brand only once.")
        return self


class CompareResponse(BaseModel):
    question: str
    comparisons: list[AnswerResponse]

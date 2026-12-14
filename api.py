from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from database import CountryAlreadyExistsError, CountryDatabaseManager


app = FastAPI(
    title="Country Data Pipeline API",
    description="REST microservice exposing CRUD operations for country data stored in SQLite.",
    version="1.0.0",
)

db = CountryDatabaseManager()


class CountryBase(BaseModel):
    capital: str = Field(..., description="Capital city name")
    population: int = Field(..., ge=0, description="Population count")
    area: float = Field(..., ge=0.0, description="Land area in square kilometers")


class CountryCreate(CountryBase):
    country_name: str = Field(..., min_length=1, description="Unique country name (natural primary key)")

    @field_validator("country_name")
    @classmethod
    def validate_country_name_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("country_name must not be blank or whitespace-only.")
        return cleaned


class CountryUpdate(BaseModel):
    capital: Optional[str] = Field(default=None, description="Updated capital city name")
    population: Optional[int] = Field(default=None, ge=0, description="Updated population count")
    area: Optional[float] = Field(default=None, ge=0.0, description="Updated area in square kilometers")


class CountryResponse(CountryBase):
    country_name: str


@app.get("/countries", response_model=List[CountryResponse], summary="Retrieve all stored countries")
def get_all_countries() -> List[Dict]:
    return db.get_all_countries()


@app.get(
    "/countries/{country_name}",
    response_model=CountryResponse,
    summary="Retrieve a single country by name",
)
def get_country(country_name: str) -> Dict:
    country = db.get_country(country_name)
    if country is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country '{country_name}' not found.",
        )
    return country


@app.post(
    "/countries",
    response_model=CountryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new country entry",
)
def create_country(payload: CountryCreate) -> Dict:
    try:
        return db.create_country(
            country_name=payload.country_name,
            capital=payload.capital,
            population=payload.population,
            area=payload.area,
        )
    except CountryAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@app.put(
    "/countries/{country_name}",
    response_model=CountryResponse,
    summary="Update an existing country entry",
)
def update_country(country_name: str, payload: CountryUpdate) -> Dict:
    updated = db.update_country(
        country_name=country_name,
        capital=payload.capital,
        population=payload.population,
        area=payload.area,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country '{country_name}' not found.",
        )
    return updated


@app.delete("/countries/{country_name}", summary="Delete a country entry by name")
def delete_country(country_name: str) -> Dict[str, str]:
    deleted = db.delete_country(country_name)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country '{country_name}' not found.",
        )
    return {"message": f"Country '{country_name}' deleted successfully."}

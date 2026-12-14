import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "countries.db"


class CountryAlreadyExistsError(Exception):
    """Raised when attempting to insert a country that already exists."""


class CountryDatabaseManager:
    """OOP SQLite manager for country records using country_name as the natural primary key."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._initialize_table()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_table(self) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS countries (
                    country_name TEXT PRIMARY KEY,
                    capital TEXT NOT NULL,
                    population INTEGER NOT NULL,
                    area REAL NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "country_name": row["country_name"],
            "capital": row["capital"],
            "population": row["population"],
            "area": row["area"],
        }

    def create_country(
        self,
        country_name: str,
        capital: str,
        population: int,
        area: float,
    ) -> Dict[str, Any]:
        """Insert a new country record. Raises CountryAlreadyExistsError on duplicate primary key."""
        try:
            with self._get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO countries (country_name, capital, population, area)
                    VALUES (?, ?, ?, ?)
                    """,
                    (country_name.strip(), capital.strip(), int(population), float(area)),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise CountryAlreadyExistsError(
                f"Country '{country_name}' already exists."
            ) from exc

        return {
            "country_name": country_name.strip(),
            "capital": capital.strip(),
            "population": int(population),
            "area": float(area),
        }

    def upsert_country(
        self,
        country_name: str,
        capital: str,
        population: int,
        area: float,
    ) -> Dict[str, Any]:
        """Insert a country record or update it if the natural primary key already exists."""
        record = {
            "country_name": country_name.strip(),
            "capital": capital.strip(),
            "population": int(population),
            "area": float(area),
        }
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO countries (country_name, capital, population, area)
                VALUES (:country_name, :capital, :population, :area)
                ON CONFLICT(country_name) DO UPDATE SET
                    capital = excluded.capital,
                    population = excluded.population,
                    area = excluded.area
                """,
                record,
            )
            conn.commit()
        return record

    def get_all_countries(self) -> List[Dict[str, Any]]:
        """Retrieve all stored country records ordered by country_name."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT country_name, capital, population, area
                FROM countries
                ORDER BY country_name ASC
                """
            )
            return [self._row_to_dict(row) for row in cursor.fetchall()]

    def get_country(self, country_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single country record by its exact country_name."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT country_name, capital, population, area
                FROM countries
                WHERE country_name = ?
                """,
                (country_name,),
            )
            row = cursor.fetchone()
            return self._row_to_dict(row) if row else None

    def update_country(
        self,
        country_name: str,
        capital: Optional[str] = None,
        population: Optional[int] = None,
        area: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update an existing country entry and return the updated record, or None if not found."""
        existing = self.get_country(country_name)
        if existing is None:
            return None

        updated = {
            "country_name": country_name,
            "capital": capital.strip() if capital is not None else existing["capital"],
            "population": int(population) if population is not None else existing["population"],
            "area": float(area) if area is not None else existing["area"],
        }

        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE countries
                SET capital = :capital,
                    population = :population,
                    area = :area
                WHERE country_name = :country_name
                """,
                updated,
            )
            conn.commit()

        return updated

    def delete_country(self, country_name: str) -> bool:
        """Delete a country record by country_name. Returns True if a row was deleted."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM countries WHERE country_name = ?",
                (country_name,),
            )
            conn.commit()
            return cursor.rowcount > 0

import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd
import requests


BASE_DIR = Path(__file__).resolve().parent
API_BASE_URL = os.getenv("COUNTRIES_API_URL", "http://127.0.0.1:8000")
CSV_OUTPUT_PATH = BASE_DIR / "exported_countries.csv"
PLOT_OUTPUT_PATH = BASE_DIR / "population_vs_area.png"


def fetch_countries(api_base_url: str = API_BASE_URL) -> pd.DataFrame:
    """Fetch country records from GET /countries and return them as a Pandas DataFrame."""
    url = f"{api_base_url.rstrip('/')}/countries"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()

    df = pd.DataFrame(data, columns=["country_name", "capital", "population", "area"])
    return df


def export_to_csv(df: pd.DataFrame, output_path: Path = CSV_OUTPUT_PATH) -> Path:
    """Export the countries DataFrame to a clean CSV file."""
    df.to_csv(output_path, index=False, encoding="utf-8")
    return output_path


def generate_scatter_plot(df: pd.DataFrame, output_path: Path = PLOT_OUTPUT_PATH) -> Path:
    """Generate and save a Population vs. Area scatter plot."""
    fig, ax = plt.subplots(figsize=(10, 6))

    ax.scatter(
        df["population"],
        df["area"],
        color="#1f77b4",
        edgecolors="#0d3b66",
        alpha=0.85,
        s=80,
    )

    # Annotate top outliers by population and area for readability
    top_pop = df.nlargest(3, "population")
    top_area = df.nlargest(3, "area")
    highlights = pd.concat([top_pop, top_area]).drop_duplicates(subset=["country_name"])
    for _, row in highlights.iterrows():
        ax.annotate(
            row["country_name"],
            (row["population"], row["area"]),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=8.5,
        )

    ax.set_title("Country Population vs. Area (sq. km)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Population", fontsize=11)
    ax.set_ylabel("Area (sq. km)", fontsize=11)

    comma_formatter = FuncFormatter(lambda value, _: f"{value:,.0f}")
    ax.xaxis.set_major_formatter(comma_formatter)
    ax.yaxis.set_major_formatter(comma_formatter)

    ax.grid(True, linestyle="--", alpha=0.6)
    ax.margins(x=0.12, y=0.08)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path


def main() -> None:
    df = fetch_countries()
    print("Retrieved Country Data from FastAPI Microservice:\n")
    print(df.to_string(index=False))
    print(f"\nTotal records retrieved: {len(df)}")

    csv_path = export_to_csv(df)
    print(f"Exported CSV to: {csv_path}")

    plot_path = generate_scatter_plot(df)
    print(f"Saved scatter plot to: {plot_path}")


if __name__ == "__main__":
    main()

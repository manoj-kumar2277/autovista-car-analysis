"""Prepare the used-car dataset, store it in SQLite and export project charts.

Run from any working directory with: python clean_data.py
The source dataset's latest model year is 2020, so car_age is measured against
that dataset reference year (not the computer's current year).
"""
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_DIR = BASE_DIR / "database"
CHART_DIR = BASE_DIR / "static" / "charts"
for folder in (DATA_DIR, DB_DIR, CHART_DIR):
    folder.mkdir(parents=True, exist_ok=True)

REFERENCE_YEAR = 2020
INK, PANEL, RED, ROSE, STEEL, TEXT, MUTED = (
    "#131211", "#211c1d", "#B1032A", "#DFA3AA", "#859AA2", "#F8F3F2", "#A99FA0"
)


def main():
    df = pd.read_csv(DATA_DIR / "raw_cars.csv")
    log = [f"Raw rows: {len(df)}", f"Car age reference year: {REFERENCE_YEAR}"]

    df["name"] = df["name"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df["brand"] = df["name"].str.split().str[0].replace({"Land": "Land Rover", "Ashok": "Ashok Leyland"})
    for col, unit in [("mileage", r"(kmpl|km/kg)"), ("engine", "CC"), ("max_power", "bhp")]:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(unit, "", regex=True).str.strip(), errors="coerce")
    if "torque" in df.columns:
        df = df.drop(columns="torque")

    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    log.append(f"Duplicate rows removed: {before - len(df)}")
    missing_before = df.isna().sum()
    log.append("Missing values before imputation: " + str(missing_before[missing_before > 0].to_dict()))

    for col in ("mileage", "engine", "max_power"):
        df[col] = df[col].fillna(df.groupby("brand")[col].transform("median")).fillna(df[col].median())
    if df["seats"].isna().any():
        df["seats"] = df["seats"].fillna(df["seats"].mode().iloc[0])
    df["seats"] = df["seats"].astype(int)

    for col in ("selling_price", "km_driven"):
        q1, q3 = df[col].quantile([.25, .75])
        upper = q3 + 1.5 * (q3 - q1)
        if col == "selling_price":
            upper = df[col].quantile(.99)
        count = int((df[col] > upper).sum())
        log.append(f"{col}: {count} high values capped at {upper:,.0f}")
        df[col] = df[col].clip(upper=upper)

    df["car_age"] = REFERENCE_YEAR - df["year"]
    df["price_lakh"] = (df["selling_price"] / 100000).round(2)
    df["owner"] = df["owner"].astype(str).str.replace(" Owner", "", regex=False).str.replace("Fourth & Above", "4th+", regex=False)

    encoded = df.copy()
    encoded["transmission_enc"] = (encoded["transmission"] == "Automatic").astype(int)
    encoded["owner_enc"] = encoded["owner"].map({"First": 1, "Second": 2, "Third": 3, "4th+": 4, "Test Drive Car": 0})
    encoded = pd.get_dummies(encoded, columns=[c for c in ("fuel", "seller_type") if c in encoded], dtype=int)

    df.to_csv(DATA_DIR / "cleaned_cars.csv", index=False)
    with sqlite3.connect(DB_DIR / "cars.db") as con:
        df.to_sql("cars", con, index=False, if_exists="replace")
        encoded.to_sql("cars_encoded", con, index=False, if_exists="replace")
    log.append(f"Clean rows saved to SQLite: {len(df)}")
    (DATA_DIR / "cleaning_log.txt").write_text("\n".join(log), encoding="utf-8")

    sns.set_theme(style="darkgrid", context="notebook", rc={
        "axes.facecolor": PANEL, "figure.facecolor": INK, "axes.edgecolor": "#514548",
        "axes.labelcolor": TEXT, "text.color": TEXT, "xtick.color": MUTED,
        "ytick.color": MUTED, "grid.color": "#41383a", "font.family": "DejaVu Sans"
    })
    def save(name):
        fig = plt.gcf()
        fig.tight_layout(pad=1.5)
        fig.savefig(CHART_DIR / f"{name}.png", dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")
        plt.close(fig)

    top = df.groupby("brand")["price_lakh"].mean().nlargest(10).sort_values()
    fig, ax = plt.subplots(figsize=(8, 5)); top.plot.barh(ax=ax, color=RED)
    ax.set_xlabel("Average price (₹ lakh)"); ax.set_title("Average price by brand · Top 10", color=ROSE, pad=14); save("price_by_brand")

    fig, ax = plt.subplots(figsize=(8, 5)); sns.lineplot(data=df, x="car_age", y="price_lakh", estimator="median", errorbar=None, color=ROSE, marker="o", ax=ax)
    ax.set_xlabel(f"Vehicle age (years from {REFERENCE_YEAR})"); ax.set_ylabel("Median price (₹ lakh)"); ax.set_title("Price pattern by vehicle age", color=ROSE, pad=14); save("depreciation")

    fig, ax = plt.subplots(figsize=(6, 5)); df["fuel"].value_counts().plot.pie(autopct="%1.0f%%", colors=[RED, ROSE, STEEL, "#6e3b48", "#d5c2c4"], startangle=90, textprops={"color": TEXT}, ax=ax); ax.set_ylabel(""); ax.set_title("Fuel type distribution", color=ROSE, pad=14); save("fuel_share")

    fig, ax = plt.subplots(figsize=(7, 5)); sns.boxplot(data=df, x="transmission", y="price_lakh", hue="transmission", palette=[RED, ROSE], legend=False, ax=ax, showfliers=False)
    ax.set_xlabel(""); ax.set_ylabel("Price (₹ lakh)"); ax.set_title("Price distribution by transmission", color=ROSE, pad=14); save("transmission_price")

    sample = df.sample(min(2500, len(df)), random_state=1)
    fig, ax = plt.subplots(figsize=(8, 5)); sns.scatterplot(data=sample, x="km_driven", y="price_lakh", hue="fuel", alpha=.55, palette=[RED, ROSE, STEEL, "#b77c87", "#d5c2c4"], ax=ax, s=22)
    ax.set_xlabel("Kilometres driven"); ax.set_ylabel("Price (₹ lakh)"); ax.set_title("Distance driven and listed price", color=ROSE, pad=14); ax.legend(facecolor=PANEL, labelcolor=TEXT, edgecolor="#514548"); save("km_vs_price")

    numeric = df[["price_lakh", "year", "km_driven", "mileage", "engine", "max_power", "seats"]].corr()
    fig, ax = plt.subplots(figsize=(8, 6)); sns.heatmap(numeric, annot=True, fmt=".2f", cmap=sns.blend_palette([RED, INK, STEEL, ROSE], as_cmap=True), center=0, linewidths=.5, linecolor=INK, ax=ax, cbar_kws={"label": "Correlation"})
    ax.set_title("Relationships between numeric features", color=ROSE, pad=14); ax.tick_params(colors=TEXT); save("correlation")
    print("\n".join(log))
    print(f"Exported 6 charts to {CHART_DIR}")


if __name__ == "__main__":
    main()

"""
Feature Engineering for Siddharth Associates Dataset

This script assumes parse_goods_description.py has already run and created:
    - Model Name
    - Model Number
    - Capacity
    - material_type
    - unit_standardized
    - embedded_quantity

Original dataset columns used:
    ['DATE', 'HS CODE', 'GOODS DESCRIPTION', 'QUANTITY', 'UNIT',
     'UNIT PRICE_INR', 'TOTAL VALUE_INR', 'DUTY PAID_INR']

Adds:
    - GRAND_TOTAL_INR
    - CATEGORY
    - SUB_CATEGORY
    - LANDED_COST_PER_UNIT
"""

import argparse
import pandas as pd
import numpy as np
import os


parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()


# -----------------------------------------------------
# CATEGORY RULES
# -----------------------------------------------------

CATEGORY_MAP = {
    "Glass": ["GLASS", "BOROSILICATE", "OPAL", "OPALWARE", "TEMPERED"],
    "Wooden": ["WOOD", "WOODEN", "BAMBOO"],
    "Steel": ["STEEL", "SS", "STAINLESS", "SCRUBBER", "CUTLERY", "HANGER"],
    "Plastic": ["PLASTIC", "PVC", "POLY"],
    "Electronics": ["ELECTRONIC", "ELECTRIC", "PCB", "MOTOR"],
}

# Sub-category rules
SUBCATEGORY_MAP = {
    "Glass": {
        "BOROSILICATE": "Borosilicate",
        "OPAL": "Opalware",
        "TEMPERED": "Tempered Glass"
    },
    "Wooden": {
        "SPOON": "Spoon",
        "FORK": "Fork"
    },
    "Steel": {
        "SCRUBBER": "Scrubber",
        "CUTLERY": "Cutlery",
        "HANGER": "Hanger"
    },
    "Plastic": {
        "BOTTLE": "Bottle",
        "JAR": "Jar",
        "BOX": "Box"
    },
}


# -----------------------------------------------------
# Category Detection
# -----------------------------------------------------

def detect_category(desc, model_name, material, capacity):
    """Uses Goods Description + parsed model fields to categorize."""

    text = (
        str(desc).upper()
        + " " + str(model_name).upper()
        + " " + str(material).upper()
        + " " + str(capacity).upper()
    )

    for category, terms in CATEGORY_MAP.items():
        if any(t in text for t in terms):
            return category

    return "Others"


def detect_subcategory(category, desc, model_name, capacity):
    """Uses Goods Description + model name + capacity to find subcategory."""

    text = (
        str(desc).upper()
        + " " + str(model_name).upper()
        + " " + str(capacity).upper()
    )

    if category in SUBCATEGORY_MAP:
        for key, subcat in SUBCATEGORY_MAP[category].items():
            if key in text:
                return subcat

    return "Other"


# -----------------------------------------------------
# MAIN PROCESS
# -----------------------------------------------------

def process(df):

    df.columns = [c.strip().upper() for c in df.columns]

    # Convert numeric fields
    df["TOTAL VALUE_INR"] = pd.to_numeric(df.get("TOTAL VALUE_INR"), errors="coerce").fillna(0)
    df["DUTY PAID_INR"] = pd.to_numeric(df.get("DUTY PAID_INR"), errors="coerce").fillna(0)
    df["QUANTITY"] = pd.to_numeric(df.get("QUANTITY"), errors="coerce")

    # -----------------------------------------------------
    # GRAND TOTAL INR
    # -----------------------------------------------------
    df["GRAND_TOTAL_INR"] = df["TOTAL VALUE_INR"] + df["DUTY PAID_INR"]

    # -----------------------------------------------------
    # CATEGORY & SUB-CATEGORY
    # Now uses:
    #   GOODS DESCRIPTION
    #   Model Name
    #   Model Number
    #   Capacity
    #   material_type
    # -----------------------------------------------------

    df["CATEGORY"] = [
        detect_category(
            desc=d,
            model_name=mn,
            material=df.get("MATERIAL_TYPE", [None])[i],
            capacity=df.get("CAPACITY", [None])[i]
        )
        for i, d in enumerate(df["GOODS DESCRIPTION"])
        for mn in [df.get("MODEL NAME", [None])[i]]
    ]

    df["SUB_CATEGORY"] = [
        detect_subcategory(
            category=cat,
            desc=d,
            model_name=df.get("MODEL NAME", [None])[i],
            capacity=df.get("CAPACITY", [None])[i]
        )
        for i, (cat, d) in enumerate(zip(df["CATEGORY"], df["GOODS DESCRIPTION"]))
    ]

    # -----------------------------------------------------
    # LANDED COST PER UNIT
    # -----------------------------------------------------
    df["LANDED_COST_PER_UNIT"] = np.where(
        (df["QUANTITY"] > 0),
        df["GRAND_TOTAL_INR"] / df["QUANTITY"],
        np.nan
    )

    return df


def main():
    df = pd.read_csv(args.input)
    df = process(df)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df.to_csv(args.output, index=False)

    print(f"Feature engineered CSV saved to: {args.output}")


if __name__ == "__main__":
    main()

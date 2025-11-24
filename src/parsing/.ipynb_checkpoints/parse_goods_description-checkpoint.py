"""
Parses unstructured GOODS DESCRIPTION for Siddharth Associates dataset.

Extracts:
- model_name  -> populates 'Model Name'
- model_number -> populates 'Model Number'
- capacity_spec -> populates 'Capacity'
- material_type
- embedded_quantity
- unit_price_usd
- unit_standardized
"""

import argparse
import pandas as pd
import re
import os

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()


# -----------------------------------------------------
# REGEX PATTERNS
# -----------------------------------------------------

MODEL_NAME_RE = re.compile(r"\b([A-Z]{2,})[-]?[0-9A-Z]*\b")
MODEL_NUMBER_RE = re.compile(r"\b([A-Z0-9]+[-][A-Z0-9]+|[0-9]{3,6})\b")
CAP_RE = re.compile(r"(\d+\s*PCS|\d+PCS|\d+\s*SET|\d+SET)", re.IGNORECASE)
MATERIAL_RE = re.compile(r"\b(STEEL|PLASTIC|WOODEN|WOOD|GLASS|SS)\b", re.IGNORECASE)
EMBED_QTY_RE = re.compile(r"QTY[:\s]*([0-9]+)", re.IGNORECASE)
USD_RE = re.compile(r"USD\s*([0-9]*\.?[0-9]+)", re.IGNORECASE)

UNIT_MAP = {
    "PCS": "PCS",
    "PC": "PCS",
    "NOS": "PCS",
    "SET": "SET",
    "SETS": "SET",
    "PERSET": "SET",
    "KG": "KG",
    "KGS": "KG"
}


# -----------------------------------------------------
# EXTRACTION FUNCTIONS
# -----------------------------------------------------

def extract_model_name(desc):
    if not isinstance(desc, str): return None
    m = MODEL_NAME_RE.findall(desc)
    return m[0].upper() if m else None


def extract_model_number(desc):
    if not isinstance(desc, str): return None
    m = MODEL_NUMBER_RE.findall(desc)
    return m[0].upper() if m else None


def extract_capacity(desc):
    if not isinstance(desc, str): return None
    m = CAP_RE.search(desc)
    return m.group(1).replace(" ", "").upper() if m else None


def extract_material(desc):
    if not isinstance(desc, str): return None
    m = MATERIAL_RE.search(desc)
    return m.group(1).upper() if m else None


def extract_embedded_quantity(desc):
    if not isinstance(desc, str): return None
    m = EMBED_QTY_RE.search(desc)
    return int(m.group(1)) if m else None


def extract_unit_price_usd(desc, fallback):
    if isinstance(desc, str):
        m = USD_RE.search(desc)
        if m:
            return float(m.group(1))

    try:
        if fallback and not pd.isna(fallback):
            return float(fallback)
    except:
        pass

    return None


def extract_unit_standardized(desc, original_unit):
    if isinstance(original_unit, str):
        u = original_unit.strip().upper()
        if u in UNIT_MAP:
            return UNIT_MAP[u]

    if isinstance(desc, str):
        desc_u = desc.upper()
        for raw, std in UNIT_MAP.items():
            if raw in desc_u:
                return std

    return None


# -----------------------------------------------------
# MAIN PROCESS
# -----------------------------------------------------

def process(df):

    desc = df["GOODS DESCRIPTION"].astype(str)

    df["parsed_model_name"] = desc.apply(extract_model_name)
    df["parsed_model_number"] = desc.apply(extract_model_number)
    df["parsed_capacity_spec"] = desc.apply(extract_capacity)
    df["material_type"] = desc.apply(extract_material)
    df["embedded_quantity"] = desc.apply(extract_embedded_quantity)

    df["unit_price_usd"] = [
        extract_unit_price_usd(d, fallback)
        for d, fallback in zip(df["GOODS DESCRIPTION"], df.get("UNIT PRICE_USD"))
    ]

    df["unit_standardized"] = [
        extract_unit_standardized(d, u)
        for d, u in zip(df["GOODS DESCRIPTION"], df.get("UNIT"))
    ]

    # -----------------------------------------------------
    # INTEGRATE PARSED FIELDS INTO OFFICIAL DATASET COLUMNS
    # -----------------------------------------------------


    # Overwrite or fill missing values
    df["Model Name"] = df["parsed_model_name"].combine_first(df["Model Name"])
    df["Model Number"] = df["parsed_model_number"].combine_first(df["Model Number"])
    df["Capacity"] = df["parsed_capacity_spec"].combine_first(df["Capacity"])

    return df


def main():
    df = pd.read_csv(args.input)
    df = process(df)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df.to_csv(args.output, index=False)

    print(f"Parsed + integrated file saved to: {args.output}")


if __name__ == "__main__":
    main()

"""
Basic cleaning script
Usage:
python src/cleaning/clean_base.py --input data/raw/trade_data.csv --output data/processed/trade_cleaned.csv
"""
import argparse
import pandas as pd
import os


parser = argparse.ArgumentParser()
parser.add_argument('--input', required=True)
parser.add_argument('--output', required=True)
args = parser.parse_args()


def load_raw(path):
# try reading Excel with multiple sheets fallback to first
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.xlsx', '.xls'):
        df = pd.read_excel(path, engine='openpyxl')
    else:
        df = pd.read_csv(path)
    return df




def basic_clean(df):
# Standardize column names
    df = df.rename(columns=lambda x: x.strip())


# Date parsing
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'], yearFirst=True, errors='coerce')
        df['YEAR'] = df['Date'].dt.year
        df['MONTH'] = df['Date'].dt.month
        df['QUARTER'] = df['Date'].dt.to_period('Q')


# Drop rows missing core fields (policy for this assignment)
    critical = ['TOTAL VALUE_USD', 'DUTY PAID_INR']
    if critical:
        df = df.dropna(subset=critical, how='any')

    return df




def main():
    df = load_raw(args.input)
    df = basic_clean(df)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df.to_csv(args.output, index=False)
    print('Saved cleaned CSV to', args.output)


if __name__ == '__main__':
    main()
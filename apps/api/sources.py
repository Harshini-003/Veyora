"""Normalize separately acquired M5 and Online Retail II data for Data Studio."""
import argparse
from pathlib import Path

import pandas as pd


def m5(directory, series):
    candidates = ("sales_train_evaluation.csv", "sales_train_validation.csv")
    sales_path = next((directory / name for name in candidates if (directory / name).is_file()), None)
    if sales_path is None:
        raise ValueError("Supply the extracted M5 sales_train_evaluation.csv or sales_train_validation.csv.")
    sales = pd.read_csv(sales_path, nrows=series)
    calendar = pd.read_csv(directory / "calendar.csv", usecols=["d", "date"])
    day_columns = [column for column in sales if column.startswith("d_")]
    labels = {"item_id": "product", "cat_id": "category", "store_id": "store", "state_id": "region"}
    data = sales.melt(id_vars=list(labels), value_vars=day_columns, var_name="d", value_name="quantity")
    data = data.rename(columns=labels).merge(calendar, on="d", validate="many_to_one")
    if len(data) != len(sales) * len(day_columns):
        raise ValueError("Calendar is incomplete for the selected M5 observations.")
    return data.drop(columns="d").sort_values(["date", "store", "product"])


def retail(workbook, rows):
    aliases = {"Invoice": "transaction", "InvoiceNo": "transaction", "StockCode": "product",
               "Quantity": "quantity", "InvoiceDate": "date", "Price": "price", "UnitPrice": "price",
               "Customer ID": "customer", "CustomerID": "customer", "Country": "region"}
    sheets = pd.read_excel(workbook, sheet_name=None, nrows=rows, usecols=lambda name: name in aliases,
                           dtype={name: str for name in aliases})
    frame = pd.concat([sheet.rename(columns=aliases) for sheet in sheets.values()], ignore_index=True).head(rows)
    frame["quantity"] = pd.to_numeric(frame["quantity"], errors="coerce")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    frame["currency"] = "GBP"
    cancellation = frame.transaction.str.upper().str.startswith("C", na=False)
    frame.loc[cancellation, "quantity"] = -frame.loc[cancellation, "quantity"].abs()
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("m5", "retail"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    limit = args.limit if args.limit is not None else (5 if args.source == "m5" else 20_000)
    bound = 50 if args.source == "m5" else 100_000
    if not 1 <= limit <= bound:
        parser.error(f"--limit must be between 1 and {bound}")
    data = m5(args.input, limit) if args.source == "m5" else retail(args.input, limit)
    if len(data) > 100_000:
        parser.error("The bounded Data Studio profile accepts at most 100,000 rows.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

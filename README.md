# Kirana10 - Round 1 analysis

    pip install pandas numpy
    KIRANA_DATA=/path/to/csvs python kirana10_analysis.py

Prints answers A1-A10 and the Sep -> Nov margin bridge.
The competition data is not included. Do not commit it.

## Cleaning rules
1. Drop exact duplicate order rows (ingestion retries).
2. Drop QA accounts and lab store S000.
3. Pune stores P01-P03 bill in paise from 15-Sep-2026 (IST): rows with gmv per item > 1000 are divided by 100
   (gmv, discount, delivery_fee). Refunds are already in rupees.
4. All dates are IST; weeks start Monday.

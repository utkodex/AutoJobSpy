import gspread
import logging
import time

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

def remove_duplicates(ws, sh):
    """
    Reads column Y, parses all 'R 2 rows: X, Y' entries,
    keeps the later (higher) row of each duplicate pair,
    and deletes the earlier (lower) row from the sheet.
    Rows are deleted in descending order so indices don't shift.
    """
    logging.info("\n[Remove Duplicates] Reading column Y...")
    col_y_values = ws.col_values(25)  # Column Y is column 25
    sheet_id = ws._properties['sheetId']

    rows_to_delete = set()
    for idx, val in enumerate(col_y_values):
        row_num = idx + 1  # 1-based
        if row_num == 1:
            continue  # skip header
        val_stripped = str(val).strip()
        # Parse "R X rows: A, B, C..." — keep highest row, delete all lower rows (older data)
        if val_stripped.startswith("R ") and " rows:" in val_stripped:
            try:
                parts = val_stripped.split("rows:")[1].strip()
                row_nums = [int(x.strip()) for x in parts.split(",")]
                latest_row = max(row_nums)
                # Delete all rows except the newest (largest row number)
                for r in row_nums:
                    if r != latest_row:
                        rows_to_delete.add(r)
            except Exception as e:
                logging.warning(f"  Could not parse row {row_num}: '{val_stripped}' - {e}")

    if not rows_to_delete:
        logging.info("  No duplicate rows to remove.")
        return

    # Delete in descending order so earlier row indices stay valid
    sorted_rows = sorted(rows_to_delete, reverse=True)
    logging.info(f"  Deleting {len(sorted_rows)} duplicate row(s): {sorted(sorted_rows)}")

    delete_requests = [
        {
            "deleteDimension": {
                "range": {
                    "sheetId": sheet_id,
                    "dimension": "ROWS",
                    "startIndex": row_num - 1,   # 0-based
                    "endIndex": row_num            # exclusive
                }
            }
        }
        for row_num in sorted_rows
    ]

    sh.batch_update({'requests': delete_requests})
    logging.info(f"  Done! Removed rows: {sorted(sorted_rows)}")


def main():
    spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
    credentials_file = 'credentials.json'
    
    try:
        logging.info("Connecting to Google Sheets...")
        gc = gspread.service_account(filename=credentials_file)
        sh = gc.open_by_key(spreadsheet_id)
        
        sheets_to_process = ['Email', 'Phone', 'Remote jobs only']
        
        for sheet_name in sheets_to_process:
            logging.info(f"\n{'*'*70}")
            logging.info(f"Processing Sheet: {sheet_name}")
            logging.info(f"{'*'*70}")
            
            try:
                ws = sh.worksheet(sheet_name)
            except Exception as e:
                logging.warning(f"Could not find or access sheet '{sheet_name}': {e}")
                continue
            
            # Determine the last row of data by looking at column A (Date) or B (job url)
            col_a_values = ws.col_values(1)
            last_row = len(col_a_values)
            
            if last_row < 2:
                logging.info(f"Not enough data found to push formulas in '{sheet_name}'.")
                continue

            logging.info(f"Detected last row of data: {last_row}")
            
            # Get the sheet ID
            sheet_id = ws._properties['sheetId']
            
            logging.info("Pushing formulas from row 2 down to the last row in columns W, X, and Y...")
            
            requests = [
                {
                    "autoFill": {
                        "range": {
                            "sheetId": sheet_id,
                            "startRowIndex": 1,        # Start from Row 2 (index 1)
                            "endRowIndex": last_row,    # Down to the last row of data
                            "startColumnIndex": 22,    # Column W (index 22)
                            "endColumnIndex": 25       # Column Y (index 24, so end is 25)
                        },
                        "useAlternateSeries": False
                    }
                }
            ]
            
            sh.batch_update({'requests': requests})
            logging.info("Successfully pushed formulas!")
            
            logging.info("Waiting for formulas to compute...")
            time.sleep(3)  # Give Sheets a moment to evaluate formulas
            
            # Fetch first 5 columns (A-E) and column Y (25) for context
            all_rows = ws.get_all_values()  # All rows as list of lists
            headers = all_rows[0] if all_rows else []
            col_headers = headers[:5]  # First 5 column headers
            
            col_y_values = ws.col_values(25)  # Column Y is column 25
            
            duplicates = []
            for idx, val in enumerate(col_y_values):
                row_num = idx + 1  # 1-based row number
                if row_num == 1:
                    continue  # Skip header row
                val_stripped = str(val).strip()
                if val_stripped and val_stripped.lower() != "unique":
                    row_data = all_rows[idx] if idx < len(all_rows) else []
                    first_5 = row_data[:5]
                    duplicates.append((row_num, val_stripped, first_5))
            
            if duplicates:
                col_w = 12  # width for each of the first 5 columns
                header_line = "  " + "  ".join(
                    f"{(col_headers[i] if i < len(col_headers) else f'Col{i+1}'):<{col_w}}"
                    for i in range(5)
                ) + f"  {'Y (Duplicate)'}"
                sep = "  " + "-" * (len(header_line) - 2)
                
                logging.info(f"\n{'='*len(header_line)}")
                logging.info(f"Found {len(duplicates)} duplicate row(s) in column Y:")
                logging.info(f"{'='*len(header_line)}")
                logging.info(header_line)
                logging.info(sep)
                for row_num, y_val, first_5 in duplicates:
                    cols_str = "  ".join(
                        f"{str(first_5[i] if i < len(first_5) else ''):<{col_w}}"
                        for i in range(5)
                    )
                    logging.info(f"  {cols_str}  {y_val}  (row {row_num})")
                logging.info(f"{'='*len(header_line)}")
                # Remove the duplicate rows automatically
                remove_duplicates(ws, sh)
            else:
                logging.info("No duplicates found — all rows are unique.")
            
    except Exception as e:
        logging.error(f"Error: {e}")

if __name__ == "__main__":
    main()

import gspread
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

def main():
    spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
    credentials_file = 'credentials.json'
    
    try:
        logging.info("Connecting to Google Sheets...")
        gc = gspread.service_account(filename=credentials_file)
        sh = gc.open_by_key(spreadsheet_id)
        ws = sh.worksheet('Email')
        
        # Determine the last row of data by looking at column A (Date) or B (job url)
        # We'll use col_values(1) to find how many rows have data in column A
        col_a_values = ws.col_values(1)
        last_row = len(col_a_values)
        
        if last_row < 2:
            logging.info("Not enough data found to push formulas.")
            return

        logging.info(f"Detected last row of data: {last_row}")
        
        # Get the sheet ID for the 'Email' worksheet
        sheet_id = ws._properties['sheetId']
        
        # Columns W, X, Y are 23, 24, 25 (1-based)
        # In API 0-based indices:
        # W -> 22
        # X -> 23
        # Y -> 24
        # Range is inclusive of start, exclusive of end.
        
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
        
    except Exception as e:
        logging.error(f"Error: {e}")

if __name__ == "__main__":
    main()

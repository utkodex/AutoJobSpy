import gspread
import logging
from datetime import datetime, timedelta

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

def clean_old_rows(sheet_name="Email", days_to_keep=8):
    spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
    credentials_file = 'credentials.json'
    
    try:
        logging.info(f"\n--- Cleaning '{sheet_name}' (Older than {days_to_keep} days) ---")
        gc = gspread.service_account(filename=credentials_file)
        sh = gc.open_by_key(spreadsheet_id)
        
        try:
            ws = sh.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            logging.error(f"Worksheet '{sheet_name}' not found.")
            return

        all_values = ws.get_all_values()
        if not all_values or len(all_values) < 2:
            logging.info("Sheet is empty or only has headers. Nothing to clean.")
            return
            
        rows = all_values[1:]
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep - 1)
        cutoff_date = cutoff_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        logging.info(f"Current Date: {datetime.now().strftime('%m/%d/%Y')}")
        logging.info(f"Cutoff Date (keeping from): {cutoff_date.strftime('%m/%d/%Y')}")
        
        rows_to_delete = []
        for idx, row in enumerate(rows):
            if not row: continue
            row_num = idx + 2
            date_str = row[0].strip()
            if not date_str: continue
            try:
                row_date = datetime.strptime(date_str, "%m/%d/%Y")
                if row_date < cutoff_date:
                    rows_to_delete.append(row_num)
            except ValueError:
                continue

        if not rows_to_delete:
            logging.info("No old rows found.")
        else:
            logging.info(f"Deleting {len(rows_to_delete)} row(s)...")
            rows_to_delete.sort(reverse=True)
            sheet_id = ws._properties['sheetId']
            delete_requests = [
                {"deleteDimension": {"range": {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": r - 1, "endIndex": r}}}
                for r in rows_to_delete
            ]
            sh.batch_update({'requests': delete_requests})
            logging.info(f"Successfully removed {len(rows_to_delete)} old row(s).")

    except Exception as e:
        logging.error(f"Error during clean_old_rows: {e}")

def process_email_step_4(source_name="Email", target_name="Email Step 4"):
    """
    Reads from Email, filters for 'Email Sent' or blank status,
    and populates Email Step 4 using 'Email Step 4' logic.
    """
    spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
    credentials_file = 'credentials.json'
    
    try:
        logging.info(f"\n--- Processing '{target_name}' from '{source_name}' (Step 4 Logic) ---")
        gc = gspread.service_account(filename=credentials_file)
        sh = gc.open_by_key(spreadsheet_id)
        
        # Get Source Data
        try:
            ws_source = sh.worksheet(source_name)
            source_data = ws_source.get_all_values()
        except gspread.exceptions.WorksheetNotFound:
            logging.error(f"Source worksheet '{source_name}' not found.")
            return

        if len(source_data) < 2:
            logging.info(f"No data in {source_name} to process.")
            return
        
        source_headers = [h.strip().lower() for h in source_data[0]]
        source_rows = source_data[1:]
        
        # Map indices for source
        try:
            comp_idx = source_headers.index('company')
            title_idx = source_headers.index('title')
            email_idx = source_headers.index('email') # 'Email ' -> 'email'
            status_idx = source_headers.index('status')
        except ValueError as e:
            logging.error(f"Required column missing in {source_name}: {e}")
            return

        # Fetch templates from 'Email Step 3'
        try:
            ws_step3 = sh.worksheet("Email Step 3")
            sample_row = ws_step3.row_values(10)
            subject_template = sample_row[0]
            body_template = sample_row[1]
            hiring_manager_default = sample_row[2] # "Sir/Ma'am"
        except Exception as e:
            logging.warning(f"Could not fetch templates from 'Email Step 3' ({e}). Using defaults.")
            subject_template = "Application for <Job Title> – Utkarsh Sinha"
            hiring_manager_default = "Sir/Ma'am"
            body_template = "Dear <Hiring Manager’s Name>,\n\nI am writing to express my interest in the <Job Title> position at <Company Name>..."

        processed_rows = []
        for row in source_rows:
            # Filter: Only keep 'Email Sent' and Blanks
            status = row[status_idx].strip() if len(row) > status_idx else ""
            if status.lower() not in ["email sent", ""]:
                continue

            company = row[comp_idx].strip() if len(row) > comp_idx else ""
            title = row[title_idx].strip() if len(row) > title_idx else ""
            email = row[email_idx].strip() if len(row) > email_idx else ""
            
            placeholders = {
                "<Job Title>": title,
                "<Company Name>": company if company.upper() != "NA" else "",
                "<Hiring Manager’s Name>": hiring_manager_default,
                "<Hiring Managers Name>": hiring_manager_default
            }
            
            # Process Subject
            subject = subject_template
            for k, v in placeholders.items():
                subject = subject.replace(k, v)
            
            # Process Body
            body = body_template
            if company.upper() == "NA":
                body = body.replace(" at <Company Name>", "")
            for k, v in placeholders.items():
                body = body.replace(k, v)
            
            # Email Step 4 Columns
            processed_rows.append([
                email,                   # Recipient Name
                hiring_manager_default,  # Recipient Email
                "",                      # CC
                "",                      # BCC
                subject,                 # Subject
                body                     # Body
            ])

        # Write to Email Step 4
        headers = ['Recipient Name', 'Recipient Email', 'CC', 'BCC', 'Subject', 'Body']
        try:
            ws_target = sh.worksheet(target_name)
        except gspread.exceptions.WorksheetNotFound:
            logging.info(f"Creating '{target_name}'...")
            ws_target = sh.add_worksheet(title=target_name, rows=1000, cols=len(headers))
        
        ws_target.clear()
        if processed_rows:
            ws_target.update(values=[headers] + processed_rows, range_name='A1')
            logging.info(f"Successfully processed {len(processed_rows)} rows into '{target_name}' directly from '{source_name}'.")
        else:
            ws_target.update(values=[headers], range_name='A1')

    except Exception as e:
        logging.error(f"Error during process_email_step_4: {e}")

def main():
    # Task 1: Clean old rows in 'Email' sheet
    clean_old_rows("Email", days_to_keep=8)
    
    # Task 2: Process 'Email' sheet directly into 'Email Step 4'
    process_email_step_4("Email", "Email Step 4")

if __name__ == "__main__":
    main()

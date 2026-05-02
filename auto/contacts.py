import pandas as pd
import re
import gspread
from gspread_dataframe import set_with_dataframe

def main():
    input_file = 'data/jobs_all_india_aiml_filtered.csv'
    print(f"Loading '{input_file}'...")
    df = pd.read_csv(input_file, low_memory=False)
    
    # Location regex for UP/Delhi regions
    location_regex = r'(?i)\b(noida|gurugram|gurgaon|delhi|new delhi|lucknow|kanpur|uttar pradesh|u\.?p\.?|ghaziabad|agra|varanasi|meerut|allahabad|prayagraj|mathura|bareilly|aligarh|moradabad)\b'
    
    # Create masks for 'is_remote' and the locations
    remote_mask = df['is_remote'].astype(str).str.lower().isin(['true', '1', '1.0'])
    location_mask = df['location'].astype(str).str.contains(location_regex, regex=True, na=False)
    
    # Filter jobs that are either Remote OR in the specified locations
    filtered_df = df[remote_mask | location_mask].copy()
    
    # Pre-fetch block_list from Google Sheets
    print("Connecting to Google Sheets to fetch 'block_list'...")
    spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
    blocked_emails = set()
    gc = None
    try:
        gc = gspread.service_account(filename='credentials.json')
        sh = gc.open_by_key(spreadsheet_id)
        block_ws = sh.worksheet('block_list')
        for row in block_ws.get_all_values():
            for cell in row:
                if cell.strip():
                    blocked_emails.add(cell.strip().lower())
    except Exception as e:
        print(f"Warning: Could not fetch 'block_list' - {e}")
    
    # Compile the provided regex patterns
    email_pattern = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
    phone_pattern = re.compile(r"\b(?:\+?\d{1,3}[-.●]?)?\(?[2-9]\d{2}\)?[-.●]?\d{3}[-.●]?\d{4}\b")
    
    def extract_email(text):
        if pd.isna(text): 
            return "NA"
        matches = email_pattern.findall(str(text))
        if matches:
            cleaned_emails = [re.sub(r'^[^a-zA-Z0-9]+', '', m) for m in matches]
            return ', '.join(cleaned_emails)
        return "NA"

    def clean_existing_emails(text):
        if pd.isna(text):
            return text
        cleaned = [re.sub(r'^[^a-zA-Z0-9]+', '', e.strip()) for e in str(text).split(',')]
        return ', '.join(f for f in cleaned if f)

    if 'emails' in filtered_df.columns:
        filtered_df['emails'] = filtered_df['emails'].apply(clean_existing_emails)
        
    def extract_phone(text):
        if pd.isna(text): 
            return "NA"
        match = phone_pattern.search(str(text))
        return match.group(0) if match else "NA"
        
    print("Extracting emails and phone numbers from 'description'...")
    filtered_df['extracted_email'] = filtered_df['description'].apply(extract_email)
    filtered_df['extracted_phone'] = filtered_df['description'].apply(extract_phone)
    
    # Filter out blocked emails
    def is_blocked(email_str):
        if pd.isna(email_str) or email_str == 'NA':
            return False
        for e in str(email_str).split(','):
            if e.strip().lower() in blocked_emails:
                return True
        return False

    blocked_mask = filtered_df['extracted_email'].apply(is_blocked)
    if 'emails' in filtered_df.columns:
        blocked_mask = blocked_mask | filtered_df['emails'].apply(is_blocked)
        
    filtered_df = filtered_df[~blocked_mask].copy()
    
    # Make data directory
    import os
    os.makedirs('data', exist_ok=True)
    
    # Filter where email was found, and save
    email_df = filtered_df[filtered_df['extracted_email'] != 'NA']
    email_df.to_csv('data/email.csv', index=False)
    
    # Filter where phone was found, and save
    phone_df = filtered_df[filtered_df['extracted_phone'] != 'NA']
    phone_df.to_csv('data/phone.csv', index=False)
    
    # Filter where no contacts were found, and save
    has_extracted_email = filtered_df['extracted_email'] != 'NA'
    has_existing_email = filtered_df.get('emails', pd.Series(dtype=object)).astype(str).str.strip().replace(['nan', 'None', ''], pd.NA).notna()
    has_extracted_phone = filtered_df['extracted_phone'] != 'NA'
    has_existing_phone = filtered_df.get('phones', pd.Series(dtype=object)).astype(str).str.strip().replace(['nan', 'None', ''], pd.NA).notna()
    
    no_contacts_mask = ~(has_extracted_email | has_existing_email | has_extracted_phone | has_existing_phone)
    no_contacts_df = filtered_df[no_contacts_mask]
    no_contacts_df.to_csv('data/no_contacts.csv', index=False)
    
    print(f"Total jobs after Remote & Location filtering: {len(filtered_df)}")
    print(f"Found {len(email_df)} jobs with emails -> Saved to 'data/email.csv'")
    print(f"Found {len(phone_df)} jobs with phones -> Saved to 'data/phone.csv'")
    print(f"Found {len(no_contacts_df)} jobs with no contacts -> Saved to 'data/no_contacts.csv'")

    # Google Sheets Integration
    try:
        import datetime
        print("Connecting to Google Sheets...")
        gc = gspread.service_account(filename='credentials.json')
        spreadsheet_id = '1BippKVFUFpa1KJRgK5qU2DDhl91SSKGcJsuMKxWf9PY'
        
        cols_to_keep = [
            'Date', 'job_url', 'job_url_direct', 'title', 'company', 
            'location', 'date_posted', 'job_type', 'salary_source', 
            'interval', 'min_amount', 'max_amount', 'currency', 
            'is_remote', 'job_level', 'job_function', 'listing_type', 
            'emails', 'description', 'Email ', 'Phone ', 'Classification'
        ]
        
        def append_df(worksheet_name, data_df):
            if data_df.empty:
                return
            try:
                df_upload = data_df.copy()
                df_upload['Date'] = datetime.datetime.now().strftime('%m/%d/%Y')
                
                # Apply Email and Phone columns
                if 'extracted_email' in df_upload.columns:
                    df_upload['Email '] = df_upload['extracted_email'].replace('NA', '')
                if 'extracted_phone' in df_upload.columns:
                    df_upload['Phone '] = df_upload['extracted_phone'].replace('NA', '')
                
                # Everything in this subset is AIML related
                df_upload['Classification'] = 'AI/ML Related'
                
                for col in cols_to_keep:
                    if col not in df_upload.columns:
                        df_upload[col] = ''
                df_upload = df_upload[cols_to_keep]
                
                # Replace all empty or whitespace values with "NA"
                df_upload = df_upload.astype(object)
                df_upload.fillna("NA", inplace=True)
                df_upload.replace(r'^\s*$', 'NA', regex=True, inplace=True)
                df_upload = df_upload.infer_objects(copy=False)

                sh = gc.open_by_key(spreadsheet_id)
                ws = sh.worksheet(worksheet_name)
                existing = ws.get_all_values()
                
                if len(existing) == 0:
                    set_with_dataframe(ws, df_upload, row=1, include_column_header=True)
                else:
                    set_with_dataframe(ws, df_upload, row=len(existing) + 1, include_column_header=False)
                print(f"Appended {len(df_upload)} rows to '{worksheet_name}'.")
            except Exception as e:
                print(f"Error appending to '{worksheet_name}': {e}")

        append_df('Email', email_df)
        append_df('Phone', phone_df)
        append_df('Remote jobs only', no_contacts_df)
        print("Google Sheets update complete.")
    except Exception as e:
        print(f"Google Sheets connection failed: {e}")

if __name__ == '__main__':
    main()

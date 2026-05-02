import pandas as pd
import re
import os

def filter_aiml_jobs(input_file, output_file):
    print(f"Loading '{input_file}'...")
    # Load the CSV file
    df = pd.read_csv(input_file, low_memory=False)
    
    # Check if 'title' column exists. If user meant column D it could be 'job_url_direct' or 'title'. 
    # Usually, job titles are the target for this kind of filtering.
    if 'title' not in df.columns:
        print("Column 'title' not found. Using the 4th column (index 3) matching 'D' in excel.")
        target_col = df.columns[3]
    else:
        target_col = 'title'
        
    print(f"Applying AI/ML filter on column: '{target_col}'...")

    pattern = re.compile(
        r'datascientist|machinelearning|aiengineer|nlpengineer|deeplearning|'
        r'mlops|aiops|machinelearningoperations|aimlplatform|aidevops|'
        r'mlsystems|generativeai|llmengineer|ragengineer|conversationalai|'
        r'appliedai|multimodalai|aiscientist|datascience|aiml|'
        r'artificialintelligence|llm|nlp|aiconsultant|ai|ml'
    )

    def is_aiml_related(text):
        if pd.isna(text):
            return False
        # Remove non-alphanumeric characters and convert to lower case
        cleaned_text = re.sub(r'[^a-z0-9]', '', str(text).lower())
        # Check if any of the keywords match
        return bool(pattern.search(cleaned_text))

    # Apply the filter
    initial_count = len(df)
    df_filtered = df[df[target_col].apply(is_aiml_related)]
    filtered_count = len(df_filtered)

    print(f"Found {filtered_count} AI/ML related jobs out of {initial_count} total jobs.")
    
    # Save the filtered results
    print(f"Saving filtered results to '{output_file}'...")
    df_filtered.to_csv(output_file, index=False)
    print("Done!")

def main():
    os.makedirs("data", exist_ok=True)
    input_csv = 'data/jobs_all_india_multiple_keywords_parallel.csv'
    output_csv = 'data/jobs_all_india_aiml_filtered.csv'
    
    filter_aiml_jobs(input_csv, output_csv)

if __name__ == "__main__":
    main()
    
    # Note on False Positives:
    # Because 'ai' and 'ml' are used as substrings after removing spaces, words like 
    # ' retail ' -> 'retail' (contains 'ai') or ' email ' -> 'email' (contains 'ml')
    # will match. If you notice too many non-AI jobs in the output, we can adjust the 
    # regex to use word boundaries or look for exact matches.

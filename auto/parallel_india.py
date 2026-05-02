import csv
import pandas as pd
from jobspy import scrape_jobs
import concurrent.futures
import os

search_terms = ["Data Scientist", "Machine Learning Engineer", "Applied Scientist", "AI Engineer", "NLP Engineer", "Deep Learning Engineer", "MLOps Engineer", "AIOps Engineer", "ML Ops", "AI Ops", "Machine Learning Operations Engineer", "AI/ML Platform Engineer", "AI DevOps Engineer", "ML Systems Engineer", "Generative AI Engineer", "LLM Engineer", "RAG Engineer", "Prompt Engineer", "Conversational AI Engineer", "Applied AI Engineer", "Multimodal AI Engineer"]

def scrape_for_term(term):
    print(f"Starting scrape for keyword: {term}")
    jobs = scrape_jobs(
        site_name=["indeed", "linkedin", "google", "glassdoor"],  # Add more sources if needed
        search_term=term,
        google_search_term=f"{term} jobs in India",
        location="India",
        results_wanted=400,
        hours_old=24,
        country_indeed='India',
        linkedin_fetch_description=True,
    )
    print(f"Finished. Found {len(jobs)} jobs for keyword: {term}")
    return jobs

def main():
    all_jobs = []
    
    # We use ThreadPoolExecutor to run the keyword searches in parallel.
    # max_workers sets the number of simultaneous searches.``
    # Too many concurrent searches might lead to quicker IP bans. 5 is a good balance.
    max_workers = 5
    print(f"Starting parallel scraping with {max_workers} threads...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all jobs to the executor
        future_to_term = {executor.submit(scrape_for_term, term): term for term in search_terms}
        
        # As each thread completes its work, we process the result
        for future in concurrent.futures.as_completed(future_to_term):
            term = future_to_term[future]
            try:
                jobs = future.result()
                if not jobs.empty:
                    all_jobs.append(jobs)
            except Exception as exc:
                print(f"[{term}] generated an exception: {exc}")

    if all_jobs:
        # Combine all partial DataFrames into one large DataFrame
        combined_jobs = pd.concat(all_jobs).drop_duplicates().reset_index(drop=True)
        
        print(f"Total unique jobs found: {len(combined_jobs)}")
        print(combined_jobs.head())
        
        os.makedirs("data", exist_ok=True)
        output_file = "data/jobs_all_india_multiple_keywords_parallel.csv"
        combined_jobs.to_csv(output_file, quoting=csv.QUOTE_NONNUMERIC, escapechar="\\", index=False)
        print(f"Done. Saved to {output_file}.")
    else:
        print("No jobs were found across any keywords.")

if __name__ == "__main__":
    main()

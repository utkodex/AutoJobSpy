import logging
import sys

from auto.parallel_india import main as run_parallel_india
from auto.filter_aiml import main as run_filter_aiml
from auto.contacts import main as run_contacts
from auto.push_formulas import main as run_push_formulas
from auto.sheet_editor import main as run_sheet_editor

logging.basicConfig(level=logging.INFO, format='%(message)s')

def main():
    try:
        logging.info("=" * 60)
        logging.info("Starting AutoJobSpy Pipeline...")
        logging.info("=" * 60)
        
        logging.info("\n[Step 1] Running parallel_india (Scraping Jobs)...")
        run_parallel_india()
        
        logging.info("\n[Step 2] Running filter_aiml (Filtering AI/ML Jobs)...")
        run_filter_aiml()
        
        logging.info("\n[Step 3] Running contacts (Extracting Contacts & Updating Google Sheets)...")
        run_contacts()
        
        logging.info("\n[Step 4] Running push_formulas (Applying formulas and removing duplicates)...")
        run_push_formulas()
        
        logging.info("\n[Step 5] Running sheet_editor (Cleaning old rows & Preparing Step 4)...")
        run_sheet_editor()
        
        logging.info("\n" + "=" * 60)
        logging.info("[SUCCESS] AutoJobSpy Pipeline completed successfully!")
        logging.info("=" * 60 + "\n")
        
    except Exception as e:
        logging.error(f"\n[ERROR] Pipeline failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()

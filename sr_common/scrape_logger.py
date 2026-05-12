import os
import csv
import logging
from typing import List, Optional
from .models import ScrapeResult

logger = logging.getLogger("sr_common.scrape_logger")

class ScrapeLogger:
    """
    Handles persistent multi-row CSV logging for audit trails and caching.
    Folder: Scrap Logs/
    """
    def __init__(self, engine_type: str):
        self.log_dir = "Scrap Logs"
        os.makedirs(self.log_dir, exist_ok=True)
        self.filepath = os.path.join(self.log_dir, f"type{engine_type.upper()}_scrape_log.csv")
        self.headers = [
            "Primary Domain", 
            "URL", 
            "Is Index", 
            "Job ID", 
            "S3 URL", 
            "Markdown Content", 
            "Final Concatenated"
        ]
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(self.headers)

    def log_results(self, primary_domain: str, results: List[ScrapeResult], final_concatenated: str = ""):
        """
        Logs a primary domain and its sub-pages to the CSV.
        The final_concatenated content is only saved on the Index row.
        """
        try:
            with open(self.filepath, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                for res in results:
                    writer.writerow([
                        primary_domain,
                        res.url,
                        "Yes" if res.is_index else "No",
                        res.job_id or "N/A",
                        res.s3_url or "N/A",
                        res.markdown[:1000] + "..." if len(res.markdown) > 1000 else res.markdown, # Truncate for CSV usability
                        final_concatenated if res.is_index else ""
                    ])
        except Exception as e:
            logger.error(f"Failed to log results for {primary_domain}: {e}")

    def is_cached(self, primary_domain: str) -> bool:
        """Checks if the domain has already been successfully scraped."""
        if not os.path.exists(self.filepath):
            return False
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row["Primary Domain"] == primary_domain and row["Is Index"] == "Yes":
                        return True
        except Exception as e:
            logger.error(f"Error checking cache for {primary_domain}: {e}")
        return False

    def get_cached_content(self, primary_domain: str) -> Optional[str]:
        """Retrieves the Final Concatenated content from the cache."""
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row["Primary Domain"] == primary_domain and row["Is Index"] == "Yes":
                        return row["Final Concatenated"]
        except Exception as e:
            logger.error(f"Error getting cached content for {primary_domain}: {e}")
        return None

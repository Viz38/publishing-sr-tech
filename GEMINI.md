# SR Publishing Engine: Technical Documentation v7.0

## Unified Hybrid Architecture
The v7.0 engine utilizes a hybrid approach to balance speed, resource efficiency, and anti-scraping resilience.

### 1. Hybrid Scraping Lifecycle
1. **Index Fetch**: The local engine (via `sr_common.local_scraper`) fetches the homepage using a 4-tier waterfall (HTTPX -> Scrapling -> Camoufox -> Playwright).
2. **Link Extraction**: `sr_common.link_extractor` identifies high-priority navigation links (About, Products, etc.) using region-based DOM analysis.
3. **External Crawl**: Sub-pages are offloaded to the **Tracxn Tech Scraper API** via `sr_common.tech_scraper`. The client handles Job ID submission, status polling, and S3 result fetching.
4. **Data Aggregation**: Content from all pages is concatenated, truncated to 40,000 characters, and passed to Gemini for processing.

### 2. Shared Common Library (`sr_common`)
- **`tech_scraper.py`**: Manages async interactions with the external scraping API.
- **`link_extractor.py`**: Robust fail-safe logic for link discovery.
- **`scrape_logger.py`**: Grouped domain-level CSV logging for auditability and content persistence.
- **`config.py`**: Centralized Pydantic-based configuration management from `.env`.

### 3. Google Sheets UI Integration
Real-time status feedback is written to hardcoded columns to ensure UI consistency regardless of row shifts:
- **Type A**: Column I (Index 8)
- **Type B**: Column H (Index 7)
- **Type C**: Column I (Index 8)

### 4. Security & Persistence
- **Credential Reconstruction**: `control.sh` reconstructs service account JSONs on-the-fly from `.env` variables (e.g., `TYPEA_CREDS_JSON`).
- **Persistence**: 
    - **macOS**: Managed via `launchd` plists in `~/Library/LaunchAgents`.
    - **Ubuntu**: Managed via `systemd` services with automatic restart policies.

## Operational Commands
- `./control.sh`: Main entry point for setup, startup, and monitoring.
- `Type[A/B/C]/Logs/api.logs`: Primary log for API and pipeline lifecycle.
- `Scrap Logs/`: CSV storage for historical scrape data and Job IDs.

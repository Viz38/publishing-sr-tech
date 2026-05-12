# CHANGELOG
All notable changes to this project are documented here.

## [2026-05-12] Unified Hybrid Tech Scraper Migration (v7.0)
### Architecture
- **Unified Scraping Engine**: Migrated from fragmented 4-tier local scraping to a centralized hybrid model.
- **Shared Library (`sr_common`)**:
  - `tech_scraper.py`: New client for Tracxn Tech Scraper API with async Job ID polling and S3 fetching.
  - `local_scraper.py`: Consolidated legacy 4-tier local scraping logic for homepage/nav-link extraction.
  - `link_extractor.py`: Optimized navigation link extraction with region-based detection and fallback body scanning.
  - `scrape_logger.py`: Implemented multi-row CSV logging in `Scrap Logs/` for full auditability and caching.
- **Engine Refactoring**:
  - `TypeA`, `TypeB`, and `TypeC` now use the same hybrid scraping flow.
  - Offloaded sub-page crawling to external Tech Scraper API, reducing local resource consumption.
  - Consolidated all Tracxn API interactions into `sr_common`.

### UI & Feedback
- **Real-time Status Mapping**:
  - Hardcoded column mapping for live progress feedback in Google Sheets.
  - Type A: Column I (Index 8)
  - Type B: Column H (Index 7)
  - Type C: Column I (Index 8)
- **Detailed Status States**: Added granular states like "4 Links Scraping", "2 Partial - Success", "Completed", etc.

### Security & Deployment
- **Credential Reconstruction**: Refactored `control.sh` to generate `TypeA/B/C.json` files dynamically from `.env`.
- **Secret Isolation**: Removed all hardcoded endpoints, tokens, and keys. All configuration is now managed via `.env`.
- **Dependency Cleanup**: Purged legacy browser-based setup steps from the initialization process.

### Fixes & Stability
- **Fail-safe link extraction**: Improved link discovery for websites without standard header/footer tags.
- **Persistent Caching**: Engines now check `Scrap Logs/` for cached content before initiating new scrapes.
- **Improved Recovery**: Standardized error handling across all tiers to prevent stuck "Running" states.

## [Previous Versions]
- v6.0: Persistent background service management (launchd/systemd).
- v5.0: Core engine stabilization and cross-platform support.

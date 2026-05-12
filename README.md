# SR Publishing Engine v7.0: Unified Hybrid Tech Scraper

The SR Publishing Engine is a high-performance automation suite designed to scale the Tracxn publishing pipeline. Version 7.0 introduces a centralized hybrid architecture that combines local link extraction with professional-grade external scraping APIs.

## Key Features
- **Hybrid Scraping Flow**: Uses local lightweight scraping for homepage navigation link extraction and offloads deep sub-page crawling to the Tracxn Tech Scraper API.
- **Unified Logic**: Consolidated scraping, link extraction, and logging into a shared `sr_common` library used by all engine types (A, B, C).
- **Audit-Ready Logging**: Detailed CSV logging in `Scrap Logs/` with multi-row mapping for domains, sub-URLs, Job IDs, and raw data.
- **Security-First**: All credentials and endpoints are reconstructed from a single `.env` file, ensuring no secrets are stored in the codebase.
- **Real-time UI**: Live status updates directly in Google Sheets using hardcoded column mapping for high reliability.

## Quick Start
1. **Configure Environment**: Populate the `.env` file with necessary API tokens and credentials.
2. **Initialize**: Run `./control.sh` and select **Option 1** to set up virtual environments and reconstruct credentials.
3. **Start Engines**: Select **Option 2** (macOS) or **Option 3** (Ubuntu) to launch the pipelines in background mode.

## Project Structure
- `Type[A/B/C]/`: Modular pipeline engines specialized for different data depths and feeds.
- `sr_common/`: Shared utilities for API clients, scraping, and logging.
- `Scrap Logs/`: Persistent CSV logs for audit trails and content caching.
- `control.sh`: Centralized management script for lifecycle and persistence.

## Troubleshooting
If an engine appears stuck, use **Option 4** in `control.sh` to stop all services and **Option 2/3** to restart. Check `Type[A/B/C]/Logs/api.logs` for detailed diagnostic output.

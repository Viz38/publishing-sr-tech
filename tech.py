import asyncio
import httpx
import gspread_asyncio
from google.oauth2.service_account import Credentials

# --- Configuration ---
SHEET_ID = "1drv1o9BgxRWGtWAo40rd24-CddAW1L0_XgaU-cEUeuk"
CREDS_FILE = "credentials.json"
# Use the token provided in your Postman collection
ACCESS_TOKEN = "4xKOQWq_FxT9-botetG8BLABCII01e4S08d6XXQG3UGALu2n02tauaDRU72UM1Ux0ip12FR3vupEAQpbTnmKjk5VjXJ8V1rs7MhcjHoTaaf7foUVNYiwvASgXUWb-x-o"

def get_creds():
    creds = Credentials.from_service_account_file(CREDS_FILE)
    scoped = creds.with_scopes([
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ])
    return scoped

async def process_job(client, http_client, job_id, row_idx):
    """Handles the full lifecycle for a single Job ID."""
    if not job_id:
        return None

    headers = {
        "X-Request-Source": "Testing",
        "accessToken": ACCESS_TOKEN,
        "Content-Type": "application/json"
    }

    try:
        # 1. Track Job ID
        track_url = "https://platform.tracxn.com/utils/web-scraper/fetch/url/track"
        track_res = await http_client.post(track_url, headers=headers, json={"jobId": job_id})
        track_data = track_res.json()
        
        status = track_data.get("status", "UNKNOWN")
        output_data = track_data.get("output", {})
        last_updated_at = track_data.get("lastUpdatedAt", "")
        
        s3_markdown_url = output_data.get("markdown", "")
        signals = ", ".join(output_data.get("signals", [])) if isinstance(output_data.get("signals"), list) else str(output_data.get("signals", ""))
        page_http_status = output_data.get("pageHttpStatus", "")
        
        col_h_val = last_updated_at if status != "PROCESSING" else ""
        
        if status != "SUCCESS" or not s3_markdown_url:
            return [status, "N/A", "N/A", signals, page_http_status, col_h_val]

        # 2. Generate Signed URL
        sign_url = "https://platform.tracxn.com/utils/s3/signed-url"
        sign_res = await http_client.post(sign_url, headers=headers, json={"url": s3_markdown_url})
        signed_url = sign_res.json().get("url", "")

        # 3. Fetch Raw Content from S3
        content_res = await http_client.get(signed_url)
        raw_data = content_res.text[:5000] # Limiting size for Google Sheets cell limits

        return [status, signed_url, raw_data, signals, page_http_status, col_h_val]

    except Exception as e:
        print(f"Error processing {job_id}: {e}")
        return [f"Error: {str(e)}", "", "", "", "", ""]

async def main():
    agcm = gspread_asyncio.AsyncioGspreadClientManager(get_creds)
    agc = await agcm.authorize()
    
    sh = await agc.open_by_key(SHEET_ID)
    worksheet = await sh.worksheet("console")

    # Fetch Job IDs and Statuses
    all_job_ids = await worksheet.col_values(2)
    jobs_to_process = all_job_ids[1:] # Skip header
    
    all_statuses = await worksheet.col_values(3)
    existing_statuses = all_statuses[1:] if len(all_statuses) > 1 else []
    existing_statuses += [""] * (len(jobs_to_process) - len(existing_statuses))
    
    print(f"Found {len(jobs_to_process)} jobs total.")

    BATCH_SIZE = 80
    CONCURRENCY_LIMIT = 80 # Updated to 80 per user request
    RATE_LIMIT_SLEEP = 0.01 # Lowered drastically so tasks can queue and run in parallel instantly

    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)

    async def throttled_process(http_client, job, r_idx):
        async with semaphore:
            return await process_job(agc, http_client, job, r_idx)

    async with httpx.AsyncClient(timeout=30.0) as http_client:
        for batch_idx in range(0, len(jobs_to_process), BATCH_SIZE):
            batch_jobs = jobs_to_process[batch_idx:batch_idx+BATCH_SIZE]
            batch_statuses = existing_statuses[batch_idx:batch_idx+BATCH_SIZE]
            
            active_tasks = []
            for i, (job_id, status) in enumerate(zip(batch_jobs, batch_statuses)):
                row_idx = batch_idx + i + 2
                if status and status.strip() not in ["", "PROCESSING", "UNKNOWN"]:
                    print(f"Skipping {job_id} at Row {row_idx} (Status: {status})")
                    continue
                active_tasks.append((row_idx, job_id))

            if not active_tasks:
                print(f"--- Skipping Batch {batch_idx//BATCH_SIZE + 1} (All already processed) ---")
                continue

            print(f"--- Processing Batch {batch_idx//BATCH_SIZE + 1} (Rows {batch_idx+2} to {batch_idx+2+len(batch_jobs)-1}) ---")
            
            tasks = []
            for row_idx, job_id in active_tasks:
                print(f"Dispatching job_id: {job_id} (Row {row_idx})")
                tasks.append(asyncio.create_task(throttled_process(http_client, job_id, row_idx)))
                await asyncio.sleep(RATE_LIMIT_SLEEP)
            
            batch_results = await asyncio.gather(*tasks)
            
            updates = []
            for (row_idx, _), res in zip(active_tasks, batch_results):
                if res:
                    updates.append({
                        'range': f'C{row_idx}:H{row_idx}',
                        'values': [res]
                    })
            
            if updates:
                await worksheet.batch_update(updates)
                print(f"Updated {len(updates)} rows in spreadsheet for this batch.")
                
    print(f"Job processing entirely complete.")

if __name__ == "__main__":
    asyncio.run(main())
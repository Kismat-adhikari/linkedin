# LinkedIn Job Scraper

A Python-based web scraper that extracts comprehensive job posting data from LinkedIn using Playwright with proxy support.

## Features

- 🔍 Deep scraping - Navigates to each job posting for complete data extraction
- 🔄 Proxy rotation - Automatic proxy switching to avoid rate limiting
- 💾 Progressive saving - Saves data after each job (no data loss on crashes)
- 📊 Dual output - Exports to both JSON and CSV formats
- 🎯 Smart extraction - Finds salary info even in plain text descriptions
- 👀 Visible browser - Watch the scraping process in real-time

## Installation

1. Clone the repository:
```bash
git clone https://github.com/Kismat-adhikari/linkedin.git
cd linkedin
```

2. Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

3. Set up your proxies:
   - Add your proxies to `proxies.txt` (one per line)
   - Format: `ip:port:username:password` or `ip:port`

## Usage

Run the scraper:
```bash
python linkedin_scraper.py
```

You'll be prompted to:
1. Enter a LinkedIn job search URL
2. Specify number of pages to scrape
3. Choose whether to use proxies

## Output

Results are saved in the `output/` folder:
- `linkedin_jobs_YYYYMMDD_HHMMSS.json` - JSON format
- `linkedin_jobs_YYYYMMDD_HHMMSS.csv` - CSV format

## Extracted Data

- Job ID
- Job Title
- Company Name
- Location
- Salary (when available)
- Job Type (Full-time, Part-time, Contract, etc.)
- Posted Date
- Full Job Description
- Job URL
- Scraped Timestamp

## Configuration

Edit `CONFIG` in `linkedin_scraper.py`:
- `timeout`: Page load timeout (default: 10000ms)
- `retry_attempts`: Number of retries per request (default: 3)
- `headless`: Run browser in headless mode (default: False)

## Notes

- Success rate typically 60-80% depending on LinkedIn's rate limiting
- Some jobs may require authentication to view
- Respects LinkedIn's structure and uses ethical scraping practices

## License

MIT License

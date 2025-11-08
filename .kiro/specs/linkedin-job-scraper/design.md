# Design Document

## Overview

The LinkedIn Job Scraper is a command-line Python application that uses Playwright to automate browser interactions with LinkedIn's job search platform. The system implements a deep scraping strategy where it navigates through search result pages, clicks into individual job postings to extract comprehensive metadata, and exports the data in multiple formats. The architecture emphasizes resilience through proxy rotation, progressive data saving, and comprehensive error handling.

## Architecture

### High-Level Architecture

```
┌─────────────────┐
│  CLI Interface  │
│  (User Input)   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│     Scraper Controller              │
│  - Orchestrates scraping workflow   │
│  - Manages pagination               │
│  - Coordinates components           │
└────────┬────────────────────────────┘
         │
         ├──────────────┬──────────────┬──────────────┐
         ▼              ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│Proxy Manager │ │Browser Engine│ │Data Extractor│ │Data Exporter │
│              │ │              │ │              │ │              │
│- Load proxies│ │- Playwright  │ │- Parse HTML  │ │- JSON writer │
│- Rotate      │ │- Navigation  │ │- Extract     │ │- CSV writer  │
│- Validate    │ │- Wait logic  │ │  fields      │ │- Progressive │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
```

### Component Interaction Flow

```
User Input → Scraper Controller → Proxy Manager (get proxy)
                ↓
         Browser Engine (launch with proxy)
                ↓
         Navigate to search URL
                ↓
         For each page:
           ├─ Extract job card URLs
           ├─ For each job:
           │    ├─ Click job card
           │    ├─ Wait for detail panel
           │    ├─ Data Extractor (extract fields)
           │    └─ Data Exporter (save immediately)
           └─ Navigate to next page
                ↓
         Final save and cleanup
```

## Components and Interfaces

### 1. CLI Interface Module

**Responsibility:** Handle user interaction and input validation

**Functions:**
- `get_user_input()` → Returns `(url: str, num_pages: int)`
  - Prompts for LinkedIn job search URL
  - Prompts for number of pages to scrape
  - Validates URL format (contains "linkedin.com/jobs/search")
  - Validates num_pages is positive integer

### 2. Proxy Manager Module

**Responsibility:** Manage proxy pool and rotation logic

**Class: ProxyManager**

```python
class ProxyManager:
    def __init__(self, proxy_file_path: str)
    def load_proxies() → List[str]
    def get_current_proxy() → str
    def rotate_proxy() → str
    def has_proxies_remaining() → bool
```

**Key Logic:**
- Read proxies from file (one per line)
- Maintain current proxy index
- Cycle through proxies on rotation
- Track failed proxies (optional enhancement)

### 3. Browser Engine Module

**Responsibility:** Manage Playwright browser instance and navigation

**Class: BrowserEngine**

```python
class BrowserEngine:
    def __init__(self, proxy: str, headless: bool = False)
    def launch() → None
    def navigate_to(url: str) → None
    def wait_for_selector(selector: str, timeout: int) → None
    def click_element(selector: str) → None
    def get_page_content() → str
    def close() → None
```

**Key Features:**
- Launch Chrome with proxy configuration
- Non-headless mode for visibility
- Configurable timeouts for dynamic content
- Handle navigation errors and retries

### 4. Data Extractor Module

**Responsibility:** Parse HTML and extract job data fields

**Class: DataExtractor**

```python
class DataExtractor:
    def extract_job_cards(page_content: str) → List[str]  # Returns job URLs
    def extract_job_details(page_content: str) → Dict[str, str]
```

**Extracted Fields:**
- `job_title`: Text from job title element
- `company`: Company name
- `location`: Job location (city, state, remote status)
- `salary`: Salary range or "Not specified"
- `job_type`: Full-time, Part-time, Contract, etc. or "Not specified"
- `posted_date`: Relative date (e.g., "2 days ago")
- `description`: Full job description text
- `job_url`: Direct link to the job posting

**Selector Strategy:**
- Use multiple fallback selectors for each field
- Handle missing elements gracefully
- Clean extracted text (strip whitespace, remove extra newlines)

### 5. Data Exporter Module

**Responsibility:** Save scraped data to JSON and CSV files

**Class: DataExporter**

```python
class DataExporter:
    def __init__(self, base_filename: str)
    def save_job(job_data: Dict[str, str]) → None
    def finalize() → None
```

**Key Features:**
- Generate timestamped filenames: `linkedin_jobs_YYYYMMDD_HHMMSS.json/csv`
- Append mode for progressive saving
- Ensure data consistency between JSON and CSV
- Handle file I/O errors

### 6. Scraper Controller Module

**Responsibility:** Orchestrate the entire scraping workflow

**Class: ScraperController**

```python
class ScraperController:
    def __init__(self, url: str, num_pages: int, proxy_manager: ProxyManager)
    def run() → None
    def scrape_page(page_num: int) → List[Dict]
    def scrape_job(job_url: str) → Dict
    def handle_captcha() → bool
    def handle_error(error: Exception) → None
```

**Workflow:**
1. Initialize browser with first proxy
2. For each page (0 to num_pages):
   - Navigate to search URL with `start=page*25`
   - Extract all job card URLs
   - For each job URL:
     - Click job card
     - Wait for detail panel to load
     - Extract job details
     - Save immediately to JSON/CSV
     - Log progress
3. Handle errors and proxy rotation
4. Finalize and close browser

## Data Models

### Job Data Structure

```python
{
    "job_title": str,
    "company": str,
    "location": str,
    "salary": str,  # "Not specified" if unavailable
    "job_type": str,  # "Not specified" if unavailable
    "posted_date": str,
    "description": str,
    "job_url": str,
    "scraped_at": str  # ISO timestamp
}
```

### Configuration

```python
{
    "proxy_file": "proxies.txt",
    "headless": False,
    "timeout": 10000,  # milliseconds
    "retry_attempts": 3,
    "jobs_per_page": 25
}
```

## Error Handling

### Error Categories and Responses

1. **Network Errors (Timeout, Connection Refused)**
   - Retry up to 3 times with current proxy
   - If all retries fail, rotate proxy
   - If all proxies exhausted, save data and terminate

2. **CAPTCHA Detection**
   - Detect CAPTCHA by checking for specific elements
   - Immediately rotate to next proxy
   - Retry the current job

3. **Element Not Found**
   - Log warning with job URL
   - Mark field as "Not specified"
   - Continue to next field

4. **Invalid User Input**
   - Display error message
   - Re-prompt for correct input
   - Validate before proceeding

5. **File I/O Errors**
   - Log error with details
   - Attempt to save to alternate location
   - Ensure no data loss

### Retry Logic

```
Attempt 1 → Fail → Wait 2s → Attempt 2 → Fail → Wait 4s → Attempt 3 → Fail
    ↓
Rotate Proxy → Retry from Attempt 1
    ↓
If all proxies exhausted → Save partial data → Exit with error
```

## LinkedIn-Specific Considerations

### Page Structure

- **Search Results URL Pattern:** `https://www.linkedin.com/jobs/search/?keywords=...&start=0`
- **Pagination:** Increment `start` parameter by 25 for each page
- **Job Cards:** Located in search results list, each has a unique job ID
- **Detail Panel:** Loads dynamically when job card is clicked (right side panel)

### Key Selectors (Approximate - will need testing)

```python
SELECTORS = {
    "job_cards": ".jobs-search__results-list li",
    "job_title": ".job-details-jobs-unified-top-card__job-title",
    "company": ".job-details-jobs-unified-top-card__company-name",
    "location": ".job-details-jobs-unified-top-card__bullet",
    "salary": ".job-details-jobs-unified-top-card__job-insight span",
    "job_type": ".job-details-jobs-unified-top-card__job-insight span",
    "posted_date": ".job-details-jobs-unified-top-card__posted-date",
    "description": ".jobs-description__content",
    "captcha": "#captcha-internal"
}
```

### Dynamic Content Handling

- Wait for detail panel to be visible before extraction
- Use `page.wait_for_selector()` with reasonable timeouts
- Scroll to elements if needed to trigger lazy loading
- Handle stale element references by re-querying

## Testing Strategy

### Manual Testing Approach

1. **Proxy Validation**
   - Test with valid proxies from proxies.txt
   - Test with invalid proxy to verify rotation
   - Test with all proxies failing

2. **Data Extraction**
   - Verify all fields are extracted correctly
   - Test jobs with missing salary/job type
   - Verify "Not specified" is used for missing fields

3. **Pagination**
   - Test with 1 page
   - Test with multiple pages (3-5)
   - Test when requested pages exceed available results

4. **Error Scenarios**
   - Simulate network timeout
   - Test CAPTCHA detection and rotation
   - Test mid-scrape failure and partial save

5. **Output Validation**
   - Verify JSON structure and content
   - Verify CSV format and content
   - Confirm both files have identical data
   - Check timestamp in filenames

### Success Criteria

- All specified fields extracted for jobs where data is available
- Proxy rotation works without manual intervention
- Partial data saved on failure
- Both JSON and CSV files created with correct data
- Visible browser shows scraping progress
- Terminal displays progress updates

# Implementation Plan

- [x] 1. Set up project structure and dependencies



  - Create main scraper script file `linkedin_scraper.py`
  - Create `requirements.txt` with Playwright and CSV dependencies
  - Add configuration constants for selectors, timeouts, and file paths
  - _Requirements: 1.3, 2.2, 3.1_

- [ ] 2. Implement Proxy Manager module
  - [ ] 2.1 Create ProxyManager class with proxy loading functionality
    - Read proxies from `proxies.txt` file
    - Parse and validate proxy format
    - Store proxies in a list with current index tracker
    - _Requirements: 2.1, 2.2_
  
  - [ ] 2.2 Implement proxy rotation logic
    - Add method to get current proxy
    - Add method to rotate to next proxy with cycling
    - Add method to check if proxies remain available
    - _Requirements: 2.3, 2.4, 2.5_

- [ ] 3. Implement CLI Interface module
  - [ ] 3.1 Create user input functions
    - Prompt user for LinkedIn job search URL
    - Prompt user for number of pages to scrape
    - _Requirements: 1.1, 1.2_
  
  - [ ] 3.2 Add input validation
    - Validate URL contains "linkedin.com/jobs/search"
    - Validate number of pages is a positive integer
    - Display error messages and re-prompt on invalid input
    - _Requirements: 1.3, 8.4_

- [ ] 4. Implement Browser Engine module
  - [ ] 4.1 Create BrowserEngine class with Playwright initialization
    - Configure Playwright to launch Chrome in non-headless mode
    - Set up proxy configuration for browser context
    - Implement browser launch and close methods
    - _Requirements: 2.3, 3.1, 3.2_
  
  - [ ] 4.2 Add navigation and interaction methods
    - Implement navigate_to method with error handling
    - Implement wait_for_selector with configurable timeout
    - Implement click_element method
    - Add method to get page content
    - _Requirements: 3.3, 4.3, 8.2_

- [ ] 5. Implement Data Extractor module
  - [ ] 5.1 Create DataExtractor class with job card extraction
    - Parse search results page HTML
    - Extract all job card elements and their URLs
    - Handle cases where no job cards are found
    - _Requirements: 4.1_
  
  - [ ] 5.2 Implement detailed job data extraction
    - Extract job title from detail panel
    - Extract company name from detail panel
    - Extract location from detail panel
    - Extract salary with fallback to "Not specified"
    - Extract job type with fallback to "Not specified"
    - Extract posted date from detail panel
    - Extract full job description text
    - Extract and construct job URL
    - Clean and normalize all extracted text
    - _Requirements: 4.4, 4.5_

- [ ] 6. Implement Data Exporter module
  - [ ] 6.1 Create DataExporter class with file initialization
    - Generate timestamped filename in format `linkedin_jobs_YYYYMMDD_HHMMSS`
    - Initialize JSON file with empty array structure
    - Initialize CSV file with headers
    - _Requirements: 6.1, 6.2, 6.3_
  
  - [ ] 6.2 Implement progressive save functionality
    - Add method to append single job data to JSON file
    - Add method to append single job data to CSV file
    - Ensure both files are updated simultaneously
    - Handle file I/O errors gracefully
    - _Requirements: 6.4, 7.1, 7.2_

- [ ] 7. Implement Scraper Controller module
  - [ ] 7.1 Create ScraperController class with initialization
    - Accept URL, number of pages, and ProxyManager instance
    - Initialize BrowserEngine with first proxy
    - Initialize DataExporter with timestamped filename
    - Set up progress tracking variables
    - _Requirements: 1.4, 8.4_
  
  - [ ] 7.2 Implement page scraping logic
    - Navigate to search URL with calculated start parameter
    - Extract all job card URLs from current page
    - Iterate through each job card URL
    - Click job card and wait for detail panel to load
    - Extract job details using DataExtractor
    - Save job data immediately using DataExporter
    - Display progress in terminal (current job / total jobs)
    - _Requirements: 4.1, 4.2, 4.3, 5.1, 5.2, 8.4_
  
  - [ ] 7.3 Implement pagination logic
    - Calculate next page URL by incrementing start parameter by 25
    - Navigate to next page after completing current page
    - Continue until requested number of pages is reached
    - Handle case where available pages are less than requested
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [ ] 7.4 Implement error handling and retry logic
    - Detect CAPTCHA by checking for CAPTCHA elements
    - Rotate proxy on CAPTCHA detection and retry
    - Retry failed requests up to 3 times with current proxy
    - Rotate proxy after exhausting retries
    - Log errors for individual job failures and continue
    - Save all collected data before terminating on fatal errors
    - Display error messages and final job count on failure
    - _Requirements: 2.3, 2.4, 2.5, 7.2, 7.3, 8.1, 8.2, 8.3_

- [ ] 8. Implement main execution flow
  - Wire together all modules in main function
  - Get user input from CLI Interface
  - Initialize ProxyManager with proxies.txt
  - Create ScraperController instance
  - Execute scraping workflow
  - Handle top-level exceptions and ensure cleanup
  - Display completion message with output file names
  - _Requirements: 1.1, 1.2, 2.1, 7.2, 7.3_

- [ ] 9. Add LinkedIn-specific selector configuration
  - Define selector constants for all job fields
  - Implement multiple fallback selectors for critical fields
  - Add selector for CAPTCHA detection
  - Document selector strategy for future maintenance
  - _Requirements: 4.4, 4.5_

- [ ] 10. Finalize and validate complete workflow
  - Test complete scraping workflow with sample LinkedIn URL
  - Verify all fields are extracted correctly including salary and job type
  - Verify proxy rotation works on blocks
  - Verify JSON and CSV files are created with correct data
  - Verify partial save works on mid-scrape failure
  - Verify visible Chrome window displays scraping activity
  - _Requirements: 3.2, 4.4, 6.4, 7.1, 7.2_

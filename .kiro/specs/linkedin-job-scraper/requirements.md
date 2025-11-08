# Requirements Document

## Introduction

The LinkedIn Job Scraper is a Python-based web scraping tool that extracts comprehensive job posting data from LinkedIn job search results. The system uses Playwright with proxy rotation to navigate LinkedIn's job search pages, click into individual job postings to extract detailed metadata, and export the collected data in both JSON and CSV formats. The scraper operates with a visible Chrome browser window for monitoring and debugging purposes.

## Glossary

- **Scraper**: The automated web scraping system that extracts job data from LinkedIn
- **Proxy Pool**: The collection of proxy servers read from proxies.txt used for request rotation
- **Job Card**: A job listing element displayed on LinkedIn's search results page
- **Job Detail Panel**: The expanded view showing complete job information when a job card is clicked
- **Deep Scrape**: The process of clicking into each individual job posting to extract complete metadata
- **Progressive Save**: The mechanism to save scraped data incrementally to prevent data loss on failure

## Requirements

### Requirement 1

**User Story:** As a user, I want to provide a LinkedIn job search URL and specify the number of pages to scrape, so that I can collect job data from multiple search result pages

#### Acceptance Criteria

1. WHEN the Scraper starts, THE Scraper SHALL prompt the user to input a LinkedIn job search URL via terminal
2. WHEN the user provides the URL, THE Scraper SHALL prompt the user to input the number of pages to scrape via terminal
3. THE Scraper SHALL validate that the provided URL is a valid LinkedIn job search URL
4. THE Scraper SHALL calculate the total number of jobs to scrape based on 25 jobs per page multiplied by the number of pages requested

### Requirement 2

**User Story:** As a user, I want the scraper to use proxies from my proxies.txt file with automatic rotation, so that I can avoid being blocked by LinkedIn

#### Acceptance Criteria

1. WHEN the Scraper initializes, THE Scraper SHALL read all proxy addresses from the proxies.txt file located in the workspace root
2. THE Scraper SHALL validate that at least one proxy is available in the proxies.txt file
3. WHEN the Scraper detects a CAPTCHA challenge, THE Scraper SHALL rotate to the next proxy from the Proxy Pool and retry the request
4. WHEN the Scraper detects a blocked request or connection failure, THE Scraper SHALL rotate to the next proxy from the Proxy Pool and retry the request
5. THE Scraper SHALL cycle through all available proxies in the Proxy Pool before reporting a failure

### Requirement 3

**User Story:** As a user, I want the scraper to use Playwright with a visible Chrome browser, so that I can monitor the scraping process in real-time

#### Acceptance Criteria

1. THE Scraper SHALL launch Playwright with Chrome browser in non-headless mode
2. THE Scraper SHALL configure the browser to display all navigation and interaction activities visibly
3. WHEN the Scraper navigates between pages, THE Scraper SHALL display the navigation in the visible Chrome window

### Requirement 4

**User Story:** As a user, I want the scraper to perform deep scraping by clicking into each job posting, so that I can extract complete metadata including salary and job type

#### Acceptance Criteria

1. WHEN the Scraper loads a search results page, THE Scraper SHALL identify all Job Cards on the page
2. FOR each Job Card identified, THE Scraper SHALL click on the Job Card to open the Job Detail Panel
3. WHEN the Job Detail Panel opens, THE Scraper SHALL wait for all dynamic content to load before extracting data
4. THE Scraper SHALL extract the following fields from each Job Detail Panel: job title, company name, location, salary, job description, posted date, job type, and job URL
5. WHEN a field is not available in the Job Detail Panel, THE Scraper SHALL record the field value as "Not specified"

### Requirement 5

**User Story:** As a user, I want the scraper to navigate through multiple pages of search results, so that I can collect data from the number of pages I specified

#### Acceptance Criteria

1. WHEN the Scraper completes scraping all jobs on the current page, THE Scraper SHALL increment the URL start parameter by 25 to navigate to the next page
2. THE Scraper SHALL continue navigating to subsequent pages until the number of pages specified by the user is reached
3. WHEN the Scraper reaches the last available page before completing the requested number of pages, THE Scraper SHALL stop and save all collected data

### Requirement 6

**User Story:** As a user, I want the scraped data saved in both JSON and CSV formats with unique filenames, so that I can use the data in different applications and keep historical records

#### Acceptance Criteria

1. WHEN the Scraper completes data collection, THE Scraper SHALL generate a unique filename using a timestamp in the format "linkedin_jobs_YYYYMMDD_HHMMSS"
2. THE Scraper SHALL save all collected job data to a JSON file with the generated filename
3. THE Scraper SHALL save all collected job data to a CSV file with the generated filename
4. THE Scraper SHALL ensure both JSON and CSV files contain identical data with all extracted fields

### Requirement 7

**User Story:** As a user, I want the scraper to save partial results if it fails midway, so that I don't lose all collected data when errors occur

#### Acceptance Criteria

1. WHEN the Scraper successfully extracts data from a job posting, THE Scraper SHALL immediately append the data to both JSON and CSV output files
2. IF the Scraper encounters a fatal error during execution, THEN THE Scraper SHALL ensure all previously scraped data is saved to the output files before terminating
3. THE Scraper SHALL log the number of jobs successfully scraped before any failure occurs

### Requirement 8

**User Story:** As a user, I want robust error handling and retry logic, so that temporary issues don't cause the entire scraping process to fail

#### Acceptance Criteria

1. WHEN the Scraper fails to extract data from a specific job posting, THE Scraper SHALL log the error and continue to the next job posting
2. WHEN the Scraper encounters a network timeout, THE Scraper SHALL retry the request up to 3 times with the current proxy before rotating proxies
3. WHEN the Scraper exhausts all proxies without success, THE Scraper SHALL terminate and save all collected data with an error message
4. THE Scraper SHALL display progress information in the terminal including current job number and total jobs to scrape

"""
LinkedIn Job Scraper
A web scraping tool that extracts comprehensive job posting data from LinkedIn.
"""

import json
import csv
import re
from datetime import datetime
from typing import List, Dict, Optional
from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError as PlaywrightTimeout
import time

# Configuration Constants
CONFIG = {
    "proxy_file": "proxies.txt",
    "headless": False,
    "timeout": 10000,  # milliseconds
    "retry_attempts": 3,
    "jobs_per_page": 25
}

# LinkedIn Selectors
SELECTORS = {
    "job_cards": "ul.jobs-search__results-list > li",
    "job_card_link": "a.job-card-list__title",
    "job_title": [
        "h1.job-details-jobs-unified-top-card__job-title",
        "h2.t-24",
        ".job-details-jobs-unified-top-card__job-title"
    ],
    "company": [
        ".job-details-jobs-unified-top-card__company-name",
        "a.app-aware-link",
        ".jobs-unified-top-card__company-name"
    ],
    "location": [
        ".job-details-jobs-unified-top-card__bullet",
        ".jobs-unified-top-card__bullet",
        "span.jobs-unified-top-card__workplace-type"
    ],
    "salary": [
        ".job-details-jobs-unified-top-card__job-insight--highlight",
        ".jobs-unified-top-card__job-insight--highlight",
        "span.jobs-unified-top-card__job-insight-text"
    ],
    "job_type": [
        ".job-details-jobs-unified-top-card__job-insight",
        ".jobs-unified-top-card__job-insight",
        "span.jobs-unified-top-card__workplace-type"
    ],
    "posted_date": [
        ".job-details-jobs-unified-top-card__posted-date",
        ".jobs-unified-top-card__posted-date",
        "span.jobs-unified-top-card__posted-date"
    ],
    "description": [
        ".jobs-description__content",
        ".jobs-box__html-content",
        "div.jobs-description"
    ],
    "captcha": ["#captcha-internal", ".captcha", "[data-test='captcha']"]
}


class ProxyManager:
    """Manages proxy pool and rotation logic."""
    
    def __init__(self, proxy_file_path: str):
        self.proxy_file_path = proxy_file_path
        self.proxies: List[str] = []
        self.current_index = 0
        self.load_proxies()
    
    def load_proxies(self) -> List[str]:
        """Read and validate proxies from file."""
        try:
            with open(self.proxy_file_path, 'r') as f:
                self.proxies = [line.strip() for line in f if line.strip()]
            
            if not self.proxies:
                raise ValueError(f"No proxies found in {self.proxy_file_path}")
            
            print(f"✓ Loaded {len(self.proxies)} proxies from {self.proxy_file_path}")
            return self.proxies
        except FileNotFoundError:
            raise FileNotFoundError(f"Proxy file not found: {self.proxy_file_path}")
    
    def get_current_proxy(self) -> str:
        """Get the current proxy."""
        return self.proxies[self.current_index]
    
    def rotate_proxy(self) -> str:
        """Rotate to the next proxy in the pool."""
        self.current_index = (self.current_index + 1) % len(self.proxies)
        proxy = self.get_current_proxy()
        print(f"↻ Rotated to proxy: {proxy}")
        return proxy
    
    def has_proxies_remaining(self) -> bool:
        """Check if there are proxies available."""
        return len(self.proxies) > 0


class BrowserEngine:
    """Manages Playwright browser instance and navigation."""
    
    def __init__(self, proxy: str, headless: bool = False):
        self.proxy = proxy
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
    
    def launch(self) -> None:
        """Launch browser with proxy configuration."""
        self.playwright = sync_playwright().start()
        
        proxy_config = None
        
        # Only configure proxy if one is provided
        if self.proxy:
            # Parse proxy format: ip:port:username:password or ip:port
            parts = self.proxy.split(':')
            
            if len(parts) == 4:
                # Format: ip:port:username:password
                ip, port, username, password = parts
                proxy_config = {
                    "server": f"http://{ip}:{port}",
                    "username": username,
                    "password": password
                }
            elif len(parts) == 2:
                # Format: ip:port
                ip, port = parts
                proxy_config = {
                    "server": f"http://{ip}:{port}"
                }
            else:
                raise ValueError(f"Invalid proxy format: {self.proxy}. Expected ip:port:user:pass or ip:port")
        
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            proxy=proxy_config
        )
        self.page = self.browser.new_page()
        
        if proxy_config:
            print(f"✓ Browser launched with proxy: {proxy_config['server']}")
        else:
            print(f"✓ Browser launched without proxy")
    
    def navigate_to(self, url: str) -> None:
        """Navigate to URL with error handling."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")
        
        self.page.goto(url, timeout=CONFIG["timeout"], wait_until="domcontentloaded")
    
    def wait_for_selector(self, selector: str, timeout: int = None) -> bool:
        """Wait for selector to appear."""
        if not self.page:
            return False
        
        try:
            self.page.wait_for_selector(selector, timeout=timeout or CONFIG["timeout"])
            return True
        except PlaywrightTimeout:
            return False
    
    def click_element(self, selector: str) -> bool:
        """Click an element."""
        if not self.page:
            return False
        
        try:
            self.page.click(selector, timeout=CONFIG["timeout"])
            return True
        except Exception as e:
            print(f"⚠ Failed to click element {selector}: {e}")
            return False
    
    def get_page(self) -> Optional[Page]:
        """Get the current page object."""
        return self.page
    
    def close(self) -> None:
        """Close browser and cleanup."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        print("✓ Browser closed")


class DataExtractor:
    """Extracts job data from LinkedIn pages."""
    
    @staticmethod
    def extract_salary_from_text(text: str) -> Optional[str]:
        """Extract salary information from text using regex patterns."""
        if not text:
            return None
        
        # Patterns to match salary information
        patterns = [
            # $100,000 - $150,000, $100k - $150k, $100K-$150K
            r'\$\s*\d{1,3}(?:,\d{3})*(?:\s*-\s*\$?\s*\d{1,3}(?:,\d{3})*)?(?:\s*(?:per year|per hour|/yr|/year|/hr|/hour|annually|hourly))?',
            r'\$\s*\d{1,3}[kK](?:\s*-\s*\$?\s*\d{1,3}[kK])?(?:\s*(?:per year|per hour|/yr|/year|/hr|/hour|annually|hourly))?',
            
            # 100k - 150k, 100K-150K (without $)
            r'\b\d{1,3}[kK]\s*-\s*\d{1,3}[kK](?:\s*(?:per year|per hour|/yr|/year|/hr|/hour|annually|hourly))?',
            
            # Salary: $100,000 or Compensation: $100k
            r'(?:salary|compensation|pay|wage)(?:\s*:)?\s*\$\s*\d{1,3}(?:,\d{3})*(?:[kK])?(?:\s*-\s*\$?\s*\d{1,3}(?:,\d{3})*(?:[kK])?)?',
            
            # Other currencies
            r'[€£¥]\s*\d{1,3}(?:,\d{3})*(?:\s*-\s*[€£¥]?\s*\d{1,3}(?:,\d{3})*)?',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Return the first match, cleaned up
                return matches[0].strip()
        
        return None
    
    @staticmethod
    def extract_job_type_from_text(text: str) -> Optional[str]:
        """Extract job type from text."""
        if not text:
            return None
        
        text_lower = text.lower()
        
        # Job type patterns
        job_types = [
            "full-time", "full time", "fulltime",
            "part-time", "part time", "parttime",
            "contract", "contractor",
            "temporary", "temp",
            "internship", "intern"
        ]
        
        for job_type in job_types:
            if job_type in text_lower:
                # Return normalized version
                if "full" in job_type:
                    return "Full-time"
                elif "part" in job_type:
                    return "Part-time"
                elif "contract" in job_type:
                    return "Contract"
                elif "temp" in job_type:
                    return "Temporary"
                elif "intern" in job_type:
                    return "Internship"
        
        return None
    
    @staticmethod
    def extract_job_cards(page: Page) -> List[str]:
        """Extract job card URLs from search results page."""
        job_ids = []
        
        try:
            # Wait for page to load
            time.sleep(3)
            
            # Try multiple selectors for job cards
            selectors_to_try = [
                "ul.scaffold-layout__list-container li",
                "ul.jobs-search__results-list li",
                "div.jobs-search-results__list-item",
                "li.jobs-search-results__list-item",
                "div[data-job-id]",
                "li[data-occludable-job-id]"
            ]
            
            job_cards = []
            for selector in selectors_to_try:
                job_cards = page.query_selector_all(selector)
                if job_cards:
                    print(f"✓ Found job cards using selector: {selector}")
                    break
            
            if not job_cards:
                print("⚠ No job cards found with any selector. Saving page screenshot for debugging...")
                page.screenshot(path="output/debug_screenshot.png")
                print("  → Screenshot saved to output/debug_screenshot.png")
                return []
            
            # Extract job IDs
            for card in job_cards:
                try:
                    # Try to get job ID from data attribute
                    job_id = card.get_attribute("data-job-id")
                    if not job_id:
                        job_id = card.get_attribute("data-occludable-job-id")
                    
                    # Try to find link with job ID
                    if not job_id:
                        link = card.query_selector("a[data-job-id]")
                        if link:
                            job_id = link.get_attribute("data-job-id")
                    
                    # Extract from href as last resort
                    if not job_id:
                        link = card.query_selector("a[href*='/jobs/view/']")
                        if link:
                            href = link.get_attribute("href")
                            if href and "/jobs/view/" in href:
                                job_id = href.split("/jobs/view/")[1].split("/")[0].split("?")[0]
                    
                    if job_id and job_id not in job_ids:
                        job_ids.append(job_id)
                
                except Exception as e:
                    continue
            
            print(f"✓ Found {len(job_ids)} job cards on page")
            return job_ids
        
        except Exception as e:
            print(f"⚠ Error extracting job cards: {e}")
            return []
    
    @staticmethod
    def extract_text_with_fallback(page: Page, selectors: List[str], default: str = "Not specified") -> str:
        """Try multiple selectors and return first match."""
        if isinstance(selectors, str):
            selectors = [selectors]
        
        for selector in selectors:
            try:
                element = page.query_selector(selector)
                if element:
                    text = element.inner_text().strip()
                    if text:
                        return text
            except Exception:
                continue
        
        return default
    
    @staticmethod
    def extract_job_details(page: Page, job_id: str) -> Dict[str, str]:
        """Extract detailed job information from job detail panel."""
        
        # Wait for content to load
        time.sleep(2)
        
        # Get the entire page text for fallback searching
        try:
            body = page.query_selector("body")
            full_page_text = body.inner_text() if body else ""
        except Exception:
            full_page_text = ""
        
        # Try multiple selectors for each field
        job_title_selectors = [
            "h1.t-24", "h1.job-details-jobs-unified-top-card__job-title",
            "h2.t-24", ".top-card-layout__title", "h1"
        ]
        
        company_selectors = [
            ".job-details-jobs-unified-top-card__company-name",
            ".topcard__org-name-link", ".topcard__flavor--black-link",
            "a.topcard__org-name-link", ".top-card-layout__second-subline a"
        ]
        
        location_selectors = [
            ".job-details-jobs-unified-top-card__bullet",
            ".topcard__flavor--bullet", ".top-card-layout__second-subline span"
        ]
        
        description_selectors = [
            ".jobs-description__content", ".show-more-less-html__markup",
            ".jobs-box__html-content", "article", ".description__text"
        ]
        
        # Extract fields
        job_title = DataExtractor.extract_text_with_fallback(page, job_title_selectors)
        company = DataExtractor.extract_text_with_fallback(page, company_selectors)
        location = DataExtractor.extract_text_with_fallback(page, location_selectors)
        description = DataExtractor.extract_text_with_fallback(page, description_selectors)
        
        # Try to extract posted date
        posted_date = "Not specified"
        try:
            posted_elements = page.query_selector_all("span")
            for elem in posted_elements:
                text = elem.inner_text().strip()
                if "ago" in text.lower() or "posted" in text.lower():
                    posted_date = text
                    break
        except Exception:
            pass
        
        job_data = {
            "job_id": job_id,
            "job_title": job_title,
            "company": company,
            "location": location,
            "salary": "Not specified",
            "job_type": "Not specified",
            "posted_date": posted_date,
            "description": description,
            "job_url": f"https://www.linkedin.com/jobs/view/{job_id}",
            "scraped_at": datetime.now().isoformat()
        }
        
        # Extract salary - search EVERYWHERE
        try:
            # Method 1: Look for "Base pay range" or similar labels
            salary_labels = ["base pay range", "salary range", "compensation", "pay range"]
            lines = full_page_text.split('\n')
            
            for i, line in enumerate(lines):
                line_lower = line.lower().strip()
                
                # Check if this line contains a salary label
                if any(label in line_lower for label in salary_labels):
                    # Check this line and next few lines for salary
                    for j in range(i, min(i + 5, len(lines))):
                        check_line = lines[j].strip()
                        if any(char in check_line for char in ["$", "€", "£", "¥"]):
                            job_data["salary"] = check_line
                            break
                    if job_data["salary"] != "Not specified":
                        break
            
            # Method 2: Use regex on full page text
            if job_data["salary"] == "Not specified":
                salary_from_text = DataExtractor.extract_salary_from_text(full_page_text)
                if salary_from_text:
                    job_data["salary"] = salary_from_text
            
            # Method 3: Look in specific elements
            if job_data["salary"] == "Not specified":
                all_spans = page.query_selector_all("span, div, li")
                for elem in all_spans:
                    try:
                        text = elem.inner_text().strip()
                        if len(text) < 200 and any(char in text for char in ["$", "€", "£", "¥"]):
                            # Check if it looks like a salary
                            if re.search(r'\$\s*\d', text) or re.search(r'\d+[kK]', text):
                                job_data["salary"] = text
                                break
                    except Exception:
                        continue
        
        except Exception as e:
            print(f"    ⚠ Error extracting salary: {e}")
        
        # Extract job type
        try:
            job_type_from_text = DataExtractor.extract_job_type_from_text(full_page_text)
            if job_type_from_text:
                job_data["job_type"] = job_type_from_text
        except Exception:
            pass
        
        return job_data


class DataExporter:
    """Saves scraped data to JSON and CSV files."""
    
    def __init__(self):
        import os
        
        # Create output folder if it doesn't exist
        os.makedirs("output", exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.base_filename = f"linkedin_jobs_{timestamp}"
        self.json_file = f"output/{self.base_filename}.json"
        self.csv_file = f"output/{self.base_filename}.csv"
        self.jobs_data: List[Dict] = []
        self.csv_initialized = False
        
        print(f"✓ Output files: {self.json_file}, {self.csv_file}")
    
    def save_job(self, job_data: Dict[str, str]) -> None:
        """Save a single job to both JSON and CSV."""
        self.jobs_data.append(job_data)
        
        # Save to JSON
        try:
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump(self.jobs_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠ Error saving to JSON: {e}")
        
        # Save to CSV
        try:
            fieldnames = ["job_id", "job_title", "company", "location", "salary", 
                         "job_type", "posted_date", "description", "job_url", "scraped_at"]
            
            mode = 'w' if not self.csv_initialized else 'a'
            with open(self.csv_file, mode, newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                if not self.csv_initialized:
                    writer.writeheader()
                    self.csv_initialized = True
                writer.writerow(job_data)
        except Exception as e:
            print(f"⚠ Error saving to CSV: {e}")
    
    def finalize(self) -> None:
        """Finalize export and display summary."""
        print(f"\n✓ Scraping complete! Saved {len(self.jobs_data)} jobs")
        print(f"  → JSON: {self.json_file}")
        print(f"  → CSV: {self.csv_file}")


def get_user_input() -> tuple:
    """Get LinkedIn URL and number of pages from user."""
    print("\n" + "="*60)
    print("LinkedIn Job Scraper")
    print("="*60 + "\n")
    
    # Get URL
    while True:
        url = input("Enter LinkedIn job search URL: ").strip()
        if "linkedin.com/jobs/search" in url or "linkedin.com/jobs" in url:
            break
        print("⚠ Invalid URL. Please enter a valid LinkedIn job search URL.")
    
    # Get number of pages
    while True:
        try:
            num_pages = int(input("Enter number of pages to scrape: ").strip())
            if num_pages > 0:
                break
            print("⚠ Please enter a positive number.")
        except ValueError:
            print("⚠ Please enter a valid number.")
    
    # Ask about proxy usage
    use_proxy = input("Use proxies from proxies.txt? (y/n): ").strip().lower()
    use_proxy = use_proxy == 'y' or use_proxy == 'yes'
    
    return url, num_pages, use_proxy


class ScraperController:
    """Orchestrates the entire scraping workflow."""
    
    def __init__(self, url: str, num_pages: int, proxy_manager: Optional[ProxyManager] = None):
        self.url = url
        self.num_pages = num_pages
        self.proxy_manager = proxy_manager
        self.browser_engine: Optional[BrowserEngine] = None
        self.data_exporter = DataExporter()
        self.total_jobs_scraped = 0
    
    def run(self) -> None:
        """Execute the scraping workflow."""
        try:
            # Initialize browser with first proxy
            self._initialize_browser()
            
            # Scrape each page
            for page_num in range(self.num_pages):
                print(f"\n{'='*60}")
                print(f"Scraping page {page_num + 1} of {self.num_pages}")
                print(f"{'='*60}")
                
                success = self.scrape_page(page_num)
                if not success:
                    print(f"⚠ Failed to scrape page {page_num + 1}")
                    break
            
            # Finalize
            self.data_exporter.finalize()
        
        except Exception as e:
            print(f"\n✗ Fatal error: {e}")
            print(f"Saving {self.total_jobs_scraped} jobs scraped before error...")
            self.data_exporter.finalize()
        
        finally:
            if self.browser_engine:
                self.browser_engine.close()
    
    def _initialize_browser(self) -> None:
        """Initialize browser with current proxy."""
        proxy = self.proxy_manager.get_current_proxy() if self.proxy_manager else None
        self.browser_engine = BrowserEngine(proxy, CONFIG["headless"])
        self.browser_engine.launch()
    
    def scrape_page(self, page_num: int) -> bool:
        """Scrape a single page of job results."""
        # Calculate URL with pagination
        start = page_num * CONFIG["jobs_per_page"]
        
        # Parse URL and update/add start parameter
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
        parsed = urlparse(self.url)
        params = parse_qs(parsed.query)
        params['start'] = [str(start)]
        
        # Reconstruct URL
        new_query = urlencode(params, doseq=True)
        page_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
        
        # Navigate to page with retry logic
        for attempt in range(CONFIG["retry_attempts"]):
            try:
                print(f"Navigating to: {page_url}")
                self.browser_engine.navigate_to(page_url)
                
                # Wait for page to fully load
                time.sleep(5)
                
                # Check for CAPTCHA
                if self._check_captcha():
                    print("⚠ CAPTCHA detected, rotating proxy...")
                    self._rotate_and_reinitialize()
                    continue
                
                break
            
            except Exception as e:
                print(f"⚠ Navigation attempt {attempt + 1} failed: {e}")
                if attempt == CONFIG["retry_attempts"] - 1:
                    self._rotate_and_reinitialize()
                    return False
                time.sleep(2 ** attempt)
        
        # Extract job cards
        page = self.browser_engine.get_page()
        job_ids = DataExtractor.extract_job_cards(page)
        
        if not job_ids:
            print("⚠ No jobs found on this page")
            return False
        
        # Scrape each job
        for idx, job_id in enumerate(job_ids, 1):
            print(f"\n[{self.total_jobs_scraped + 1}] Scraping job {idx}/{len(job_ids)}: {job_id}")
            success = self.scrape_job(job_id)
            if success:
                self.total_jobs_scraped += 1
        
        return True
    
    def scrape_job(self, job_id: str) -> bool:
        """Scrape a single job posting."""
        page = self.browser_engine.get_page()
        
        try:
            # Navigate directly to the job URL instead of clicking
            job_url = f"https://www.linkedin.com/jobs/view/{job_id}"
            
            try:
                page.goto(job_url, timeout=15000, wait_until="domcontentloaded")
                time.sleep(4)  # Wait for dynamic content
            except Exception as e:
                print(f"  ✗ Failed to navigate to job: {e}")
                return False
            
            # Check if we hit a login wall or error page
            page_content = page.content()
            if "authwall" in page_content.lower() or "sign in" in page.title().lower():
                print(f"  ⚠ Hit authentication wall")
                return False
            
            # Save HTML for debugging (first job only)
            if self.total_jobs_scraped == 0:
                try:
                    with open("output/debug_job_page.html", "w", encoding="utf-8") as f:
                        f.write(page_content)
                    print(f"  → Saved debug HTML to output/debug_job_page.html")
                except Exception:
                    pass
            
            # Extract job details
            job_data = DataExtractor.extract_job_details(page, job_id)
            
            # Save immediately
            self.data_exporter.save_job(job_data)
            
            print(f"  ✓ {job_data['job_title']} at {job_data['company']}")
            print(f"     Salary: {job_data['salary']} | Type: {job_data['job_type']}")
            return True
        
        except Exception as e:
            print(f"  ✗ Error scraping job {job_id}: {e}")
            return False
    
    def _check_captcha(self) -> bool:
        """Check if CAPTCHA is present."""
        page = self.browser_engine.get_page()
        for selector in SELECTORS["captcha"]:
            try:
                if page.query_selector(selector):
                    return True
            except Exception:
                continue
        return False
    
    def _rotate_and_reinitialize(self) -> None:
        """Rotate proxy and reinitialize browser."""
        if self.browser_engine:
            self.browser_engine.close()
        
        if self.proxy_manager:
            self.proxy_manager.rotate_proxy()
        
        self._initialize_browser()


def main():
    """Main execution function."""
    try:
        # Get user input
        url, num_pages, use_proxy = get_user_input()
        
        # Initialize proxy manager if needed
        proxy_manager = None
        if use_proxy:
            try:
                proxy_manager = ProxyManager(CONFIG["proxy_file"])
            except Exception as e:
                print(f"⚠ Failed to load proxies: {e}")
                print("Continuing without proxy...")
        
        # Create and run scraper
        scraper = ScraperController(url, num_pages, proxy_manager)
        scraper.run()
    
    except KeyboardInterrupt:
        print("\n\n⚠ Scraping interrupted by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")


if __name__ == "__main__":
    main()

"""
Base scraper class providing common functionality for all job site scrapers.
"""
import time
import random
import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)


class ScrapingError(Exception):
    """Custom exception for scraping errors."""
    pass


class BaseScraper(ABC):
    """
    Abstract base class for job site scrapers.
    Provides common functionality for HTTP requests, error handling, and data extraction.
    """
    
    def __init__(self, config: Dict[str, Any], max_pages: int = 5, fetch_details: bool = False):
        """
        Initialize the base scraper.
        
        Args:
            config: Site-specific configuration (URLs, selectors, etc.)
            max_pages: Maximum number of pages to scrape
            fetch_details: Whether to fetch detailed job information (slower)
        """
        self.config = config
        self.max_pages = max_pages
        self.fetch_details = fetch_details
        self.session = requests.Session()
        self.ua = UserAgent()
        self.jobs = []
        
        # Configure session
        self._setup_session()
        
    def _setup_session(self):
        """Configure the requests session with headers and settings."""
        self.session.headers.update({
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((requests.RequestException, requests.Timeout))
    )
    def _make_request(self, url: str, params: Optional[Dict] = None) -> requests.Response:
        """
        Make a HTTP request with retry logic and anti-blocking measures.
        
        Args:
            url: URL to fetch
            params: Optional query parameters
            
        Returns:
            Response object
            
        Raises:
            ScrapingError: If request fails after all retries
        """
        try:
            # Random delay between requests (0.5-2 seconds for better performance)
            time.sleep(random.uniform(0.5, 2))
            
            # Rotate User-Agent for each request
            self.session.headers['User-Agent'] = self.ua.random
            
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Check for common blocking indicators
            if self._is_blocked(response):
                raise ScrapingError(f"Request blocked by {urlparse(url).netloc}")
                
            return response
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                logger.warning(f"Rate limited by {urlparse(url).netloc}. Waiting longer...")
                time.sleep(random.uniform(10, 20))
                raise
            else:
                raise ScrapingError(f"HTTP error {e.response.status_code}: {e}")
        except requests.exceptions.RequestException as e:
            raise ScrapingError(f"Request failed: {e}")
            
    def _is_blocked(self, response: requests.Response) -> bool:
        """
        Check if the response indicates that we've been blocked.
        
        Args:
            response: HTTP response to check
            
        Returns:
            True if blocked, False otherwise
        """
        # Check for common blocking indicators
        blocked_indicators = [
            'captcha',
            'blocked',
            'access denied',
            'forbidden',
            'security check',
            'please enable javascript',
            'cloudflare'
        ]
        
        content_lower = response.text.lower()
        return any(indicator in content_lower for indicator in blocked_indicators)
        
    def _parse_html(self, html_content: str) -> BeautifulSoup:
        """
        Parse HTML content with BeautifulSoup.
        
        Args:
            html_content: Raw HTML string
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html_content, 'lxml')
        
    def _extract_text(self, element, selector: str, default: str = "") -> str:
        """
        Extract text from an element using CSS selector.
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
            default: Default value if element not found
            
        Returns:
            Extracted text or default value
        """
        try:
            found_element = element.select_one(selector)
            if found_element:
                return found_element.get_text(strip=True)
            return default
        except Exception as e:
            logger.warning(f"Error extracting text with selector '{selector}': {e}")
            return default
            
    def _extract_attribute(self, element, selector: str, attribute: str, default: str = "") -> str:
        """
        Extract attribute value from an element using CSS selector.
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
            attribute: Attribute name to extract
            default: Default value if element not found
            
        Returns:
            Extracted attribute value or default value
        """
        try:
            found_element = element.select_one(selector)
            if found_element:
                return found_element.get(attribute, default)
            return default
        except Exception as e:
            logger.warning(f"Error extracting attribute '{attribute}' with selector '{selector}': {e}")
            return default
            
    def _build_absolute_url(self, base_url: str, relative_url: str) -> str:
        """
        Build absolute URL from base and relative URLs.
        
        Args:
            base_url: Base URL
            relative_url: Relative URL
            
        Returns:
            Absolute URL
        """
        return urljoin(base_url, relative_url)
        
    @abstractmethod
    def extract_jobs_from_page(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        Extract job listings from a single page.
        
        Args:
            soup: BeautifulSoup object of the page
            base_url: Base URL for building absolute links
            
        Returns:
            List of job dictionaries
        """
        pass
        
    @abstractmethod
    def get_job_details(self, job_url: str) -> Dict[str, str]:
        """
        Extract detailed information from a job posting page.
        
        Args:
            job_url: URL of the job posting
            
        Returns:
            Dictionary with detailed job information
        """
        pass
        
    @abstractmethod
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get URL for the next page of results.
        
        Args:
            soup: BeautifulSoup object of current page
            current_url: Current page URL
            
        Returns:
            URL of next page or None if no more pages
        """
        pass
        
    def scrape_jobs(self, start_url: str, max_results: int = 50) -> List[Dict[str, str]]:
        """
        Main scraping method to extract jobs from multiple pages.
        
        Args:
            start_url: Starting URL for scraping
            max_results: Maximum number of jobs to scrape
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        current_url = start_url
        page_count = 0
        
        logger.info(f"Starting to scrape jobs from {urlparse(start_url).netloc}")
        
        while current_url and page_count < self.max_pages and len(jobs) < max_results:
            try:
                logger.info(f"Scraping page {page_count + 1}: {current_url}")
                
                response = self._make_request(current_url)
                soup = self._parse_html(response.text)
                
                # Extract jobs from current page
                page_jobs = self.extract_jobs_from_page(soup, current_url)
                
                if not page_jobs:
                    logger.warning(f"No jobs found on page {page_count + 1}")
                    break
                    
                # Get detailed information for each job (optional)
                for job in page_jobs:
                    if len(jobs) >= max_results:
                        break
                        
                    try:
                        # Only fetch details if explicitly requested (slower)
                        if self.fetch_details and job.get('url'):
                            details = self.get_job_details(job['url'])
                            job.update(details)
                        jobs.append(job)
                        logger.debug(f"Scraped job: {job.get('title', 'Unknown')}")
                    except Exception as e:
                        logger.error(f"Error getting details for job {job.get('url', 'Unknown')}: {e}")
                        
                # Get next page URL
                current_url = self.get_next_page_url(soup, current_url)
                page_count += 1
                
            except ScrapingError as e:
                logger.error(f"Scraping error on page {page_count + 1}: {e}")
                break
            except Exception as e:
                logger.error(f"Unexpected error on page {page_count + 1}: {e}")
                break
                
        logger.info(f"Scraping completed. Found {len(jobs)} jobs across {page_count} pages")
        return jobs
        
    def get_site_name(self) -> str:
        """
        Get the name of the job site.
        
        Returns:
            Site name
        """
        return self.__class__.__name__.replace('Scraper', '').lower()
"""
Hellowork job scraper implementation.
"""
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse, parse_qs, urlencode
import re
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class HelloworkScraper(BaseScraper):
    """Scraper for Hellowork.com job listings."""
    
    def __init__(self, config: Dict, max_pages: int = 5, fetch_details: bool = False):
        super().__init__(config, max_pages, fetch_details)
        self.site_name = "hellowork"
        
    def extract_jobs_from_page(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        Extract job listings from a Hellowork search results page.
        
        Args:
            soup: BeautifulSoup object of the page
            base_url: Base URL for building absolute links
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        selectors = self.config['selectors']
        
        # Find job cards - try multiple selectors for robustness
        job_cards = soup.select(selectors['job_card'])
        
        if not job_cards:
            # Try alternative selectors
            job_cards = soup.select('.job-card, [data-testid="job-search-item"], .tw-bg-white.tw-border')
            
        logger.info(f"Found {len(job_cards)} job cards on page")
        
        for card in job_cards:
            try:
                job = self._extract_job_from_card(card, base_url)
                if job and job.get('title') and job.get('url'):
                    jobs.append(job)
                    logger.debug(f"Extracted job: {job['title']}")
            except Exception as e:
                logger.warning(f"Error extracting job from card: {e}")
                continue
                
        return jobs
        
    def _extract_job_from_card(self, card: BeautifulSoup, base_url: str) -> Dict[str, str]:
        """
        Extract job information from a single job card.
        
        Args:
            card: BeautifulSoup element representing a job card
            base_url: Base URL for building absolute links
            
        Returns:
            Dictionary with job information
        """
        selectors = self.config['selectors']
        
        # Extract title and link
        title_element = card.select_one(selectors['title'])
        title = ""
        url = ""
        
        if title_element:
            title = title_element.get_text(strip=True)
            # Try to get href from the title element or its parent
            if title_element.name == 'a':
                url = title_element.get('href', '')
            else:
                # Look for a link in the title element
                link_elem = title_element.find('a')
                if link_elem:
                    url = link_elem.get('href', '')
        
        # If no link found in title, try to find any link in the card
        if not url:
            link_elem = card.find('a')
            if link_elem:
                url = link_elem.get('href', '')
                
        # Make URL absolute
        if url:
            url = self._build_absolute_url(base_url, url)
            
        # Extract metadata from parent container (better than generic selectors)
        company = ""
        location = ""
        salary = ""
        contract_type = ""
        remote = "Non"
        
        # Look in the parent container for metadata
        parent = card.parent
        if parent:
            # Extract all meaningful text chunks
            text_elements = []
            for elem in parent.find_all(['span', 'div']):
                text = elem.get_text(strip=True)
                if (text and len(text) > 2 and len(text) < 100 and 
                    text != title and  # Not the title
                    not any(word in text.lower() for word in ['voir', 'candidat', 'emploi', 'offre', 'profil', 'message'])):
                    text_elements.append(text)
            
            # Analyze text elements to extract metadata
            for text in text_elements:
                text_lower = text.lower()
                
                # Detect company (often the first non-location text)
                if not company and not any(indicator in text_lower for indicator in ['€', 'cdi', 'cdd', 'toulouse', 'paris', 'lyon', 'télétravail']):
                    company = text
                
                # Detect location (contains city names or postal codes)
                elif any(city in text_lower for city in ['toulouse', 'paris', 'lyon', 'marseille', 'lille', 'bordeaux']) or \
                     any(dept in text for dept in [' - 31', ' - 75', ' - 69', ' - 13']):
                    if not location:
                        location = text
                        
                # Detect salary (contains € or salary keywords)
                elif '€' in text or any(word in text_lower for word in ['salaire', 'k€', 'brut']):
                    if not salary:
                        salary = text
                        
                # Detect contract type
                elif any(contract in text_lower for contract in ['cdi', 'cdd', 'stage', 'freelance']):
                    if not contract_type:
                        contract_type = text
                        
                # Detect remote work
                elif any(remote_word in text_lower for remote_word in ['télétravail', 'remote', 'distance']):
                    remote = "Oui"
        
        # Extract date (keep original method as fallback)
        date = self._extract_text(card, selectors.get('date', ''))
        
        # Extract description/summary if available
        description = self._extract_text(card, selectors.get('description', ''))
        
        job = {
            'site': self.site_name,
            'title': title,
            'company': company,
            'location': location,
            'date_publication': date,
            'url': url,
            'description': description,
            'salary': salary,
            'contract_type': contract_type,
            'remote': remote
        }
        
        return job
        
    def get_job_details(self, job_url: str) -> Dict[str, str]:
        """
        Extract detailed information from a Hellowork job posting page.
        
        Args:
            job_url: URL of the job posting
            
        Returns:
            Dictionary with detailed job information
        """
        details = {
            'description': '',
            'salary': '',
            'contract_type': '',
            'remote': ''
        }
        
        try:
            response = self._make_request(job_url)
            soup = self._parse_html(response.text)
            
            detail_selectors = self.config.get('job_detail_selectors', {})
            
            # Extract full description
            if detail_selectors.get('description'):
                desc_element = soup.select_one(detail_selectors['description'])
                if desc_element:
                    # Get all text content, preserving some structure
                    description_parts = []
                    for p in desc_element.find_all(['p', 'div', 'ul', 'li']):
                        text = p.get_text(strip=True)
                        if text and text not in description_parts:
                            description_parts.append(text)
                    details['description'] = ' '.join(description_parts)
                    
            # Extract salary information
            if detail_selectors.get('salary'):
                salary = self._extract_text(soup, detail_selectors['salary'])
                details['salary'] = self._clean_salary(salary)
                
            # Extract contract type
            if detail_selectors.get('contract_type'):
                contract_type = self._extract_text(soup, detail_selectors['contract_type'])
                details['contract_type'] = contract_type
                
            # Check for remote work indicators
            remote_indicators = [
                'télétravail',
                'remote',
                'à distance',
                'home office',
                'travail à domicile'
            ]
            
            page_text = soup.get_text().lower()
            details['remote'] = 'Oui' if any(indicator in page_text for indicator in remote_indicators) else 'Non'
            
        except Exception as e:
            logger.error(f"Error getting details for job {job_url}: {e}")
            
        return details
        
    def _clean_salary(self, salary_text: str) -> str:
        """
        Clean and standardize salary information.
        
        Args:
            salary_text: Raw salary text
            
        Returns:
            Cleaned salary string
        """
        if not salary_text:
            return ""
            
        # Remove extra whitespace
        salary_text = re.sub(r'\s+', ' ', salary_text.strip())
        
        # Common salary patterns
        patterns = [
            r'(\d+(?:\s?\d+)*)\s*€',
            r'(\d+(?:\s?\d+)*)\s*euros?',
            r'(\d+(?:\s?\d+)*)\s*k€',
            r'(\d+(?:\s?\d+)*)\s*k\b',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, salary_text, re.IGNORECASE)
            if match:
                return salary_text
                
        return salary_text
        
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get URL for the next page of Hellowork search results.
        
        Args:
            soup: BeautifulSoup object of current page
            current_url: Current page URL
            
        Returns:
            URL of next page or None if no more pages
        """
        selectors = self.config['selectors']
        
        # Try to find next page link
        next_link = soup.select_one(selectors['next_page'])
        
        if next_link:
            next_url = next_link.get('href')
            if next_url:
                return self._build_absolute_url(current_url, next_url)
                
        # If no direct next link found, try to increment page parameter
        pagination_config = self.config.get('pagination', {})
        if pagination_config.get('type') == 'url_param':
            return self._increment_page_param(current_url, pagination_config.get('param', 'p'))
            
        return None
        
    def _increment_page_param(self, url: str, page_param: str) -> Optional[str]:
        """
        Increment page parameter in URL.
        
        Args:
            url: Current URL
            page_param: Name of the page parameter
            
        Returns:
            URL with incremented page parameter or None
        """
        try:
            from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
            
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            # Get current page number (default to 1 if not present)
            current_page = int(query_params.get(page_param, ['1'])[0])
            next_page = current_page + 1
            
            # Update page parameter
            query_params[page_param] = [str(next_page)]
            
            # Reconstruct URL
            new_query = urlencode(query_params, doseq=True)
            new_parsed = parsed._replace(query=new_query)
            
            return urlunparse(new_parsed)
            
        except Exception as e:
            logger.error(f"Error incrementing page parameter: {e}")
            return None
            
    def build_search_url(self, filters: Dict) -> str:
        """
        Build search URL for Hellowork based on filters.
        
        Args:
            filters: Search filters dictionary
            
        Returns:
            Constructed search URL
        """
        base_url = self.config['search_url']
        
        params = {}
        
        # Keywords
        if filters.get('keywords'):
            if isinstance(filters['keywords'], list):
                keywords = ' OR '.join(filters['keywords'])
            else:
                keywords = str(filters['keywords'])
            params['k'] = keywords
            
        # Location
        if filters.get('location'):
            params['l'] = filters['location']
            
        # Contract type
        if filters.get('contract_type'):
            params['c'] = filters['contract_type']
            
        # Build URL with parameters
        if params:
            query_string = urlencode(params)
            return f"{base_url}?{query_string}"
        else:
            return base_url
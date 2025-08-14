"""
Indeed job scraper implementation.
"""
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse
import re
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class IndeedScraper(BaseScraper):
    """Scraper for Indeed.fr job listings."""
    
    def __init__(self, config: Dict, max_pages: int = 5):
        super().__init__(config, max_pages)
        self.site_name = "indeed"
        
    def extract_jobs_from_page(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        Extract job listings from an Indeed search results page.
        
        Args:
            soup: BeautifulSoup object of the page
            base_url: Base URL for building absolute links
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        selectors = self.config['selectors']
        
        # Find job cards - Indeed uses data-jk attribute
        job_cards = soup.select(selectors['job_card'])
        
        if not job_cards:
            # Try alternative selectors for Indeed
            job_cards = soup.select('[data-jk], .job_seen_beacon, .slider_container .slider_item')
            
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
        Extract job information from a single Indeed job card.
        
        Args:
            card: BeautifulSoup element representing a job card
            base_url: Base URL for building absolute links
            
        Returns:
            Dictionary with job information
        """
        selectors = self.config['selectors']
        
        # Extract title and link - Indeed has specific structure
        title = ""
        url = ""
        
        # Try multiple selectors for title
        title_selectors = [
            selectors['title'],
            'h2 a span[title]',
            '.jobTitle a span',
            '[data-testid="job-title"] a',
            'h2 span[title]'
        ]
        
        title_element = None
        for selector in title_selectors:
            title_element = card.select_one(selector)
            if title_element:
                break
                
        if title_element:
            # For Indeed, title might be in span with title attribute
            if title_element.get('title'):
                title = title_element['title']
            else:
                title = title_element.get_text(strip=True)
                
            # Find the link - might be parent or sibling
            link_elem = title_element
            while link_elem and link_elem.name != 'a':
                link_elem = link_elem.find_parent('a') or title_element.find('a')
                if not link_elem:
                    break
                    
            if link_elem and link_elem.name == 'a':
                url = link_elem.get('href', '')
        
        # If no title/link found, try to find any link in the card
        if not url:
            link_elem = card.find('a')
            if link_elem:
                url = link_elem.get('href', '')
                if not title:
                    title_span = link_elem.find('span', {'title': True})
                    if title_span:
                        title = title_span['title']
                        
        # Make URL absolute
        if url:
            url = self._build_absolute_url(base_url, url)
            
        # Extract company - Indeed has specific company name structure
        company = ""
        company_selectors = [
            selectors['company'],
            '.companyName a',
            '.companyName span',
            '[data-testid="company-name"]'
        ]
        
        for selector in company_selectors:
            company_elem = card.select_one(selector)
            if company_elem:
                company = company_elem.get_text(strip=True)
                break
        
        # Extract location
        location = self._extract_text(card, selectors['location'])
        
        # Extract date - Indeed shows relative dates
        date = self._extract_text(card, selectors['date'])
        date = self._normalize_date(date)
        
        # Extract description/summary
        description = self._extract_text(card, selectors.get('description', ''))
        
        # Try to extract salary from card if present
        salary = ""
        salary_selectors = ['.salary-snippet', '.estimated-salary', '[data-testid="job-salary"]']
        for selector in salary_selectors:
            salary_elem = card.select_one(selector)
            if salary_elem:
                salary = salary_elem.get_text(strip=True)
                break
        
        job = {
            'site': self.site_name,
            'title': title,
            'company': company,
            'location': location,
            'date_publication': date,
            'url': url,
            'description': description,
            'salary': salary,
            'contract_type': '',
            'remote': ''
        }
        
        return job
        
    def _normalize_date(self, date_text: str) -> str:
        """
        Normalize Indeed's relative date format.
        
        Args:
            date_text: Raw date text from Indeed
            
        Returns:
            Normalized date string
        """
        if not date_text:
            return ""
            
        # Indeed uses relative dates like "il y a 3 jours"
        date_text = date_text.lower().strip()
        
        if 'aujourd\'hui' in date_text or 'today' in date_text:
            return 'Aujourd\'hui'
        elif 'hier' in date_text or 'yesterday' in date_text:
            return 'Hier'
        elif 'jour' in date_text:
            match = re.search(r'(\d+)\s*jour', date_text)
            if match:
                days = match.group(1)
                return f'Il y a {days} jour{"s" if int(days) > 1 else ""}'
        elif 'semaine' in date_text or 'week' in date_text:
            match = re.search(r'(\d+)\s*semaine', date_text)
            if match:
                weeks = match.group(1)
                return f'Il y a {weeks} semaine{"s" if int(weeks) > 1 else ""}'
                
        return date_text
        
    def get_job_details(self, job_url: str) -> Dict[str, str]:
        """
        Extract detailed information from an Indeed job posting page.
        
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
            
            # Extract full description from Indeed
            description_selectors = [
                detail_selectors.get('description', ''),
                '#jobDescriptionText',
                '.jobsearch-jobDescriptionText',
                '[data-testid="job-description"]'
            ]
            
            for selector in description_selectors:
                if selector:
                    desc_element = soup.select_one(selector)
                    if desc_element:
                        # Get all text content, preserving some structure
                        description_parts = []
                        for element in desc_element.find_all(['p', 'div', 'li', 'ul']):
                            text = element.get_text(strip=True)
                            if text and len(text) > 10:  # Filter out very short texts
                                description_parts.append(text)
                        
                        if description_parts:
                            details['description'] = ' '.join(description_parts)
                            break
                        else:
                            # Fallback to full element text
                            details['description'] = desc_element.get_text(strip=True)
                            break
                            
            # Extract salary information
            salary_selectors = [
                '.icl-u-xs-mr--xs',
                '.salary-snippet',
                '[data-testid="job-salary"]'
            ]
            
            for selector in salary_selectors:
                salary_elem = soup.select_one(selector)
                if salary_elem:
                    salary = salary_elem.get_text(strip=True)
                    details['salary'] = self._clean_salary(salary)
                    break
                    
            # Extract contract type and other job metadata
            metadata_selectors = [
                '.jobsearch-JobMetadataHeader-iconLabel',
                '.jobsearch-JobInfoHeader-subtitle',
                '[data-testid="job-type"]'
            ]
            
            contract_info = []
            for selector in metadata_selectors:
                for elem in soup.select(selector):
                    text = elem.get_text(strip=True)
                    if text:
                        contract_info.append(text)
                        
            if contract_info:
                details['contract_type'] = ', '.join(contract_info)
                
            # Check for remote work indicators
            remote_indicators = [
                'télétravail',
                'remote',
                'à distance',
                'home office',
                'travail à domicile',
                'distanciel'
            ]
            
            page_text = soup.get_text().lower()
            details['remote'] = 'Oui' if any(indicator in page_text for indicator in remote_indicators) else 'Non'
            
        except Exception as e:
            logger.error(f"Error getting details for job {job_url}: {e}")
            
        return details
        
    def _clean_salary(self, salary_text: str) -> str:
        """
        Clean and standardize salary information from Indeed.
        
        Args:
            salary_text: Raw salary text
            
        Returns:
            Cleaned salary string
        """
        if not salary_text:
            return ""
            
        # Remove extra whitespace
        salary_text = re.sub(r'\s+', ' ', salary_text.strip())
        
        # Indeed salary patterns
        patterns = [
            r'(\d+(?:\s?\d+)*)\s*€\s*(?:par|/)\s*(?:an|année|year)',
            r'(\d+(?:\s?\d+)*)\s*€\s*(?:par|/)\s*(?:mois|month)',
            r'(\d+(?:\s?\d+)*)\s*€\s*(?:par|/)\s*(?:heure|hour)',
            r'(\d+(?:\s?\d+)*)\s*€',
            r'(\d+(?:\s?\d+)*)\s*k€',
        ]
        
        for pattern in patterns:
            if re.search(pattern, salary_text, re.IGNORECASE):
                return salary_text
                
        return salary_text
        
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get URL for the next page of Indeed search results.
        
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
                
        # Indeed uses 'start' parameter for pagination (0, 10, 20, etc.)
        return self._increment_start_param(current_url)
        
    def _increment_start_param(self, url: str) -> Optional[str]:
        """
        Increment start parameter for Indeed pagination.
        
        Args:
            url: Current URL
            
        Returns:
            URL with incremented start parameter or None
        """
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            # Get current start value (default to 0)
            current_start = int(query_params.get('start', ['0'])[0])
            next_start = current_start + 10  # Indeed shows 10 results per page
            
            # Update start parameter
            query_params['start'] = [str(next_start)]
            
            # Reconstruct URL
            new_query = urlencode(query_params, doseq=True)
            new_parsed = parsed._replace(query=new_query)
            
            return urlunparse(new_parsed)
            
        except Exception as e:
            logger.error(f"Error incrementing start parameter: {e}")
            return None
            
    def build_search_url(self, filters: Dict) -> str:
        """
        Build search URL for Indeed based on filters.
        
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
                keywords = ' '.join(filters['keywords'])
            else:
                keywords = str(filters['keywords'])
            params['q'] = keywords
            
        # Location
        if filters.get('location'):
            params['l'] = filters['location']
            
        # Contract type - Indeed uses specific format
        if filters.get('contract_type'):
            contract_type = filters['contract_type']
            # Map contract types for Indeed
            contract_mapping = {
                'CDI': 'fulltime',
                'CDD': 'temporary',
                'Stage': 'internship',
                'Freelance': 'contract'
            }
            
            indeed_contract = contract_mapping.get(contract_type, contract_type)
            params['sc'] = f'0kf:jt({indeed_contract});'
            
        # Build URL with parameters
        if params:
            query_string = urlencode(params)
            return f"{base_url}?{query_string}"
        else:
            return base_url
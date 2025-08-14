"""
OptionCarriere job scraper implementation.
"""
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse
import re
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class OptioncarriereScraper(BaseScraper):
    """Scraper for OptionCarriere.com job listings."""
    
    def __init__(self, config: Dict, max_pages: int = 5, fetch_details: bool = False):
        super().__init__(config, max_pages, fetch_details)
        self.site_name = "optioncarriere"
        
    def extract_jobs_from_page(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        Extract job listings from an OptionCarriere search results page.
        
        Args:
            soup: BeautifulSoup object of the page
            base_url: Base URL for building absolute links
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        selectors = self.config['selectors']
        
        # Find job cards
        job_cards = soup.select(selectors['job_card'])
        
        if not job_cards:
            # Try alternative selectors for OptionCarriere
            job_cards = soup.select('.job-item, .job-card, .search-result, .listing-item')
            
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
        Extract job information from a single OptionCarriere job card.
        
        Args:
            card: BeautifulSoup element representing a job card
            base_url: Base URL for building absolute links
            
        Returns:
            Dictionary with job information
        """
        selectors = self.config['selectors']
        
        # Extract title and link
        title = ""
        url = ""
        
        # Try multiple selectors for title
        title_selectors = [
            selectors['title'],
            '.job-title a',
            'h3 a',
            '.title a',
            'h2 a'
        ]
        
        title_element = None
        for selector in title_selectors:
            title_element = card.select_one(selector)
            if title_element:
                break
                
        if title_element:
            title = title_element.get_text(strip=True)
            
            # Get URL from the title element
            if title_element.name == 'a':
                url = title_element.get('href', '')
            else:
                # Look for a link in the title element
                link_elem = title_element.find('a')
                if link_elem:
                    url = link_elem.get('href', '')
        
        # If no link found, try to find any link in the card
        if not url:
            link_elem = card.find('a')
            if link_elem:
                url = link_elem.get('href', '')
                if not title:
                    title = link_elem.get_text(strip=True)
                        
        # Make URL absolute
        if url:
            url = self._build_absolute_url(base_url, url)
            
        # Extract company
        company_selectors = [
            selectors['company'],
            '.company-name',
            '.employer',
            '.company'
        ]
        
        company = ""
        for selector in company_selectors:
            company_elem = card.select_one(selector)
            if company_elem:
                company = company_elem.get_text(strip=True)
                break
        
        # Extract location
        location_selectors = [
            selectors['location'],
            '.job-location',
            '.location'
        ]
        
        location = ""
        for selector in location_selectors:
            location_elem = card.select_one(selector)
            if location_elem:
                location = location_elem.get_text(strip=True)
                break
        
        # Extract date
        date_selectors = [
            selectors['date'],
            '.job-date',
            '.date',
            '.posted-date'
        ]
        
        date = ""
        for selector in date_selectors:
            date_elem = card.select_one(selector)
            if date_elem:
                date = date_elem.get_text(strip=True)
                date = self._normalize_date(date)
                break
        
        # Extract description/summary
        description_selectors = [
            selectors.get('description', ''),
            '.job-summary',
            '.description',
            '.snippet'
        ]
        
        description = ""
        for selector in description_selectors:
            if selector:
                desc_elem = card.select_one(selector)
                if desc_elem:
                    description = desc_elem.get_text(strip=True)
                    break
        
        # Try to extract salary from card if present
        salary = ""
        salary_selectors = ['.salary', '.salary-info', '.wage']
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
        Normalize OptionCarriere's date format.
        
        Args:
            date_text: Raw date text from OptionCarriere
            
        Returns:
            Normalized date string
        """
        if not date_text:
            return ""
            
        # OptionCarriere uses various date formats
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
        elif 'mois' in date_text or 'month' in date_text:
            match = re.search(r'(\d+)\s*mois', date_text)
            if match:
                months = match.group(1)
                return f'Il y a {months} mois'
                
        return date_text
        
    def get_job_details(self, job_url: str) -> Dict[str, str]:
        """
        Extract detailed information from an OptionCarriere job posting page.
        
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
            description_selectors = [
                detail_selectors.get('description', ''),
                '.job-description',
                '.full-description',
                '.description-content'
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
                detail_selectors.get('salary', ''),
                '.salary-info',
                '.salary',
                '.wage'
            ]
            
            for selector in salary_selectors:
                if selector:
                    salary_elem = soup.select_one(selector)
                    if salary_elem:
                        salary = salary_elem.get_text(strip=True)
                        details['salary'] = self._clean_salary(salary)
                        break
                        
            # Extract contract type - filter CDI as mentioned in notes
            contract_selectors = [
                detail_selectors.get('contract_type', ''),
                '.job-type',
                '.contract-type',
                '.employment-type'
            ]
            
            for selector in contract_selectors:
                if selector:
                    contract_elem = soup.select_one(selector)
                    if contract_elem:
                        contract_text = contract_elem.get_text(strip=True)
                        details['contract_type'] = contract_text
                        break
            
            # If no specific contract type found, look in description for CDI
            if not details['contract_type']:
                page_text = soup.get_text().lower()
                if 'cdi' in page_text:
                    details['contract_type'] = 'CDI'
                elif 'cdd' in page_text:
                    details['contract_type'] = 'CDD'
                        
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
        Clean and standardize salary information from OptionCarriere.
        
        Args:
            salary_text: Raw salary text
            
        Returns:
            Cleaned salary string
        """
        if not salary_text:
            return ""
            
        # Remove extra whitespace
        salary_text = re.sub(r'\s+', ' ', salary_text.strip())
        
        # OptionCarriere salary patterns
        patterns = [
            r'(\d+(?:\s?\d+)*)\s*€\s*(?:par|/)\s*(?:an|année|year)',
            r'(\d+(?:\s?\d+)*)\s*€\s*(?:par|/)\s*(?:mois|month)',
            r'(\d+(?:\s?\d+)*)\s*€',
            r'(\d+(?:\s?\d+)*)\s*k€',
        ]
        
        for pattern in patterns:
            if re.search(pattern, salary_text, re.IGNORECASE):
                return salary_text
                
        return salary_text
        
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get URL for the next page of OptionCarriere search results.
        
        Args:
            soup: BeautifulSoup object of current page
            current_url: Current page URL
            
        Returns:
            URL of next page or None if no more pages
        """
        selectors = self.config['selectors']
        
        # Try to find next page link
        next_selectors = [
            selectors['next_page'],
            '.pagination .next',
            '.pager-next',
            'a[aria-label="Next"]'
        ]
        
        for selector in next_selectors:
            next_link = soup.select_one(selector)
            if next_link:
                next_url = next_link.get('href')
                if next_url:
                    return self._build_absolute_url(current_url, next_url)
                    
        # OptionCarriere uses 'page' parameter for pagination
        return self._increment_page_param(current_url, 'page')
        
    def _increment_page_param(self, url: str, page_param: str) -> Optional[str]:
        """
        Increment page parameter for OptionCarriere pagination.
        
        Args:
            url: Current URL
            page_param: Name of the page parameter
            
        Returns:
            URL with incremented page parameter or None
        """
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            # Get current page number (default to 1)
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
        Build search URL for OptionCarriere based on filters.
        
        Args:
            filters: Search filters dictionary
            
        Returns:
            Constructed search URL
        """
        url_template = self.config.get('url_template', '')
        
        if url_template:
            # Prepare keywords slug
            keywords = filters.get('keywords', [])
            if isinstance(keywords, list):
                kw_slug = '-'.join(keywords).lower()
            else:
                kw_slug = str(keywords).lower()
                
            # Clean up slug (remove accents, special chars)
            kw_slug = re.sub(r'[àáâãäå]', 'a', kw_slug)
            kw_slug = re.sub(r'[èéêë]', 'e', kw_slug)
            kw_slug = re.sub(r'[ìíîï]', 'i', kw_slug)
            kw_slug = re.sub(r'[òóôõö]', 'o', kw_slug)
            kw_slug = re.sub(r'[ùúûü]', 'u', kw_slug)
            kw_slug = re.sub(r'[ç]', 'c', kw_slug)
            kw_slug = re.sub(r'[^a-z0-9\-]', '-', kw_slug)
            kw_slug = re.sub(r'-+', '-', kw_slug).strip('-')
            
            # Prepare location slug
            location = filters.get('location', '').lower()
            loc_slug = re.sub(r'[àáâãäå]', 'a', location)
            loc_slug = re.sub(r'[èéêë]', 'e', loc_slug)
            loc_slug = re.sub(r'[ìíîï]', 'i', loc_slug)
            loc_slug = re.sub(r'[òóôõö]', 'o', loc_slug)
            loc_slug = re.sub(r'[ùúûü]', 'u', loc_slug)
            loc_slug = re.sub(r'[ç]', 'c', loc_slug)
            loc_slug = re.sub(r'[^a-z0-9\-]', '-', loc_slug)
            loc_slug = re.sub(r'-+', '-', loc_slug).strip('-')
            
            # Build URL from template
            return url_template.format(
                kw_slug=kw_slug,
                loc_slug=loc_slug
            )
        else:
            # Fallback to base search URL
            return self.config.get('search_url', '')
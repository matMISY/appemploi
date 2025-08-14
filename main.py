#!/usr/bin/env python3
"""
Job Search Aggregator - Main Script
Scrapes job listings from multiple job sites and applies user-defined filters.
"""
import argparse
import logging
import sys
import os
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils import (
    setup_logging, load_config, export_to_csv, export_to_excel,
    print_summary, validate_config, get_export_path
)
from filters import JobFilter, HistoryManager
from scrapers.hellowork import HelloworkScraper
from scrapers.indeed import IndeedScraper
from scrapers.monster import MonsterScraper
from scrapers.optioncarriere import OptioncarriereScraper


class JobAggregator:
    """
    Main job aggregator class that orchestrates the scraping process.
    """
    
    def __init__(self, config_dir: str = "config"):
        """
        Initialize the job aggregator.
        
        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = config_dir
        self.sites_config = None
        self.filters_config = None
        self.job_filter = None
        self.history_manager = None
        
        # Scraper mapping
        self.scrapers = {
            'hellowork': HelloworkScraper,
            'indeed': IndeedScraper,
            'monster': MonsterScraper,
            'optioncarriere': OptioncarriereScraper
        }
        
    def load_configurations(self):
        """Load all configuration files."""
        try:
            # Load sites configuration
            sites_config_path = os.path.join(self.config_dir, 'sites.json')
            self.sites_config = load_config(sites_config_path)
            logging.info("Sites configuration loaded successfully")
            
            # Load filters configuration
            filters_config_path = os.path.join(self.config_dir, 'filters.json')
            self.filters_config = load_config(filters_config_path)
            logging.info("Filters configuration loaded successfully")
            
            # Validate configuration
            if not validate_config(self.filters_config):
                raise ValueError("Invalid configuration")
                
            # Initialize filter and history manager
            self.job_filter = JobFilter(self.filters_config)
            
            if self.filters_config['options'].get('track_seen_offers', False):
                history_file = self.filters_config['options'].get(
                    'history_file', 'data/seen_jobs.csv'
                )
                self.history_manager = HistoryManager(history_file)
                
        except Exception as e:
            logging.error(f"Error loading configurations: {e}")
            raise
            
    def build_search_url(self, site_name: str, site_config: Dict) -> str:
        """
        Build search URL for a specific site.
        
        Args:
            site_name: Name of the job site
            site_config: Site-specific configuration
            
        Returns:
            Constructed search URL
        """
        search_config = self.filters_config['search']
        
        # Use the site's URL template if available
        if 'url_template' in site_config:
            template = site_config['url_template']
            
            # Format keywords
            keywords = search_config.get('keywords', [])
            if isinstance(keywords, list):
                keywords_str = ' '.join(keywords)
            else:
                keywords_str = str(keywords)
                
            # For sites that need slugified keywords
            if '{kw_slug}' in template or '{keywords_slug}' in template:
                import re
                kw_slug = keywords_str.lower()
                # Remove accents and special chars
                kw_slug = re.sub(r'[àáâãäå]', 'a', kw_slug)
                kw_slug = re.sub(r'[èéêë]', 'e', kw_slug)
                kw_slug = re.sub(r'[ìíîï]', 'i', kw_slug)
                kw_slug = re.sub(r'[òóôõö]', 'o', kw_slug)
                kw_slug = re.sub(r'[ùúûü]', 'u', kw_slug)
                kw_slug = re.sub(r'[ç]', 'c', kw_slug)
                kw_slug = re.sub(r'[^a-z0-9\-]', '-', kw_slug)
                kw_slug = re.sub(r'-+', '-', kw_slug).strip('-')
                
                location = search_config.get('location', '').lower()
                loc_slug = re.sub(r'[àáâãäå]', 'a', location)
                loc_slug = re.sub(r'[èéêë]', 'e', loc_slug)
                loc_slug = re.sub(r'[ìíîï]', 'i', loc_slug)
                loc_slug = re.sub(r'[òóôõö]', 'o', loc_slug)
                loc_slug = re.sub(r'[ùúûü]', 'u', loc_slug)
                loc_slug = re.sub(r'[ç]', 'c', loc_slug)
                loc_slug = re.sub(r'[^a-z0-9\-]', '-', loc_slug)
                loc_slug = re.sub(r'-+', '-', loc_slug).strip('-')
                
                url = template.format(
                    kw=keywords_str.replace(' ', '+'),
                    kw_slug=kw_slug,
                    keywords_slug=kw_slug,
                    loc=search_config.get('location', ''),
                    loc_slug=loc_slug,
                    location_slug=loc_slug,
                    page=''
                )
            else:
                # Regular template replacement
                url = template.format(
                    kw=keywords_str.replace(' ', '+'),
                    loc=search_config.get('location', ''),
                    page=''
                )
                
            return url
        else:
            # Fallback to scraper's build_search_url method
            if site_name in self.scrapers:
                scraper_class = self.scrapers[site_name]
                scraper = scraper_class(site_config)
                return scraper.build_search_url(search_config)
                
        return site_config.get('search_url', '')
        
    def scrape_site(self, site_name: str, site_config: Dict) -> List[Dict[str, str]]:
        """
        Scrape jobs from a single site.
        
        Args:
            site_name: Name of the job site
            site_config: Site-specific configuration
            
        Returns:
            List of scraped jobs
        """
        if site_name not in self.scrapers:
            logging.warning(f"No scraper available for site: {site_name}")
            return []
            
        try:
            # Get scraper configuration
            scraper_config = self.sites_config.get(site_name, {})
            site_filters = self.filters_config['sites'].get(site_name, {})
            
            # Initialize scraper
            max_pages = site_filters.get('max_pages', 5)
            fetch_details = site_filters.get('fetch_details', False)  # Disabled by default for speed
            scraper = self.scrapers[site_name](scraper_config, max_pages, fetch_details)
            
            # Build search URL
            search_url = self.build_search_url(site_name, scraper_config)
            logging.info(f"Starting scrape of {site_name}: {search_url}")
            
            # Get max results
            max_results = self.filters_config['filters'].get('max_results_per_site', 50)
            
            # Scrape jobs
            jobs = scraper.scrape_jobs(search_url, max_results)
            
            logging.info(f"Successfully scraped {len(jobs)} jobs from {site_name}")
            return jobs
            
        except Exception as e:
            logging.error(f"Error scraping {site_name}: {e}")
            return []
            
    def scrape_all_sites(self, parallel: bool = True) -> Dict[str, List[Dict[str, str]]]:
        """
        Scrape jobs from all enabled sites.
        
        Args:
            parallel: Whether to scrape sites in parallel
            
        Returns:
            Dictionary with site names as keys and job lists as values
        """
        results = {}
        sites_config = self.filters_config['sites']
        
        # Get enabled sites
        enabled_sites = [
            site for site, config in sites_config.items()
            if config.get('enabled', True) and site in self.scrapers
        ]
        
        if not enabled_sites:
            logging.warning("No sites enabled for scraping")
            return results
            
        logging.info(f"Scraping {len(enabled_sites)} sites: {enabled_sites}")
        
        if parallel and len(enabled_sites) > 1:
            # Parallel scraping
            with ThreadPoolExecutor(max_workers=3) as executor:
                future_to_site = {
                    executor.submit(self.scrape_site, site, sites_config[site]): site
                    for site in enabled_sites
                }
                
                for future in as_completed(future_to_site):
                    site = future_to_site[future]
                    try:
                        jobs = future.result()
                        results[site] = jobs
                    except Exception as e:
                        logging.error(f"Error in parallel scraping of {site}: {e}")
                        results[site] = []
        else:
            # Sequential scraping
            for site in enabled_sites:
                site_config = sites_config[site]
                jobs = self.scrape_site(site, site_config)
                results[site] = jobs
                
        return results
        
    def process_jobs(self, raw_results: Dict[str, List[Dict[str, str]]]) -> List[Dict[str, str]]:
        """
        Process and filter all scraped jobs.
        
        Args:
            raw_results: Raw scraping results
            
        Returns:
            List of processed and filtered jobs
        """
        # Combine all jobs
        all_jobs = []
        for site, jobs in raw_results.items():
            all_jobs.extend(jobs)
            
        logging.info(f"Total jobs before filtering: {len(all_jobs)}")
        
        # Apply filters
        filtered_jobs = self.job_filter.filter_jobs(all_jobs)
        
        # Apply history filtering if enabled
        if self.history_manager:
            filtered_jobs = self.history_manager.filter_new_jobs(filtered_jobs)
            
        logging.info(f"Total jobs after filtering: {len(filtered_jobs)}")
        return filtered_jobs
        
    def process_jobs_with_debug(self, raw_results: Dict[str, List[Dict[str, str]]]) -> tuple:
        """
        Process and filter all scraped jobs with debug information.
        
        Args:
            raw_results: Raw scraping results
            
        Returns:
            Tuple of (filtered_jobs, debug_info)
        """
        # Combine all jobs with site information
        all_jobs = []
        for site, jobs in raw_results.items():
            for job in jobs:
                job['source_site'] = site
                all_jobs.append(job)
                
        logging.info(f"Total jobs before filtering: {len(all_jobs)}")
        
        # Apply filters with debug tracking
        filtered_jobs, debug_info = self.job_filter.filter_jobs_with_debug(all_jobs)
        
        # Apply history filtering if enabled
        if self.history_manager:
            filtered_jobs = self.history_manager.filter_new_jobs(filtered_jobs)
            
        logging.info(f"Total jobs after filtering: {len(filtered_jobs)}")
        return filtered_jobs, debug_info
        
    def export_debug_results(self, debug_info: List[Dict]) -> None:
        """
        Export debug results showing all jobs and filtering reasons.
        
        Args:
            debug_info: List of jobs with filtering information
        """
        import pandas as pd
        from datetime import datetime
        
        if not debug_info:
            logging.warning("No debug information to export")
            return
            
        # Create DataFrame
        df = pd.DataFrame(debug_info)
        
        # Reorder columns for better readability
        columns = ['status', 'title', 'company', 'location', 'site', 'filter_reason', 'url', 'description']
        df = df.reindex(columns=[col for col in columns if col in df.columns])
        
        # Export to CSV
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        debug_path = f"data/debug_filters_{timestamp}.csv"
        
        try:
            df.to_csv(debug_path, index=False, encoding='utf-8')
            print(f"Debug results exported to: {debug_path}")
            
            # Print summary
            status_counts = df['status'].value_counts()
            print("\n=== FILTER DEBUG SUMMARY ===")
            for status, count in status_counts.items():
                print(f"{status.upper()}: {count} jobs")
                
            if 'FILTERED_OUT' in status_counts:
                print("\n=== TOP FILTER REASONS ===")
                filtered_df = df[df['status'] == 'FILTERED_OUT']
                reason_counts = filtered_df['filter_reason'].value_counts().head(5)
                for reason, count in reason_counts.items():
                    print(f"  {reason}: {count} jobs")
                    
        except Exception as e:
            logging.error(f"Error exporting debug results: {e}")
        
    def export_results(self, jobs: List[Dict[str, str]]) -> None:
        """
        Export results to configured formats.
        
        Args:
            jobs: List of jobs to export
        """
        if not jobs:
            logging.warning("No jobs to export")
            return
            
        export_config = self.filters_config['export']
        
        # Export to CSV
        if export_config.get('format', 'csv').lower() in ['csv', 'both']:
            csv_path = get_export_path(export_config, 'csv')
            if export_to_csv(jobs, csv_path):
                print(f"Jobs exported to CSV: {csv_path}")
                
        # Export to Excel
        if export_config.get('include_excel', False) or \
           export_config.get('format', 'csv').lower() in ['excel', 'both']:
            excel_path = get_export_path(export_config, 'xlsx')
            if export_to_excel(jobs, excel_path):
                print(f"Jobs exported to Excel: {excel_path}")
                
    def run(self, parallel: bool = True, debug_filters: bool = False) -> None:
        """
        Run the complete job aggregation process.
        
        Args:
            parallel: Whether to scrape sites in parallel
            debug_filters: Whether to export debug information about filtering
        """
        try:
            # Load configurations
            self.load_configurations()
            
            # Scrape all sites
            raw_results = self.scrape_all_sites(parallel)
            
            # Process and filter jobs
            if debug_filters:
                processed_jobs, debug_info = self.process_jobs_with_debug(raw_results)
            else:
                processed_jobs = self.process_jobs(raw_results)
                debug_info = None
            
            # Get filter statistics
            total_raw_jobs = sum(len(jobs) for jobs in raw_results.values())
            filter_stats = {
                'original_count': total_raw_jobs,
                'filtered_count': len(processed_jobs),
                'removed_count': total_raw_jobs - len(processed_jobs),
                'removal_percentage': ((total_raw_jobs - len(processed_jobs)) / total_raw_jobs * 100) if total_raw_jobs > 0 else 0
            }
            
            # Print summary
            print_summary(raw_results, filter_stats)
            
            # Export results
            if debug_filters and debug_info:
                self.export_debug_results(debug_info)
            else:
                self.export_results(processed_jobs)
            
        except KeyboardInterrupt:
            logging.info("Process interrupted by user")
        except Exception as e:
            logging.error(f"Error in main process: {e}")
            raise


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Job Search Aggregator - Scrape and filter job listings from multiple sites"
    )
    
    parser.add_argument(
        '--config-dir',
        default='config',
        help='Directory containing configuration files (default: config)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--log-file',
        help='Log file path (optional)'
    )
    
    parser.add_argument(
        '--sequential',
        action='store_true',
        help='Scrape sites sequentially instead of in parallel'
    )
    
    parser.add_argument(
        '--debug-filters',
        action='store_true',
        help='Export all results with filtering reasons for debugging'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose, args.log_file)
    
    # Create and run aggregator
    try:
        aggregator = JobAggregator(args.config_dir)
        aggregator.run(parallel=not args.sequential, debug_filters=args.debug_filters)
        
    except KeyboardInterrupt:
        print("\nProcess interrupted by user.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
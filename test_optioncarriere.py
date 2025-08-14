#!/usr/bin/env python3
"""
Test OptionCarriere specifically.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.optioncarriere import OptioncarriereScraper
from utils import load_config
import json

def test_optioncarriere():
    """Test OptionCarriere scraper specifically."""
    print("🔍 Testing OptionCarriere specifically...")
    
    # Load configs
    sites_config = load_config('config/sites.json')
    filters_config = load_config('config/filters.json')
    
    optioncarriere_config = sites_config['optioncarriere']
    
    print(f"Site config: {json.dumps(optioncarriere_config, indent=2)}")
    
    # Get search parameters
    search_config = filters_config['search']
    keywords = ' '.join(search_config['keywords']) if isinstance(search_config['keywords'], list) else search_config['keywords']
    location = search_config['location']
    
    print(f"Search terms: '{keywords}' in '{location}'")
    
    # Test URL building
    url_template = optioncarriere_config.get('url_template', '')
    print(f"URL template: {url_template}")
    
    # Try different URL formats
    test_urls = [
        f"https://www.optioncarriere.com/emploi-{keywords.replace(' ', '-')}.html",
        f"https://www.optioncarriere.com/emploi-{keywords.replace(' ', '-')}/{location}",
        f"https://www.optioncarriere.com/emploi/{keywords.replace(' ', '+')}?l={location}",
        "https://www.optioncarriere.com/emploi-responsable-technique.html",
        "https://www.optioncarriere.com/emploi-développeur.html"  # We know this works
    ]
    
    for i, test_url in enumerate(test_urls):
        print(f"\n--- Test {i+1}: {test_url} ---")
        
        try:
            # Create scraper
            scraper = OptioncarriereScraper(optioncarriere_config, max_pages=1)
            
            # Try to scrape
            jobs = scraper.scrape_jobs(test_url)
            
            print(f"✅ Found {len(jobs)} jobs")
            
            if jobs:
                for j, job in enumerate(jobs[:3]):
                    print(f"  {j+1}. {job.get('title', 'No title')} - {job.get('company', 'No company')}")
                break  # Stop at first working URL
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    return len(jobs) if 'jobs' in locals() else 0

if __name__ == "__main__":
    test_optioncarriere()
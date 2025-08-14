#!/usr/bin/env python3
"""
Test script for multi-site scraping.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import JobAggregator
import json

def test_multisite_scraping():
    """Test scraping with multiple sites enabled."""
    print("🚀 Testing multi-site scraping...")
    
    # Load current config
    with open('config/sites.json', 'r', encoding='utf-8') as f:
        sites_config = json.load(f)
    
    # Show current status
    print("\n📊 Sites Status:")
    for site_name, site_config in sites_config.items():
        status = "✅ ENABLED" if site_config.get('enabled', False) else "❌ DISABLED"
        note = f" ({site_config.get('_note', '')})" if site_config.get('_note') else ""
        print(f"  {site_name}: {status}{note}")
    
    print(f"\n🔍 Running scraper with all enabled sites...")
    
    # Initialize and run aggregator
    aggregator = JobAggregator('config')
    aggregator.load_configurations()
    
    # Get enabled sites from config
    enabled_sites = [
        site for site, config in aggregator.filters_config['sites'].items()
        if config.get('enabled', True) and site in aggregator.scrapers
    ]
    print(f"\nEnabled sites: {enabled_sites}")
    
    # Test scraping
    raw_results = aggregator.scrape_all_sites(parallel=True)
    
    print(f"\n📈 Raw Results:")
    total_raw = 0
    for site, jobs in raw_results.items():
        count = len(jobs)
        total_raw += count
        print(f"  {site}: {count} jobs")
    
    print(f"  TOTAL: {total_raw} jobs")
    
    # Test filtering
    filtered_results = aggregator.process_jobs(raw_results)
    filtered_count = len(filtered_results)
    
    print(f"\n🎯 Filtered Results:")
    print(f"  Raw jobs: {total_raw}")
    print(f"  Filtered jobs: {filtered_count}")
    print(f"  Reduction: {100 - (filtered_count/total_raw*100):.1f}%")
    
    # Show sample results
    if filtered_results:
        print(f"\n💼 Sample Jobs:")
        for i, job in enumerate(filtered_results[:5]):
            print(f"  {i+1}. {job['title']} - {job['company']} ({job['site']})")
        
        if len(filtered_results) > 5:
            print(f"  ... and {len(filtered_results) - 5} more")
    
    return len(raw_results), total_raw, filtered_count

if __name__ == "__main__":
    test_multisite_scraping()
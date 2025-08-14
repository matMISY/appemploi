#!/usr/bin/env python3
"""
Debug HTML content from job sites to understand structure.
"""
import requests
from fake_useragent import UserAgent
from bs4 import BeautifulSoup
import json

def analyze_site_content(site_name, url, keywords="développeur", location="Toulouse"):
    """Analyze HTML content from a job site."""
    print(f"\n🔍 Analyzing {site_name}")
    print(f"URL: {url}")
    
    ua = UserAgent()
    headers = {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        print(f"Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Failed with status {response.status_code}")
            return
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Save full HTML for analysis
        filename = f"debug_{site_name.lower()}_content.html"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(response.text)
        print(f"💾 Saved full HTML to {filename}")
        
        # Analyze content
        print(f"📄 Content length: {len(response.text)} chars")
        
        # Check for common job-related elements
        job_indicators = [
            "emploi", "job", "offre", "poste", "candidat", "cv", "recrutement",
            "salaire", "entreprise", "company", "position", "career"
        ]
        
        content_lower = response.text.lower()
        found_indicators = [word for word in job_indicators if word in content_lower]
        print(f"📊 Job indicators found: {found_indicators}")
        
        # Look for job listings
        potential_selectors = [
            # Generic job cards
            '[data-testid*="job"]', '[data-cy*="job"]', '.job', '.emploi',
            # Cards and listings
            '.card', '.listing', '.result', '.item',
            # Articles and sections
            'article', 'section[class*="job"]', 'div[class*="job"]',
            # Specific patterns
            '[class*="offer"]', '[class*="position"]', '[id*="job"]'
        ]
        
        print("\n🎯 Potential job containers:")
        for selector in potential_selectors:
            elements = soup.select(selector)
            if elements:
                print(f"  {selector}: {len(elements)} elements")
                
                # Show first few for analysis
                for i, elem in enumerate(elements[:3]):
                    if elem.get_text(strip=True):
                        text_preview = elem.get_text(strip=True)[:100]
                        print(f"    [{i+1}] {text_preview}...")
        
        # Check title and page structure
        title = soup.find('title')
        if title:
            print(f"\n📝 Page title: {title.get_text()}")
            
        # Look for pagination
        pagination_selectors = [
            '.pagination', '.pager', '[aria-label*="page"]', 
            '.next', '.suivant', '[class*="page"]'
        ]
        
        print("\n📄 Pagination elements:")
        for selector in pagination_selectors:
            elements = soup.select(selector)
            if elements:
                print(f"  {selector}: {len(elements)} elements")
        
        # Check for blocking indicators
        blocking_indicators = [
            "blocked", "forbidden", "access denied", "robot", "bot",
            "captcha", "verification", "security check"
        ]
        
        blocking_found = [word for word in blocking_indicators if word in content_lower]
        if blocking_found:
            print(f"⚠️  Blocking indicators: {blocking_found}")
            
    except Exception as e:
        print(f"❌ Error analyzing {site_name}: {e}")

def test_specific_search_urls():
    """Test specific search URLs for each site."""
    
    search_configs = {
        "hellowork": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=d%C3%A9veloppeur&l=Toulouse",
        "monster": "https://www.monster.fr/emploi/recherche?q=développeur&where=Toulouse",
        "optioncarriere": "https://www.optioncarriere.com/emploi-développeur.html"
    }
    
    for site_name, url in search_configs.items():
        analyze_site_content(site_name, url)
        print("\n" + "="*80)

if __name__ == "__main__":
    test_specific_search_urls()
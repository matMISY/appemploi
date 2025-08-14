#!/usr/bin/env python3
"""
Fix and update CSS selectors for job sites.
"""
import requests
import gzip
import json
from fake_useragent import UserAgent
from bs4 import BeautifulSoup
from urllib.parse import quote

def fetch_site_content(url, decompress=True):
    """Fetch and properly decode site content."""
    ua = UserAgent()
    headers = {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0'
    }
    
    response = requests.get(url, headers=headers, timeout=15)
    
    if response.status_code != 200:
        print(f"❌ Failed to fetch {url}: {response.status_code}")
        return None
    
    # Handle gzip content
    content = response.text
    if decompress and 'gzip' in response.headers.get('content-encoding', ''):
        try:
            content = gzip.decompress(response.content).decode('utf-8')
        except:
            content = response.text
    
    return content

def analyze_hellowork():
    """Analyze HelloWork structure."""
    print("🔍 Analyzing HelloWork...")
    
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=développeur&l=Toulouse"
    content = fetch_site_content(url)
    
    if not content:
        return None
        
    soup = BeautifulSoup(content, 'html.parser')
    
    print(f"Content length: {len(content)} chars")
    
    # Save readable HTML
    with open('debug_hellowork_readable.html', 'w', encoding='utf-8') as f:
        f.write(soup.prettify())
    
    # Look for job cards with various selectors
    potential_selectors = [
        'article', 'div[data-testid*="job"]', 'div[data-cy*="job"]',
        '.job-card', '.job-item', '.offer', '.position',
        'header', 'section', 'li', '[class*="job"]', '[id*="job"]',
        'div[class*="card"]', 'div[class*="item"]', 'div[class*="result"]'
    ]
    
    job_containers = []
    
    for selector in potential_selectors:
        elements = soup.select(selector)
        if elements:
            # Filter elements that likely contain job info
            job_elements = []
            for elem in elements:
                text = elem.get_text(strip=True).lower()
                # Look for job-related keywords
                if any(word in text for word in ['développeur', 'ingénieur', 'entreprise', 'cdi', 'salaire', 'contrat']):
                    job_elements.append(elem)
            
            if job_elements:
                job_containers.append({
                    'selector': selector,
                    'count': len(job_elements),
                    'sample_text': job_elements[0].get_text(strip=True)[:100] + "..."
                })
    
    print("\n📊 Found potential job containers:")
    for container in job_containers:
        print(f"  {container['selector']}: {container['count']} elements")
        print(f"    Sample: {container['sample_text']}")
    
    return job_containers

def analyze_monster():
    """Analyze Monster structure."""
    print("\n🔍 Analyzing Monster...")
    
    # Try different Monster URLs
    urls = [
        "https://www.monster.fr/emploi/recherche?q=développeur&where=Toulouse",
        "https://www.monster.fr/emploi/",
        "https://www.monster.fr/"
    ]
    
    for url in urls:
        print(f"\nTrying: {url}")
        content = fetch_site_content(url)
        
        if not content:
            continue
            
        soup = BeautifulSoup(content, 'html.parser')
        print(f"Content length: {len(content)} chars")
        
        # Check if this looks like a real job search page
        title = soup.find('title')
        if title:
            print(f"Title: {title.get_text()}")
        
        # Look for job indicators
        job_keywords = ['emploi', 'job', 'offre', 'poste', 'candidat', 'cv']
        content_lower = content.lower()
        found = [word for word in job_keywords if word in content_lower]
        print(f"Job keywords found: {found}")
        
        # Look for potential job containers
        selectors = ['article', '.job', '.card', '.result', '.listing', '[data-testid*="job"]']
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                print(f"  {selector}: {len(elements)} elements")
                if elements and len(elements) > 0:
                    sample = elements[0].get_text(strip=True)[:100]
                    print(f"    Sample: {sample}...")
        
        # If content is too short, it might be a redirect
        if len(content) < 10000:
            print("⚠️  Content too short, possibly a redirect or error page")
            
            # Look for redirect indicators
            meta_refresh = soup.find('meta', attrs={'http-equiv': 'refresh'})
            if meta_refresh:
                print(f"Meta refresh found: {meta_refresh.get('content')}")
                
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and ('location.href' in script.string or 'window.location' in script.string):
                    print("JavaScript redirect detected")
                    break

def analyze_optioncarriere():
    """Analyze OptionCarriere structure (we know this works)."""
    print("\n🔍 Analyzing OptionCarriere...")
    
    url = "https://www.optioncarriere.com/emploi-développeur.html"
    content = fetch_site_content(url)
    
    if not content:
        return None
        
    soup = BeautifulSoup(content, 'html.parser')
    
    # We know this site works, let's extract the correct selectors
    job_elements = soup.select('.job')
    print(f"Found {len(job_elements)} job cards using '.job' selector")
    
    if job_elements:
        job = job_elements[0]
        print("\nAnalyzing first job card structure:")
        
        # Find title
        title_selectors = ['h2 a', 'h3 a', '.title a', 'a[href*="emploi"]']
        for selector in title_selectors:
            title = job.select_one(selector)
            if title:
                print(f"  Title selector '{selector}': {title.get_text(strip=True)}")
                break
        
        # Find company
        company_selectors = ['.company', '.employer', '.company-name', 'span']
        for selector in company_selectors:
            company = job.select_one(selector)
            if company and 'entreprise' not in company.get_text().lower():
                text = company.get_text(strip=True)
                if len(text) < 50 and text:  # Likely company name
                    print(f"  Company selector '{selector}': {text}")
                    break
        
        # Find location
        location_selectors = ['.location', '.lieu', 'span', 'div']
        for selector in location_selectors:
            elements = job.select(selector)
            for elem in elements:
                text = elem.get_text(strip=True)
                # Look for location patterns (city names, postal codes)
                if any(city in text.lower() for city in ['paris', 'lyon', 'toulouse', 'lille', 'marseille']) or \
                   any(char.isdigit() for char in text[:5]):  # Postal code pattern
                    print(f"  Location selector '{selector}': {text}")
                    break

def update_sites_config():
    """Update sites.json with better selectors."""
    
    # Analyze sites first
    hellowork_containers = analyze_hellowork()
    analyze_monster()
    analyze_optioncarriere()
    
    # Load current config
    with open('config/sites.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # Update OptionCarriere (we know this works)
    config['optioncarriere']['enabled'] = True
    config['optioncarriere']['selectors']['job_list'] = '.job'
    config['optioncarriere']['selectors']['job_card'] = '.job'
    config['optioncarriere']['selectors']['title'] = 'h2 a, h3 a'
    config['optioncarriere']['selectors']['company'] = '.company, .employer'
    config['optioncarriere']['selectors']['location'] = 'span:contains("Paris"), span:contains("Lyon"), span:contains("Toulouse")'
    
    # For Monster - disable for now due to blocking
    config['monster']['enabled'] = False
    config['monster']['_note'] = "Disabled - returns empty/redirect pages"
    
    # For Indeed - disable due to 403
    config['indeed']['enabled'] = False  
    config['indeed']['_note'] = "Disabled - 403 Forbidden error"
    
    # Update HelloWork if we found good selectors
    if hellowork_containers:
        best_container = max(hellowork_containers, key=lambda x: x['count'])
        if best_container['count'] > 5:  # Only update if we found several elements
            config['hellowork']['selectors']['job_list'] = best_container['selector']
            config['hellowork']['selectors']['job_card'] = best_container['selector']
            print(f"\n✅ Updated HelloWork selector to: {best_container['selector']}")
    
    # Save updated config
    with open('config/sites.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Updated config/sites.json")
    
    # Show summary
    enabled_sites = [name for name, site in config.items() if site.get('enabled', False)]
    disabled_sites = [name for name, site in config.items() if not site.get('enabled', False)]
    
    print(f"\n📊 Sites Status:")
    print(f"✅ Enabled: {', '.join(enabled_sites)}")
    print(f"❌ Disabled: {', '.join(disabled_sites)}")

if __name__ == "__main__":
    update_sites_config()
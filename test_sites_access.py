#!/usr/bin/env python3
"""
Test script to diagnose access issues with job sites.
"""
import requests
import time
from fake_useragent import UserAgent
from urllib.parse import quote

def test_site_access(site_name, url, keywords="développeur", location="Paris"):
    """Test basic access to a job site."""
    print(f"\n🧪 Testing {site_name}")
    print(f"URL: {url}")
    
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
    
    try:
        # Test 1: Basic homepage access
        print("  📡 Testing homepage access...")
        response = requests.get(url, headers=headers, timeout=10)
        print(f"  ✅ Status: {response.status_code}")
        
        if response.status_code == 403:
            print("  ⚠️  403 Forbidden - Site may be blocking requests")
            return False
        elif response.status_code != 200:
            print(f"  ❌ Non-200 status code: {response.status_code}")
            return False
            
        # Test 2: Search functionality
        print("  🔍 Testing search functionality...")
        search_urls = get_search_urls(site_name, keywords, location)
        
        for search_url in search_urls:
            print(f"     Testing: {search_url}")
            time.sleep(2)  # Be respectful
            
            search_response = requests.get(search_url, headers=headers, timeout=10)
            print(f"     Status: {search_response.status_code}")
            
            if search_response.status_code == 200:
                content_length = len(search_response.text)
                print(f"     Content length: {content_length} chars")
                
                # Basic content check
                if "emploi" in search_response.text.lower() or "job" in search_response.text.lower():
                    print("     ✅ Content seems valid (contains job-related terms)")
                    return True
                else:
                    print("     ⚠️  Content may not be job-related")
            else:
                print(f"     ❌ Search failed with status {search_response.status_code}")
                
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Request error: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Unexpected error: {e}")
        return False
        
    return False

def get_search_urls(site_name, keywords, location):
    """Generate search URLs for different sites."""
    kw_encoded = quote(keywords)
    loc_encoded = quote(location)
    
    urls = []
    
    if site_name.lower() == "hellowork":
        urls.append(f"https://www.hellowork.com/fr-fr/emploi/recherche.html?k={kw_encoded}&l={loc_encoded}&st=date&c=CDI&ray=20&d=w")
        
    elif site_name.lower() == "indeed":
        urls.append(f"https://fr.indeed.com/jobs?q={kw_encoded}&l={loc_encoded}&sort=date&fromage=7")
        
    elif site_name.lower() == "monster":
        urls.append(f"https://www.monster.fr/emploi/recherche?q={kw_encoded}&where={loc_encoded}")
        urls.append(f"https://www.monster.fr/emploi")
        
    elif site_name.lower() == "optioncarriere":
        urls.append(f"https://www.optioncarriere.com/emploi-{keywords.replace(' ', '-')}.html")
        urls.append(f"https://www.optioncarriere.com/emploi")
        
    return urls

def main():
    """Test all major job sites."""
    print("🚀 Testing access to job sites...")
    print("="*50)
    
    sites = [
        ("HelloWork", "https://www.hellowork.com"),
        ("Indeed", "https://fr.indeed.com"),
        ("Monster", "https://www.monster.fr"),
        ("OptionCarriere", "https://www.optioncarriere.com")
    ]
    
    results = {}
    
    for site_name, base_url in sites:
        try:
            results[site_name] = test_site_access(site_name, base_url)
            time.sleep(3)  # Be respectful between sites
        except KeyboardInterrupt:
            print("\n⏹️  Test interrupted by user")
            break
        except Exception as e:
            print(f"\n❌ Error testing {site_name}: {e}")
            results[site_name] = False
    
    # Summary
    print("\n" + "="*50)
    print("📊 SUMMARY")
    print("="*50)
    
    working_sites = []
    failing_sites = []
    
    for site, status in results.items():
        if status:
            working_sites.append(site)
            print(f"✅ {site}: WORKING")
        else:
            failing_sites.append(site)
            print(f"❌ {site}: FAILING")
    
    print(f"\n📈 Working sites: {len(working_sites)}/{len(results)}")
    print(f"📉 Failing sites: {len(failing_sites)}/{len(results)}")
    
    if failing_sites:
        print(f"\n🔧 Sites needing attention: {', '.join(failing_sites)}")
        print("\nPossible solutions:")
        print("- Update User-Agent strings")
        print("- Add more realistic headers")
        print("- Implement session management")
        print("- Add proxy rotation")
        print("- Use browser automation (Playwright/Selenium)")

if __name__ == "__main__":
    main()
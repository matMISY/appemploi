#!/usr/bin/env python3
"""
Script de debug pour analyser la structure HTML de Hellowork
"""
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

def debug_hellowork():
    """Debug la structure HTML de Hellowork."""
    
    # URL de test avec les mêmes paramètres
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
    # Headers comme dans le scraper
    ua = UserAgent()
    headers = {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    print(f"Fetching: {url}")
    response = requests.get(url, headers=headers, timeout=30)
    
    if response.status_code != 200:
        print(f"Error: Status {response.status_code}")
        return
        
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Test des sélecteurs actuels
    current_cards = soup.select('.tw-flex.tw-flex-col')
    print(f"Cards trouvées avec sélecteur actuel: {len(current_cards)}")
    
    # Analyser les premières cards
    for i, card in enumerate(current_cards[:3]):
        print(f"\n=== CARD {i+1} ===")
        
        # Chercher des liens
        links = card.find_all('a')
        print(f"Links trouvés dans la card: {len(links)}")
        
        for j, link in enumerate(links[:3]):
            href = link.get('href', 'NO_HREF')
            text = link.get_text(strip=True)
            print(f"  Link {j+1}: {text[:50]}... -> {href[:80]}...")
            
        # Chercher des titres potentiels
        print("\nTextes potentiels de titre:")
        for tag in ['h1', 'h2', 'h3', 'a', 'span', 'div']:
            elements = card.find_all(tag)
            for elem in elements[:2]:
                text = elem.get_text(strip=True)
                if len(text) > 10 and len(text) < 100:
                    print(f"  {tag}: {text}")
                    
    # Tester d'autres sélecteurs potentiels
    print(f"\n=== TEST AUTRES SELECTEURS ===")
    
    test_selectors = [
        'article',
        '.tw-bg-white',
        '[data-testid]',
        '.job-card',
        'a[href*="/emplois/"]',
        'a[href*="/fr-fr/emplois/"]',
    ]
    
    for selector in test_selectors:
        elements = soup.select(selector)
        print(f"{selector}: {len(elements)} éléments")

if __name__ == "__main__":
    debug_hellowork()
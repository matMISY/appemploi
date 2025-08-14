#!/usr/bin/env python3
"""
Test avec exactement les mêmes paramètres que le scraper
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.hellowork import HelloworkScraper
from utils import load_config

def test_exact_scraper():
    """Test avec le scraper exact."""
    
    print("=== TEST AVEC LE SCRAPER EXACT ===")
    
    # Charger la config exacte
    sites_config = load_config('config/sites.json')
    hellowork_config = sites_config['hellowork']
    
    print(f"Config: {hellowork_config['selectors']}")
    
    # Créer le scraper
    scraper = HelloworkScraper(hellowork_config, max_pages=1)
    
    # URL de test
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
    print(f"Testing URL: {url}")
    
    try:
        # Faire une requête comme le scraper
        response = scraper._make_request(url)
        print(f"Status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type')}")
        print(f"Content-Length: {len(response.text)}")
        
        # Parser comme le scraper
        soup = scraper._parse_html(response.text)
        
        # Test avec les sélecteurs de config
        selectors = hellowork_config['selectors']
        
        print(f"\n=== TEST AVEC LES SÉLECTEURS DE CONFIG ===")
        for key, selector in selectors.items():
            elements = soup.select(selector)
            print(f"{key:15} ({selector:30}): {len(elements):3} éléments")
            
        # Test spécifique job_card
        job_cards = soup.select(selectors['job_card'])
        print(f"\nJob cards trouvées: {len(job_cards)}")
        
        if job_cards:
            print("Analyse des premières cards:")
            for i, card in enumerate(job_cards[:3]):
                print(f"  Card {i+1}:")
                
                # Test extraction comme le scraper
                try:
                    job = scraper._extract_job_from_card(card, url)
                    print(f"    Title: {job.get('title', 'VIDE')}")
                    print(f"    URL: {job.get('url', 'VIDE')}")
                    print(f"    Company: {job.get('company', 'VIDE')}")
                except Exception as e:
                    print(f"    Erreur extraction: {e}")
                    
        # Vérifier si le HTML contient du JavaScript ou des patterns suspects
        html_content = response.text
        js_indicators = [
            '<script',
            'javascript:',
            'document.createElement',
            'innerHTML',
            'Vue.js',
            'React',
            'Angular',
            'window.location'
        ]
        
        print(f"\n=== ANALYSE DU CONTENU HTML ===")
        print(f"Taille totale: {len(html_content)} chars")
        for indicator in js_indicators:
            count = html_content.count(indicator)
            if count > 0:
                print(f"  {indicator}: {count} occurrences")
                
        # Chercher des patterns de jobs dans le HTML brut
        job_patterns = [
            '/emplois/',
            'emploi',
            'job',
            'offre',
            'poste',
            'CDI',
            'Toulouse',
            'responsable',
            'méthodes'
        ]
        
        print(f"\n=== PATTERNS D'EMPLOIS DANS LE HTML ===")
        for pattern in job_patterns:
            count = html_content.lower().count(pattern.lower())
            print(f"  '{pattern}': {count} occurrences")
            
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_exact_scraper()
#!/usr/bin/env python3
"""
Test des meilleurs sélecteurs trouvés
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.hellowork import HelloworkScraper
from utils import load_config

def test_better_selectors():
    """Test les meilleurs sélecteurs identifiés."""
    
    # Charger la config
    sites_config = load_config('config/sites.json')
    hellowork_config = sites_config['hellowork']
    
    # Créer le scraper
    scraper = HelloworkScraper(hellowork_config, max_pages=1)
    
    # URL de test
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
    try:
        response = scraper._make_request(url)
        soup = scraper._parse_html(response.text)
        
        # Tester différents sélecteurs plus spécifiques
        selectors_to_test = [
            # Sélecteurs basés sur les containers trouvés
            'header',  # Tous les headers
            'div.tw-flex.tw-flex-col',  # Le pattern div existant 
            'div.tw-flex.tw-flex-col:has(a[href*="/emplois/"])',  # Seulement ceux avec liens emplois
            'header:has(a[href*="/emplois/"])',  # Seulement headers avec liens emplois
            
            # Sélecteurs alternatifs
            'a[href*="/emplois/"]',  # Directement les liens (puis remonter au parent)
        ]
        
        print(f"=== TEST DES SÉLECTEURS AMÉLIORÉS ===")
        
        for selector in selectors_to_test:
            try:
                elements = soup.select(selector)
                
                # Compter combien ont vraiment des liens d'emplois
                valid_count = 0
                for elem in elements:
                    if elem.find('a', href=lambda x: x and '/emplois/' in x):
                        valid_count += 1
                
                print(f"{selector:50} : {len(elements):3} éléments ({valid_count:2} valides)")
                
            except Exception as e:
                print(f"{selector:50} : ERREUR - {str(e)[:50]}...")
                
        # Test du meilleur sélecteur : headers avec liens emplois
        print(f"\n=== TEST SPÉCIFIQUE DU SÉLECTEUR HEADER ===")
        
        headers = soup.select('header')
        job_headers = []
        
        for header in headers:
            job_link = header.find('a', href=lambda x: x and '/emplois/' in x)
            if job_link:
                job_headers.append(header)
                
        print(f"Headers totaux: {len(headers)}")
        print(f"Headers avec emplois: {len(job_headers)}")
        
        # Tester l'extraction avec ces headers
        print(f"\n=== TEST D'EXTRACTION AVEC LES HEADERS ===")
        
        jobs_extracted = []
        for i, header in enumerate(job_headers[:5]):  # Test sur les 5 premiers
            
            # Trouver le lien principal
            job_link = header.find('a', href=lambda x: x and '/emplois/' in x)
            if job_link:
                title = job_link.get_text(strip=True)
                url = job_link.get('href')
                
                # Chercher l'entreprise dans le header ou son parent
                company = ""
                # Remonter au parent du header pour chercher plus d'infos
                parent = header.parent
                if parent:
                    # Chercher des spans/divs qui ne sont pas le titre
                    for elem in parent.find_all(['span', 'div']):
                        text = elem.get_text(strip=True)
                        if (text and len(text) > 2 and len(text) < 80 and 
                            text != title and
                            not any(word in text.lower() for word in ['voir', 'candidat', 'emploi', 'offre', 'profil'])):
                            if not company:  # Prendre le premier
                                company = text
                                break
                
                job = {
                    'title': title,
                    'url': url,
                    'company': company,
                }
                jobs_extracted.append(job)
                
                print(f"  {i+1}. {title}")
                print(f"     Company: {company}")
                print(f"     URL: {url}")
                
        print(f"\nTotal jobs extraits: {len(jobs_extracted)}")
        
        # Comparaison avec l'ancien sélecteur
        print(f"\n=== COMPARAISON ANCIEN VS NOUVEAU ===")
        old_selector = '.tw-flex.tw-flex-col'
        old_elements = soup.select(old_selector)
        
        print(f"Ancien sélecteur: {len(old_elements)} éléments (dont beaucoup d'UI)")
        print(f"Nouveau sélecteur: {len(job_headers)} éléments (tous valides)")
        print(f"Amélioration: {len(old_elements) - len(job_headers)} éléments parasites supprimés")
        
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_better_selectors()
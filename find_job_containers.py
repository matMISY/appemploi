#!/usr/bin/env python3
"""
Script pour trouver les bons containers des jobs
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.hellowork import HelloworkScraper
from utils import load_config
from bs4 import BeautifulSoup

def find_job_containers():
    """Trouve les bons containers des jobs."""
    
    # Charger la config exacte
    sites_config = load_config('config/sites.json')
    hellowork_config = sites_config['hellowork']
    
    # Créer le scraper
    scraper = HelloworkScraper(hellowork_config, max_pages=1)
    
    # URL de test
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
    try:
        response = scraper._make_request(url)
        soup = scraper._parse_html(response.text)
        
        # Trouver tous les liens d'emplois
        job_links = soup.select("a[href*='/fr-fr/emplois/']")
        print(f"=== LIENS D'EMPLOIS TROUVÉS: {len(job_links)} ===")
        
        # Analyser le container parent de chaque lien
        containers = set()
        container_info = []
        
        for i, link in enumerate(job_links):
            title = link.get_text(strip=True)
            href = link.get('href')
            
            print(f"\n{i+1}. {title}")
            print(f"   URL: {href}")
            
            # Remonter pour trouver le container principal
            current = link
            level = 0
            while current.parent and level < 10:
                parent = current.parent
                parent_classes = parent.get('class', [])
                parent_tag = parent.name
                
                # Critères pour identifier un container de job
                is_container = (
                    len(parent_classes) > 0 and
                    any('tw-' in cls for cls in parent_classes) and
                    parent.find('a', href=lambda x: x and '/emplois/' in x) and
                    len(parent.get_text(strip=True)) > 50  # Assez de contenu
                )
                
                if is_container:
                    container_classes = ' '.join(parent_classes)
                    containers.add(container_classes)
                    
                    # Extraire le contenu du container
                    container_text = parent.get_text(strip=True)[:200]
                    
                    container_info.append({
                        'classes': container_classes,
                        'tag': parent_tag,
                        'level': level,
                        'text': container_text,
                        'link_title': title
                    })
                    
                    print(f"   Container (niveau {level}): {parent_tag}.{container_classes}")
                    print(f"   Contenu: {container_text[:100]}...")
                    break
                    
                current = parent
                level += 1
                
        # Analyser les patterns de containers
        print(f"\n=== CONTAINERS UNIQUES TROUVÉS: {len(containers)} ===")
        for container in sorted(containers):
            count = len([info for info in container_info if info['classes'] == container])
            print(f"{count:2}x {container}")
            
        # Trouver le pattern le plus commun
        if container_info:
            from collections import Counter
            class_counter = Counter(info['classes'] for info in container_info)
            most_common = class_counter.most_common(1)[0]
            
            print(f"\n=== PATTERN LE PLUS COMMUN ===")
            print(f"Classes: {most_common[0]}")
            print(f"Occurrences: {most_common[1]}")
            
            # Tester ce sélecteur
            selector_parts = most_common[0].split()
            css_selector = '.' + '.'.join(selector_parts)
            
            print(f"Sélecteur CSS suggéré: {css_selector}")
            
            # Test du sélecteur
            test_elements = soup.select(css_selector)
            print(f"Éléments trouvés avec ce sélecteur: {len(test_elements)}")
            
            # Vérifier que chaque élément contient bien un lien emploi
            valid_containers = 0
            for elem in test_elements:
                if elem.find('a', href=lambda x: x and '/emplois/' in x):
                    valid_containers += 1
                    
            print(f"Containers valides (avec lien emploi): {valid_containers}")
            
            # Montrer un exemple d'extraction
            if test_elements:
                print(f"\n=== EXEMPLE D'EXTRACTION ===")
                example_container = test_elements[0]
                
                # Chercher le lien emploi
                job_link = example_container.find('a', href=lambda x: x and '/emplois/' in x)
                if job_link:
                    print(f"Titre: {job_link.get_text(strip=True)}")
                    print(f"URL: {job_link.get('href')}")
                    
                # Chercher entreprise (souvent près du lien principal)
                possible_companies = []
                for span in example_container.find_all(['span', 'div']):
                    text = span.get_text(strip=True)
                    if (len(text) > 2 and len(text) < 50 and 
                        not any(x in text.lower() for x in ['emploi', 'offre', 'voir', 'candidat', 'profil']) and
                        span != job_link):
                        possible_companies.append(text)
                        
                print(f"Entreprises possibles: {possible_companies[:3]}")
                
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    find_job_containers()
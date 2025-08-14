#!/usr/bin/env python3
"""
Script de test rapide pour identifier les bons sélecteurs CSS pour Hellowork
"""
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
import time
import random

def test_hellowork_selectors():
    """Test les sélecteurs pour Hellowork."""
    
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
    
    print(f"Testing: {url}")
    
    # Petit délai pour éviter les blocages
    time.sleep(random.uniform(1, 2))
    
    response = requests.get(url, headers=headers, timeout=30)
    
    if response.status_code != 200:
        print(f"Error: Status {response.status_code}")
        return
        
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Test différents sélecteurs pour les job cards
    card_selectors = [
        '.tw-flex.tw-flex-col',  # Actuel (problématique)
        'article',
        '.job-card',
        '[data-testid]',
        'a[href*="/emplois/"]',  # Liens vers les emplois
        '.tw-bg-white',
        '.tw-border',
        '.tw-p-4',
        '.tw-mb-4',
        'div[class*="tw-"]',  # Divs avec classes Tailwind
    ]
    
    print("=== TEST SÉLECTEURS DE CARDS ===")
    for selector in card_selectors:
        elements = soup.select(selector)
        print(f"{selector:25} : {len(elements):3} éléments")
        
        # Pour le sélecteur actuel problématique, analyser les premiers éléments
        if selector == '.tw-flex.tw-flex-col' and elements:
            print("  Analyse des premiers éléments:")
            for i, elem in enumerate(elements[:5]):
                # Chercher des liens d'emplois dans cet élément
                job_links = elem.select('a[href*="/emplois/"]')
                text_content = elem.get_text(strip=True)[:100]
                print(f"    {i+1}. Links emplois: {len(job_links)}, Texte: {text_content}...")
    
    # Analyser les liens d'emplois directement
    print(f"\n=== ANALYSE DES LIENS D'EMPLOIS ===")
    job_links = soup.select('a[href*="/emplois/"]')
    print(f"Total liens d'emplois trouvés: {len(job_links)}")
    
    # Analyser les premiers liens
    for i, link in enumerate(job_links[:5]):
        href = link.get('href')
        title = link.get_text(strip=True)
        parent_classes = []
        
        # Remonter dans les parents pour trouver le container principal
        parent = link.parent
        level = 0
        while parent and level < 5:
            if parent.get('class'):
                parent_classes.append(f"Level {level}: {' '.join(parent.get('class'))}")
            parent = parent.parent
            level += 1
            
        print(f"\n{i+1}. {title}")
        print(f"   URL: {href}")
        print(f"   Parents:")
        for pc in parent_classes[:3]:
            print(f"     {pc}")
    
    # Tester des sélecteurs basés sur les liens d'emplois
    print(f"\n=== TEST SÉLECTEURS BASÉS SUR LES LIENS ===")
    
    # Essayer de trouver le container parent commun
    if job_links:
        link_selectors = [
            'a[href*="/emplois/"]',
            'a[href*="/emplois/"] ..',  # Parent direct
            'div:has(a[href*="/emplois/"])',  # Div contenant un lien emploi
        ]
        
        for selector in link_selectors:
            try:
                if '..' in selector:
                    # Pour les parents, on simule avec une approche différente
                    parents = set()
                    for link in job_links:
                        if link.parent:
                            parents.add(link.parent)
                    print(f"Parents directs des liens: {len(parents)} éléments uniques")
                else:
                    elements = soup.select(selector)
                    print(f"{selector:40} : {len(elements):3} éléments")
            except Exception as e:
                print(f"{selector:40} : Erreur - {e}")

if __name__ == "__main__":
    test_hellowork_selectors()
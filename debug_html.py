#!/usr/bin/env python3
"""
Script pour examiner le HTML brut de Hellowork
"""
import requests
from fake_useragent import UserAgent

def debug_html():
    """Examiner le HTML brut."""
    
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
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
        
    html = response.text
    
    # Chercher des patterns d'emplois
    patterns = [
        'emploi',
        'job',
        'offre',
        'tw-flex',
        'href="/fr-fr/emplois/',
        'class="',
        'data-testid',
        'article',
        'div class'
    ]
    
    print("Analyse du HTML:")
    for pattern in patterns:
        count = html.count(pattern)
        print(f"'{pattern}': {count} occurrences")
        
    # Extraire un échantillon autour des liens d'emplois
    if 'emplois/' in html:
        print(f"\n=== ÉCHANTILLON HTML AUTOUR DES EMPLOIS ===")
        start = html.find('/fr-fr/emplois/')
        if start > 0:
            sample = html[max(0, start-200):start+300]
            print(sample)
    else:
        # Si pas d'emplois, regarder le début du body
        body_start = html.find('<body')
        if body_start > 0:
            print(f"\n=== DÉBUT DU BODY (premiers 1000 chars) ===")
            print(html[body_start:body_start+1000])
        else:
            print(f"\n=== DÉBUT HTML (premiers 1000 chars) ===")  
            print(html[:1000])

if __name__ == "__main__":
    debug_html()
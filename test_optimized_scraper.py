#!/usr/bin/env python3
"""
Script de test rapide pour valider les corrections du scraper
"""
import sys
import os
import time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.hellowork import HelloworkScraper
from utils import load_config

def test_optimized_scraper():
    """Test le scraper optimisé."""
    
    print("=== TEST DU SCRAPER OPTIMISÉ ===")
    
    # Charger la nouvelle config
    sites_config = load_config('config/sites.json')
    filters_config = load_config('config/filters.json')
    
    hellowork_config = sites_config['hellowork']
    hellowork_settings = filters_config['sites']['hellowork']
    
    print(f"Nouveaux sélecteurs:")
    print(f"  job_card: {hellowork_config['selectors']['job_card']}")
    print(f"Max pages: {hellowork_settings['max_pages']}")
    print(f"Max results: {filters_config['filters']['max_results_per_site']}")
    
    # Créer le scraper SANS fetch des détails (rapide)
    start_time = time.time()
    scraper = HelloworkScraper(hellowork_config, max_pages=1, fetch_details=False)
    
    # URL de test
    url = "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=responsable+méthodes+industrialisation&l=Toulouse&st=date&c=CDI&ray=20&d=w"
    
    print(f"\n=== TEST RAPIDE (sans détails) ===")
    print(f"URL: {url}")
    
    try:
        # Test avec limite basse pour rapidité
        jobs = scraper.scrape_jobs(url, max_results=10)
        
        elapsed_time = time.time() - start_time
        
        print(f"\n=== RÉSULTATS ===")
        print(f"Temps d'exécution: {elapsed_time:.1f} secondes")
        print(f"Jobs trouvés: {len(jobs)}")
        
        # Analyser la qualité des données
        print(f"\n=== ANALYSE QUALITÉ ===")
        
        jobs_with_title = sum(1 for job in jobs if job.get('title'))
        jobs_with_url = sum(1 for job in jobs if job.get('url'))
        jobs_with_company = sum(1 for job in jobs if job.get('company'))
        jobs_with_location = sum(1 for job in jobs if job.get('location'))
        jobs_with_salary = sum(1 for job in jobs if job.get('salary'))
        
        print(f"Jobs avec titre: {jobs_with_title}/{len(jobs)} ({jobs_with_title/len(jobs)*100:.0f}%)")
        print(f"Jobs avec URL: {jobs_with_url}/{len(jobs)} ({jobs_with_url/len(jobs)*100:.0f}%)")
        print(f"Jobs avec entreprise: {jobs_with_company}/{len(jobs)} ({jobs_with_company/len(jobs)*100 if jobs else 0:.0f}%)")
        print(f"Jobs avec localisation: {jobs_with_location}/{len(jobs)} ({jobs_with_location/len(jobs)*100 if jobs else 0:.0f}%)")
        print(f"Jobs avec salaire: {jobs_with_salary}/{len(jobs)} ({jobs_with_salary/len(jobs)*100 if jobs else 0:.0f}%)")
        
        # Montrer quelques exemples
        print(f"\n=== EXEMPLES D'EXTRACTION ===")
        for i, job in enumerate(jobs[:3]):
            print(f"\n{i+1}. {job.get('title', 'PAS DE TITRE')}")
            print(f"   Entreprise: {job.get('company', 'PAS D_ENTREPRISE')}")
            print(f"   Lieu: {job.get('location', 'PAS DE LIEU')}")
            print(f"   Salaire: {job.get('salary', 'PAS DE SALAIRE')}")
            print(f"   Type: {job.get('contract_type', 'PAS DE TYPE')}")
            print(f"   Remote: {job.get('remote', 'NON')}")
            print(f"   URL: {job.get('url', 'PAS D_URL')[:80]}...")
            
        # Test des doublons
        print(f"\n=== TEST DES DOUBLONS ===")
        titles = [job.get('title', '') for job in jobs]
        unique_titles = set(titles)
        
        print(f"Total jobs: {len(jobs)}")
        print(f"Titres uniques: {len(unique_titles)}")
        print(f"Doublons détectés: {len(jobs) - len(unique_titles)}")
        
        if len(jobs) != len(unique_titles):
            print("⚠️  Des doublons sont encore présents!")
            # Montrer les doublons
            from collections import Counter
            title_counts = Counter(titles)
            duplicates = [title for title, count in title_counts.items() if count > 1]
            for dup_title in duplicates[:3]:
                count = title_counts[dup_title]
                print(f"  '{dup_title}': {count} occurrences")
        else:
            print("✅ Aucun doublon détecté!")
            
        # Performance vs ancienne version
        print(f"\n=== COMPARAISON PERFORMANCE ===")
        print(f"⚡ Nouveau scraper: {elapsed_time:.1f}s pour {len(jobs)} jobs")
        print(f"📈 Ancienne version: ~120s+ pour ~39 jobs (avec doublons)")
        
        if elapsed_time < 30:
            improvement_factor = 120 / elapsed_time
            print(f"🚀 Amélioration: {improvement_factor:.1f}x plus rapide!")
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_optimized_scraper()
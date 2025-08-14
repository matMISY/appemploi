# Job Search Aggregator

Un outil d'agrégation et de filtrage d'offres d'emploi qui scrape automatiquement plusieurs sites d'emploi français et applique des filtres personnalisés.

## 🎯 Fonctionnalités

- **Scraping multi-sites** : Hellowork, Indeed, Monster France, OptionCarriere
- **Filtrage avancé** : Mots-clés inclus/exclus, localisation, type de contrat
- **Export flexible** : CSV et Excel
- **Gestion des doublons** : Détection automatique des offres similaires
- **Historique** : Suivi des offres déjà vues (optionnel)
- **Anti-blocage** : Rotation des User-Agents, délais aléatoires, gestion des erreurs
- **Configuration externe** : Paramétrage sans modification du code

## 🚀 Installation

### Prérequis
- Python 3.11+ (testé avec Python 3.10+)
- pip

### Installation des dépendances

```bash
pip install -r requirements.txt
```

## ⚙️ Configuration

### 1. Configuration des filtres (`config/filters.json`)

```json
{
  "search": {
    "keywords": ["chef de projet", "project manager"],
    "location": "Lyon",
    "contract_type": "CDI",
    "remote": false
  },
  "filters": {
    "include_keywords": [],
    "exclude_keywords": ["stage", "alternance", "junior"],
    "max_results_per_site": 20
  },
  "sites": {
    "hellowork": {"enabled": true, "max_pages": 2},
    "indeed": {"enabled": false, "max_pages": 2},
    "monster": {"enabled": false, "max_pages": 2},
    "optioncarriere": {"enabled": false, "max_pages": 1}
  },
  "export": {
    "format": "csv",
    "filename": "jobs_{date}",
    "include_excel": true,
    "output_dir": "data/"
  },
  "options": {
    "track_seen_offers": false,
    "remove_duplicates": true,
    "duplicate_fields": ["title", "url"],
    "verbose": false
  }
}
```

### 2. Configuration des sites (`config/sites.json`)

Ce fichier contient les sélecteurs CSS et URLs pour chaque site. Il est déjà configuré pour les 3 sites cibles et ne nécessite généralement pas de modification.

## 🎮 Utilisation

### Utilisation de base

```bash
python3 main.py
```

### Options avancées

```bash
# Mode verbeux avec log dans un fichier
python3 main.py --verbose --log-file logs/scraping.log

# Scraping séquentiel (au lieu de parallèle)
python3 main.py --sequential

# Utiliser un dossier de configuration différent
python3 main.py --config-dir /path/to/config
```

### Aide

```bash
python3 main.py --help
```

## 📊 Résultats

### Format de sortie

L'outil génère un fichier CSV avec les colonnes suivantes :

| Colonne | Description |
|---------|-------------|
| `site` | Site source (hellowork, indeed, monster) |
| `title` | Titre de l'offre |
| `company` | Nom de l'entreprise |
| `location` | Localisation |
| `date_publication` | Date de publication |
| `url` | Lien vers l'annonce complète |
| `salary` | Salaire (si disponible) |
| `contract_type` | Type de contrat |
| `remote` | Télétravail (Oui/Non) |
| `description` | Description complète |

### Exemple de sortie

```
===============================================================
JOB SCRAPING SUMMARY
===============================================================
[HELLOWORK] 12 offres trouvées
  • Chef de Projet Digital - Lyon
  • Project Manager IT - Villeurbanne  
  • Chef de Projet Agile - Lyon

[INDEED] 8 offres trouvées
  • Senior Project Manager - Lyon
  • Chef de Projet Web - Lyon
  • ... et 6 autres

[MONSTER] 5 offres trouvées

TOTAL: 25 offres d'emploi trouvées

FILTRAGE:
  - Offres initiales: 25
  - Offres après filtrage: 18
  - Offres supprimées: 7
  - Pourcentage supprimé: 28.0%
===============================================================

Jobs exported to CSV: data/jobs_20250814_183704.csv
Jobs exported to Excel: data/jobs_20250814_183704.xlsx
```

## 🔧 Configuration avancée

### Personnalisation des mots-clés

```json
{
  "search": {
    "keywords": ["développeur python", "python developer"],
    "location": "Paris"
  },
  "filters": {
    "include_keywords": ["django", "fastapi", "flask"],
    "exclude_keywords": ["php", "java", "stage"]
  }
}
```

### Activation du suivi d'historique

```json
{
  "options": {
    "track_seen_offers": true,
    "history_file": "data/seen_jobs.csv"
  }
}
```

### Export Excel

```json
{
  "export": {
    "format": "csv",
    "include_excel": true
  }
}
```

## 🛡️ Fonctionnalités anti-blocage

L'outil intègre plusieurs mécanismes pour éviter le blocage :

- **Rotation des User-Agents** : Change automatiquement d'agent utilisateur
- **Délais aléatoires** : 1-5 secondes entre les requêtes
- **Gestion des erreurs** : Retry automatique avec backoff exponentiel
- **Détection de blocage** : Identification des pages de captcha/blocage
- **Limitation** : Respect des limites de pages et d'offres

## 🔍 Résolution de problèmes

### Erreur : "No jobs found"

1. Vérifiez que les sites sont accessibles
2. Testez avec des mots-clés plus génériques
3. Activez le mode verbeux : `--verbose`
4. Vérifiez les logs pour identifier le problème

### Erreur : "Blocked by site"

1. Attendez quelques minutes avant de relancer
2. Utilisez le mode séquentiel : `--sequential`
3. Réduisez le nombre de pages : `max_pages: 2`

### Configuration invalide

```bash
python3 -c "from utils import validate_config, load_config; print(validate_config(load_config('config/filters.json')))"
```

## 📁 Structure du projet

```
appemploi/
├── config/
│   ├── sites.json          # Configuration des sites
│   └── filters.json        # Filtres et paramètres utilisateur
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py     # Classe de base
│   ├── hellowork.py        # Scraper Hellowork
│   ├── indeed.py           # Scraper Indeed
│   ├── monster.py          # Scraper Monster
│   └── optioncarriere.py   # Scraper OptionCarriere
├── data/                   # Dossier de sortie
├── main.py                 # Script principal
├── filters.py              # Système de filtrage
├── utils.py                # Fonctions utilitaires
├── requirements.txt        # Dépendances Python
└── README.md              # Cette documentation
```

## 🚦 Exemple complet d'utilisation

1. **Installation**
   ```bash
   git clone <repository>
   cd appemploi
   pip install -r requirements.txt
   ```

2. **Configuration**
   ```bash
   # Éditer les filtres selon vos besoins
   nano config/filters.json
   ```

3. **Exécution**
   ```bash
   python3 main.py --verbose
   ```

4. **Résultats**
   ```bash
   # Consulter les résultats
   ls data/
   head data/jobs_*.csv
   ```

## ⚡ Performances

- **Scraping parallèle** : Les 3 sites sont scrapés simultanément
- **Pagination intelligente** : Arrêt automatique quand plus de résultats
- **Cache des requêtes** : Évite les requêtes redondantes
- **Traitement par batch** : Optimisé pour traiter de gros volumes

## 🔒 Considérations légales

- Respecte les robots.txt des sites
- Limite le taux de requêtes
- Usage uniquement pour recherche d'emploi personnelle
- Vérifiez les CGU des sites cibles

## 🛠️ Extensibilité

### Ajouter un nouveau site

1. Créer un nouveau scraper dans `scrapers/`
2. Hériter de `BaseScraper`
3. Implémenter les méthodes abstraites
4. Ajouter la configuration dans `sites.json`
5. Ajouter le mapping dans `main.py`

### Ajouter des filtres

1. Modifier la classe `JobFilter` dans `filters.py`
2. Ajouter les nouveaux paramètres dans `filters.json`

## 📞 Support

Pour signaler un bug ou demander une fonctionnalité :

1. Vérifiez les logs avec `--verbose`
2. Testez avec la configuration par défaut
3. Fournissez les messages d'erreur complets

---

**Version** : 1.0.0  
**Python** : 3.11+  
**Licence** : Utilisation personnelle
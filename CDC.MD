# Cahier des charges techniques
## Outil d’agrégation et de filtrage d’offres d’emploi

---

## 1. Objectif
Développer un script Python capable de :
1. Scraper automatiquement plusieurs sites d’offres d’emploi.
2. Extraire les informations pertinentes (titre, entreprise, lieu, date, lien, description).
3. Filtrer les résultats selon des critères définis par l’utilisateur.
4. Produire un rapport quotidien sous forme de fichier CSV/Excel.

Le script doit être facilement extensible pour ajouter de nouvelles sources.

---

## 2. Périmètre initial
Le MVP doit couvrir **3 sites** prioritaires :
- **Hellowork**  
- **Indeed**  
- **Monster France**

Ces sites ont été choisis pour leur structure HTML relativement simple, l’existence d’URL filtrables et l’absence de blocage systématique.

---

## 3. Fonctionnalités attendues

### 3.1. Paramètres utilisateur
- **Critères de recherche globaux** :
  - Mots-clés (plusieurs possibles, séparés par “OU”).
  - Localisation (ville, région, pays).
  - Type de contrat (CDI, CDD, etc.).
  - Télétravail (oui/non/indifférent).
- **Filtres avancés** :
  - Mots-clés inclus (dans la description).
  - Mots-clés exclus (dans la description).
  - Fourchette salariale (si disponible).
- **Sites activés** (ex : activer/désactiver Indeed).
- **Nombre maximum d’offres à récupérer par site**.

### 3.2. Scraping
- **Entrée** : URL de recherche déjà filtrée pour chaque site (fournie dans un fichier de config JSON).
- **Étapes** :
  1. Récupérer la liste des offres depuis la page de résultats.
  2. Extraire pour chaque offre :
     - Titre
     - Nom de l’entreprise
     - Lieu
     - Date de publication
     - Lien vers l’annonce complète
  3. Charger la page d’annonce complète et extraire :
     - Description texte
     - Informations complémentaires (salaire, télétravail, type de contrat).
- **Gestion de la pagination** :
  - Suivre les liens “page suivante” ou incrémenter les paramètres `&p=2` / `&start=10` selon le site.
  - S’arrêter après X pages ou X offres (selon config).

### 3.3. Filtrage
- Appliquer les **filtres avancés** sur le contenu complet de l’annonce :
  - Inclusion : au moins un mot-clé présent.
  - Exclusion : aucun mot-clé exclu présent.
- Filtrer par localisation exacte si nécessaire.
- Supprimer les doublons (même titre + même entreprise + même ville).

### 3.4. Sortie
- Fichier CSV (UTF-8) avec colonnes :
  - `site`, `titre`, `entreprise`, `lieu`, `date_publication`, `lien`, `salaire`, `teletravail`, `description`
- Optionnel : fichier Excel.
- Affichage résumé en console :
[Hellowork] 12 offres trouvées, 5 après filtrage
[Indeed] 8 offres trouvées, 3 après filtrage
...

---

## 4. Architecture technique

### 4.1. Langage & librairies
- Python 3.11+
- `requests` → requêtes HTTP simples.
- `beautifulsoup4` → parsing HTML.
- `fake_useragent` → rotation User-Agent.
- `pandas` → manipulation des données + export CSV/Excel.
- `tenacity` → gestion des retries en cas d’erreur réseau.
- Optionnel : `playwright` si certaines pages chargent leur contenu en JavaScript.

### 4.2. Organisation du code
project/
│
├── config/
│ └── sites.json # URLs et sélecteurs CSS par site
│ └── filters.json # Mots-clés, lieux, paramètres utilisateur
│
├── scrapers/
│ ├── hellowork.py # Scraper spécifique Hellowork
│ ├── indeed.py # Scraper spécifique Indeed
│ ├── monster.py # Scraper spécifique Monster
│ └── base_scraper.py # Classe parent avec fonctions communes
│
├── main.py # Script principal (orchestration)
├── utils.py # Fonctions utilitaires (anti-blocage, export, etc.)
└── requirements.txt # Dépendances Python

---
8. Livrables attendus

- Code source complet documenté.
- Fichiers sites.json et filters.json configurables sans modifier le code.
- Fichier requirements.txt pour installer les dépendances.
- Guide d’utilisation (Markdown) expliquant :
	- Installation
	- Configuration des filtres et URLs
	- Lancement du script
	- Interprétation des résultats


# Guide complet des filtres de recherche

Ce guide vous explique comment personnaliser et optimiser les filtres de recherche pour trouver exactement les offres d'emploi qui vous intéressent.

## 📁 Fichier de configuration

Tous les filtres sont définis dans le fichier `config/filters.json`. Ce fichier contient plusieurs sections principales :

```json
{
  "search": { /* Critères de recherche de base */ },
  "filters": { /* Filtres avancés */ },
  "sites": { /* Configuration par site */ },
  "export": { /* Options d'export */ },
  "options": { /* Options générales */ }
}
```

## 🔍 Section "search" - Critères de base

Cette section définit les critères de recherche principaux qui sont envoyés directement aux sites d'emploi.

### Mots-clés (keywords)

```json
{
  "search": {
    "keywords": ["chef de projet", "project manager", "responsable projet"]
  }
}
```

**Formats acceptés :**
- **Liste de mots-clés** : `["développeur", "developer", "programmeur"]`
- **Chaîne unique** : `"développeur python"`

**Conseils :**
- Utilisez des **synonymes** et **variantes linguistiques** (français/anglais)
- **Évitez les mots trop spécifiques** au début (affinez avec les filtres avancés)
- **3-5 mots-clés** est un bon équilibre

### Localisation (location)

```json
{
  "search": {
    "location": "Lyon"
  }
}
```

**Exemples de localisations :**
- `"Paris"` - Ville spécifique
- `"Île-de-France"` - Région
- `"75"` - Département
- `"Remote"` - Télétravail (selon le site)

### Type de contrat (contract_type)

```json
{
  "search": {
    "contract_type": "CDI"
  }
}
```

**Valeurs possibles :**
- `"CDI"` - Contrat à durée indéterminée
- `"CDD"` - Contrat à durée déterminée  
- `"Stage"` - Stage
- `"Freelance"` - Mission freelance
- `""` - Tous types (chaîne vide)

### Télétravail (remote)

```json
{
  "search": {
    "remote": true
  }
}
```

**Valeurs :**
- `true` - Rechercher uniquement les postes en télétravail
- `false` - Inclure tous les postes
- **Note** : Peu de sites supportent ce filtre directement

## 🎯 Section "filters" - Filtres avancés

Ces filtres s'appliquent APRÈS le scraping pour affiner les résultats.

### Mots-clés obligatoires (include_keywords)

```json
{
  "filters": {
    "include_keywords": ["agile", "scrum", "équipe"]
  }
}
```

**Fonctionnement :** Une offre doit contenir **AU MOINS UN** de ces mots-clés dans son contenu complet (titre + description) pour être conservée.

**Exemples d'usage :**
```json
// Pour un développeur Python
"include_keywords": ["django", "flask", "fastapi", "python"]

// Pour un chef de projet digital
"include_keywords": ["digital", "web", "mobile", "agile"]

// Laisser vide pour ne pas filtrer
"include_keywords": []
```

### Mots-clés à exclure (exclude_keywords)

```json
{
  "filters": {
    "exclude_keywords": ["stage", "alternance", "junior"]
  }
}
```

**Fonctionnement :** Une offre est **supprimée** si elle contient un de ces mots-clés.

**Exemples pratiques :**
```json
// Éviter les postes débutants
"exclude_keywords": ["stage", "alternance", "junior", "débutant", "bac+2"]

// Éviter certains secteurs
"exclude_keywords": ["assurance", "banque", "finance"]

// Éviter certaines technologies
"exclude_keywords": ["php", "cobol", "mainframe"]
```

### Limite de résultats (max_results_per_site)

```json
{
  "filters": {
    "max_results_per_site": 20
  }
}
```

**Recommandations :**
- **Test/Debug** : `5-10` résultats
- **Usage normal** : `20-30` résultats  
- **Recherche exhaustive** : `50+` résultats

**⚠️ Attention :** Plus de résultats = temps d'exécution plus long

### Filtres de salaire

```json
{
  "filters": {
    "min_salary": 40000,
    "max_salary": 70000
  }
}
```

**Notes importantes :**
- Les salaires sont souvent **non disponibles** sur les sites
- Utiliser `null` pour désactiver : `"min_salary": null`
- Les montants sont **annuels en euros**

## 🌐 Section "sites" - Configuration par site

Contrôlez quels sites utiliser et leur intensité de scraping.

```json
{
  "sites": {
    "hellowork": {
      "enabled": true,
      "max_pages": 3
    },
    "indeed": {
      "enabled": false,
      "max_pages": 2
    },
    "monster": {
      "enabled": true,
      "max_pages": 2
    },
    "optioncarriere": {
      "enabled": false,
      "max_pages": 1
    }
  }
}
```

### Paramètres par site

**enabled** - Activer/désactiver le site
- `true` : Site actif
- `false` : Site ignoré

**max_pages** - Nombre de pages à scraper
- `1` : Page de résultats seulement (rapide)
- `2-3` : Équilibre performance/résultats
- `5+` : Recherche exhaustive (lent)

### Stratégies recommandées

**Recherche rapide quotidienne :**
```json
"hellowork": {"enabled": true, "max_pages": 1},
"indeed": {"enabled": false, "max_pages": 1},
"monster": {"enabled": false, "max_pages": 1}
```

**Recherche complète hebdomadaire :**
```json
"hellowork": {"enabled": true, "max_pages": 3},
"indeed": {"enabled": true, "max_pages": 3},
"monster": {"enabled": true, "max_pages": 2}
```

## 📄 Section "export" - Options d'export

Personnalisez la génération des fichiers de résultats.

```json
{
  "export": {
    "format": "csv",
    "filename": "jobs_{date}",
    "include_excel": true,
    "output_dir": "data/"
  }
}
```

### Paramètres d'export

**format** - Format principal
- `"csv"` : Fichier CSV (recommandé)
- `"excel"` : Fichier Excel uniquement

**filename** - Template du nom de fichier
- `"jobs_{date}"` : Ajoute timestamp automatique
- `"emplois_lyon"` : Nom fixe
- Placeholders : `{date}` remplacé par `YYYYMMDD_HHMMSS`

**include_excel** - Export Excel additionnel
- `true` : Génère CSV + Excel
- `false` : CSV seulement

**output_dir** - Dossier de sortie
- `"data/"` : Dossier par défaut
- `"/home/user/jobs/"` : Chemin absolu personnalisé

## ⚙️ Section "options" - Options avancées

Configuration du comportement général de l'outil.

```json
{
  "options": {
    "track_seen_offers": false,
    "history_file": "data/seen_jobs.csv",
    "remove_duplicates": true,
    "duplicate_fields": ["title", "url"],
    "verbose": false,
    "delay_between_requests": [1, 5],
    "max_retries": 3
  }
}
```

### Gestion des doublons

**remove_duplicates** - Activer la déduplication
- `true` : Supprime les doublons (recommandé)
- `false` : Garde tous les résultats

**duplicate_fields** - Critères de déduplication
- `["title", "url"]` : Par titre ET URL (recommandé)
- `["title", "company", "location"]` : Par titre, entreprise et lieu
- `["url"]` : Par URL uniquement

### Historique des offres vues

**track_seen_offers** - Mémoriser les offres déjà vues
- `true` : Active le suivi d'historique
- `false` : Pas de mémorisation

**history_file** - Fichier d'historique
- `"data/seen_jobs.csv"` : Fichier par défaut
- Utilisé seulement si `track_seen_offers: true`

**⚡ Avantage :** Évite de voir les mêmes offres à chaque exécution
**⚠️ Inconvénient :** Peut masquer des offres mises à jour

### Anti-blocage

**delay_between_requests** - Délai entre requêtes
- `[1, 5]` : Délai aléatoire entre 1 et 5 secondes
- Plus long = plus respectueux mais plus lent

**max_retries** - Tentatives en cas d'erreur
- `3` : 3 essais maximum par page
- Évite les échecs temporaires

## 🎯 Exemples de configurations complètes

### Configuration pour développeur Python

```json
{
  "search": {
    "keywords": ["développeur python", "python developer", "ingénieur python"],
    "location": "Paris",
    "contract_type": "CDI",
    "remote": false
  },
  "filters": {
    "include_keywords": ["django", "flask", "fastapi", "python", "backend"],
    "exclude_keywords": ["stage", "alternance", "junior", "php", "java"],
    "max_results_per_site": 25
  },
  "sites": {
    "hellowork": {"enabled": true, "max_pages": 2},
    "indeed": {"enabled": true, "max_pages": 2},
    "monster": {"enabled": false, "max_pages": 1}
  },
  "export": {
    "format": "csv",
    "filename": "dev_python_{date}",
    "include_excel": true,
    "output_dir": "data/"
  },
  "options": {
    "track_seen_offers": true,
    "remove_duplicates": true,
    "duplicate_fields": ["title", "url"]
  }
}
```

### Configuration pour chef de projet

```json
{
  "search": {
    "keywords": ["chef de projet", "project manager", "responsable projet"],
    "location": "Lyon",
    "contract_type": "CDI",
    "remote": false
  },
  "filters": {
    "include_keywords": ["agile", "scrum", "équipe", "management"],
    "exclude_keywords": ["stage", "alternance", "junior"],
    "max_results_per_site": 30
  },
  "sites": {
    "hellowork": {"enabled": true, "max_pages": 3},
    "indeed": {"enabled": true, "max_pages": 2},
    "monster": {"enabled": true, "max_pages": 2}
  },
  "export": {
    "format": "csv", 
    "filename": "chef_projet_lyon_{date}",
    "include_excel": true,
    "output_dir": "emplois/"
  },
  "options": {
    "track_seen_offers": false,
    "remove_duplicates": true,
    "duplicate_fields": ["title", "url"]
  }
}
```

### Configuration recherche large (exploration)

```json
{
  "search": {
    "keywords": ["ingénieur", "consultant", "manager"],
    "location": "Île-de-France",
    "contract_type": "",
    "remote": false
  },
  "filters": {
    "include_keywords": [],
    "exclude_keywords": ["stage", "alternance"],
    "max_results_per_site": 50
  },
  "sites": {
    "hellowork": {"enabled": true, "max_pages": 5},
    "indeed": {"enabled": true, "max_pages": 3},
    "monster": {"enabled": true, "max_pages": 3},
    "optioncarriere": {"enabled": true, "max_pages": 2}
  },
  "export": {
    "format": "csv",
    "filename": "recherche_large_{date}",
    "include_excel": true,
    "output_dir": "data/"
  },
  "options": {
    "track_seen_offers": true,
    "remove_duplicates": true,
    "duplicate_fields": ["title", "url"]
  }
}
```

## 🔧 Conseils d'optimisation

### Stratégie de mots-clés

1. **Commencez large** avec des mots-clés génériques dans `search.keywords`
2. **Affinez** avec `include_keywords` pour les compétences spécifiques
3. **Éliminez le bruit** avec `exclude_keywords`

### Performance vs Exhaustivité

**Configuration rapide (< 2 minutes) :**
- `max_results_per_site: 10-15`
- `max_pages: 1-2`
- 1 seul site activé

**Configuration équilibrée (3-5 minutes) :**
- `max_results_per_site: 20-30`
- `max_pages: 2-3` 
- 2 sites activés

**Configuration exhaustive (10+ minutes) :**
- `max_results_per_site: 50+`
- `max_pages: 5+`
- Tous les sites activés

### Débogage des filtres

1. **Commencez sans filtres** : `"include_keywords": []`, `"exclude_keywords": []`
2. **Vérifiez les résultats bruts** dans le CSV
3. **Ajoutez les filtres progressivement**
4. **Utilisez `--verbose`** pour voir les exclusions

## 🚨 Erreurs courantes

### "Aucune offre trouvée"

**Causes possibles :**
- Mots-clés trop spécifiques
- `include_keywords` trop restrictifs
- Sites bloqués (403)

**Solutions :**
- Élargir les `search.keywords`
- Vider temporairement `include_keywords`
- Tester avec un seul site

### "Trop de résultats non pertinents"

**Solutions :**
- Affiner `search.keywords`
- Ajouter `include_keywords` obligatoires
- Renforcer `exclude_keywords`

### "Le scraping est trop lent"

**Solutions :**
- Réduire `max_results_per_site`
- Diminuer `max_pages`
- Désactiver certains sites
- Utiliser `--sequential` au lieu du parallèle

---

## 📞 Support

Pour obtenir de l'aide sur la configuration des filtres :

1. Vérifiez que votre JSON est valide avec : `python3 -c "import json; json.load(open('config/filters.json'))"`
2. Testez avec `python3 main.py --verbose` pour voir les logs détaillés
3. Commencez avec une configuration simple et ajoutez progressivement les filtres

**Bon scraping !** 🚀
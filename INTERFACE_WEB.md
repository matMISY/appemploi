# Interface Web - Documentation

## Vue d'ensemble

L'interface web permet de gérer facilement les recherches d'emploi via un navigateur web. Elle remplace avantageusement l'utilisation en ligne de commande par une interface moderne et intuitive.

## Architecture

### Backend (Flask)
- **Serveur local** : Flask sur http://localhost:5000
- **Base de données** : SQLite dans `data/jobs.db`
- **API REST** : Endpoints pour toutes les fonctionnalités
- **Traitement asynchrone** : Recherches en arrière-plan

### Frontend
- **Framework** : Bootstrap 5 + JavaScript vanilla
- **Design** : Interface responsive en 2 panneaux
- **Temps réel** : Mise à jour automatique des statuts

### Base de données
- **Searches** : Historique des recherches
- **Jobs** : Offres d'emploi trouvées
- **SavedFilters** : Configurations sauvegardées

## Fonctionnalités principales

### 1. Configuration de recherche
**Panel gauche - Formulaire principal**

- **Mots-clés** : Termes de recherche principaux
- **Localisation** : Ville ou région cible
- **Type de contrat** : CDI, CDD, Freelance, etc.
- **Mots-clés obligatoires** : Termes qui doivent être présents
- **Mots-clés à exclure** : Termes à éviter (junior, stage, etc.)
- **Nombre max** : Limite des résultats par site

### 2. Mode Batch (File d'attente)
**Recherches multiples**

```
File de recherches:
1. responsable technique - Toulouse
2. responsable méthodes - Toulouse  
3. chef de projet - Lyon
[Lancer tout] [Vider]
```

- Ajouter plusieurs configurations
- Exécution séquentielle automatique
- Déduplication globale des résultats

### 3. Filtres sauvegardés
**Configurations réutilisables**

- **Presets par défaut** :
  - Responsable Technique
  - Chef de Projet  
  - Ingénieur Senior
- **Sauvegarde personnalisée** de nouvelles configurations
- **Chargement en 1 clic**

### 4. Visualisation des résultats
**Panel droit - Tableau interactif**

- **Colonnes** : Titre, Entreprise, Lieu, Salaire, Type, Site
- **Actions** : Voir détails, Ouvrir l'offre
- **Tri/Filtrage** : Par colonne
- **Marquage doublons** : Indication visuelle
- **Export** : CSV/Excel en 1 clic

### 5. Historique et statistiques
**Suivi des performances**

- **Historique** : Toutes les recherches avec statuts
- **Statistiques** :
  - Nombre total de recherches/offres
  - Top entreprises
  - Répartition par site
  - Taux de doublons

## API Endpoints

### Recherches
- `POST /api/search` : Lancer une recherche simple
- `POST /api/batch-search` : Lancer plusieurs recherches
- `GET /api/search/{id}/status` : Statut d'une recherche
- `GET /api/searches` : Historique des recherches

### Résultats
- `GET /api/jobs` : Tous les jobs trouvés
- `GET /api/search/{id}/jobs` : Jobs d'une recherche spécifique
- `POST /api/export/{format}` : Export CSV/Excel

### Filtres
- `GET /api/saved-filters` : Filtres sauvegardés
- `POST /api/saved-filters` : Sauvegarder un filtre
- `DELETE /api/saved-filters/{id}` : Supprimer un filtre

### Utilitaires
- `POST /api/duplicates/detect` : Détecter les doublons
- `GET /api/stats` : Statistiques globales

## Structure des fichiers

```
appemploi/
├── web_app.py              # Serveur Flask principal
├── database.py             # Modèles SQLAlchemy
├── templates/
│   └── index.html          # Interface utilisateur principale
├── static/
│   ├── app.js              # JavaScript pour interactions
│   └── style.css           # Styles personnalisés
└── data/
    └── jobs.db             # Base de données SQLite
```

## Utilisation

### Démarrage
```bash
# Installer les dépendances (une seule fois)
pip install flask flask-cors flask-sqlalchemy

# Lancer l'interface
python3 web_app.py
```
→ Ouvre automatiquement http://localhost:5000

### Recherche simple
1. Remplir le formulaire de recherche
2. Ajouter mots-clés inclus/exclus si nécessaire
3. Cliquer "Lancer recherche"
4. Voir les résultats en temps réel

### Recherche batch
1. Configurer une première recherche
2. Cliquer "Ajouter à la file"
3. Répéter pour d'autres recherches
4. Cliquer "Lancer tout"
5. Toutes les recherches s'exécutent automatiquement

### Gestion des résultats
- **Voir détails** : Clic sur l'icône œil
- **Ouvrir offre** : Clic sur l'icône flèche
- **Détecter doublons** : Bouton "Détecter doublons"
- **Export** : Menu déroulant "Export" → CSV/Excel

## Avantages vs ligne de commande

### Interface visuelle
- ✅ Formulaires clairs vs paramètres CLI
- ✅ Résultats tabulaires vs CSV brut
- ✅ Actions en 1 clic vs commandes complexes

### Productivité
- ✅ Recherches multiples sans re-saisie
- ✅ Filtres sauvegardés réutilisables
- ✅ Historique consultable
- ✅ Export immédiat

### Gestion des données
- ✅ Déduplication cross-recherches
- ✅ Base de données persistante
- ✅ Statistiques automatiques
- ✅ Suivi temps réel

### Facilité d'usage
- ✅ Pas de syntaxe à retenir
- ✅ Interface self-explanatory
- ✅ Validation des formulaires
- ✅ Messages d'erreur clairs

## Configuration technique

### Paramètres Flask
- **Host** : localhost (sécurisé)
- **Port** : 5000
- **Debug** : Activé pour développement
- **CORS** : Activé pour les requêtes AJAX

### Base de données
- **Type** : SQLite (fichier local)
- **Localisation** : `data/jobs.db`
- **Tables** : searches, jobs, saved_filters
- **Auto-création** : Au premier lancement

### Sécurité
- **Accès local uniquement** : Pas d'exposition réseau
- **Pas d'authentification** : Usage personnel
- **Validation** : Côté client et serveur
- **Échappement** : Protection XSS

## Dépendances

### Python
```
flask>=3.0.0
flask-cors>=4.0.0
flask-sqlalchemy>=3.0.0
```

### Frontend (CDN)
```
bootstrap@5.3.0
bootstrap-icons@1.10.0
```

## Troubleshooting

### Erreur de base de données
```bash
# Vérifier les permissions
chmod 755 data/
chmod 644 data/jobs.db  # si existe
```

### Port déjà utilisé
```bash
# Vérifier le port 5000
lsof -i :5000
# Ou changer le port dans web_app.py
```

### Problème de navigateur
- Vider le cache navigateur
- Tester en navigation privée
- Vérifier la console développeur (F12)

## Performance

### Recherches en arrière-plan
- Exécution asynchrone via threading
- Interface non bloquée pendant les recherches
- Mise à jour temps réel des statuts

### Optimisations
- Pagination des résultats
- Cache des filtres sauvegardés  
- Compression des réponses API
- Index sur les champs de recherche

## Maintenance

### Nettoyage de la base
```python
# Via l'interface Python
from database import db, Job, Search
# Supprimer les anciennes recherches
Search.query.filter(Search.created_at < date_limite).delete()
db.session.commit()
```

### Sauvegarde
```bash
# Copier la base de données
cp data/jobs.db data/jobs_backup_$(date +%Y%m%d).db
```

## Évolutions possibles

### Fonctionnalités avancées
- Alertes email pour nouvelles offres
- Graphiques d'évolution temporelle
- Intégration calendrier
- Notifications push

### Améliorations techniques
- Migration vers PostgreSQL
- Authentification multi-utilisateurs
- API publique avec rate limiting
- Tests automatisés

---

Cette interface web transforme l'outil de recherche d'emploi en une application moderne et facilement utilisable pour un usage quotidien.
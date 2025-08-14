#!/usr/bin/env python3
"""
Web interface for job search aggregator.
Run locally on http://localhost:5000
"""
import os
import sys
import json
import webbrowser
import threading
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import our modules
from database import db, init_db, Search, Job, SavedFilter, detect_duplicates
from main import JobAggregator
from utils import load_config

app = Flask(__name__)
CORS(app)
app.secret_key = 'job-search-local-app-key'

# Initialize database (moved after imports)
# init_db(app)  # Will be called in main()

# Global variable to track running searches
running_searches = {}

@app.route('/')
def index():
    """Main web interface."""
    return render_template('index.html')

@app.route('/api/saved-filters', methods=['GET'])
def get_saved_filters():
    """Get all saved filter configurations."""
    filters = SavedFilter.query.order_by(SavedFilter.last_used.desc(), SavedFilter.name).all()
    return jsonify([f.to_dict() for f in filters])

@app.route('/api/saved-filters', methods=['POST'])
def save_filter():
    """Save a new filter configuration."""
    data = request.json
    
    try:
        # Check if name already exists
        existing = SavedFilter.query.filter_by(name=data['name']).first()
        if existing:
            return jsonify({'error': 'Un filtre avec ce nom existe déjà'}), 400
        
        saved_filter = SavedFilter(
            name=data['name'],
            description=data.get('description', ''),
            keywords=data.get('keywords', ''),
            location=data.get('location', ''),
            contract_type=data.get('contract_type', ''),
            include_keywords=json.dumps(data.get('include_keywords', [])),
            exclude_keywords=json.dumps(data.get('exclude_keywords', [])),
            max_results=data.get('max_results', 20)
        )
        
        db.session.add(saved_filter)
        db.session.commit()
        
        return jsonify({'success': True, 'filter': saved_filter.to_dict()})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/saved-filters/<int:filter_id>', methods=['DELETE'])
def delete_saved_filter(filter_id):
    """Delete a saved filter."""
    try:
        saved_filter = SavedFilter.query.get_or_404(filter_id)
        db.session.delete(saved_filter)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def start_search():
    """Start a new job search."""
    data = request.json
    
    # Create search record
    search = Search(
        keywords=data.get('keywords', ''),
        location=data.get('location', ''),
        contract_type=data.get('contract_type', ''),
        include_keywords=json.dumps(data.get('include_keywords', [])),
        exclude_keywords=json.dumps(data.get('exclude_keywords', [])),
        status='pending'
    )
    
    try:
        db.session.add(search)
        db.session.commit()
        
        # Start search in background thread
        search_thread = threading.Thread(target=run_search_background, args=(search.id, data))
        search_thread.daemon = True
        search_thread.start()
        
        running_searches[search.id] = search_thread
        
        return jsonify({'success': True, 'search_id': search.id})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-search', methods=['POST'])
def start_batch_search():
    """Start multiple searches in batch."""
    data = request.json
    search_configs = data.get('searches', [])
    
    search_ids = []
    
    try:
        # Create all search records
        for config in search_configs:
            search = Search(
                keywords=config.get('keywords', ''),
                location=config.get('location', ''),
                contract_type=config.get('contract_type', ''),
                include_keywords=json.dumps(config.get('include_keywords', [])),
                exclude_keywords=json.dumps(config.get('exclude_keywords', [])),
                status='pending'
            )
            db.session.add(search)
            db.session.flush()  # Get the ID
            search_ids.append(search.id)
        
        db.session.commit()
        
        # Start batch search in background thread
        batch_thread = threading.Thread(target=run_batch_search_background, args=(search_ids, search_configs))
        batch_thread.daemon = True
        batch_thread.start()
        
        # Track all searches
        for search_id in search_ids:
            running_searches[search_id] = batch_thread
        
        return jsonify({'success': True, 'search_ids': search_ids})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/search/<int:search_id>/status', methods=['GET'])
def get_search_status(search_id):
    """Get status of a specific search."""
    search = Search.query.get_or_404(search_id)
    return jsonify(search.to_dict())

@app.route('/api/searches', methods=['GET'])
def get_searches():
    """Get all searches with pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    searches = Search.query.order_by(Search.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'searches': [s.to_dict() for s in searches.items],
        'total': searches.total,
        'pages': searches.pages,
        'current_page': page,
        'per_page': per_page
    })

@app.route('/api/search/<int:search_id>/jobs', methods=['GET'])
def get_search_jobs(search_id):
    """Get jobs for a specific search."""
    include_duplicates = request.args.get('include_duplicates', 'false').lower() == 'true'
    
    query = Job.query.filter_by(search_id=search_id)
    
    if not include_duplicates:
        query = query.filter_by(is_duplicate=False)
    
    jobs = query.order_by(Job.created_at.desc()).all()
    return jsonify([job.to_dict() for job in jobs])

@app.route('/api/jobs', methods=['GET'])
def get_all_jobs():
    """Get all jobs across all searches."""
    include_duplicates = request.args.get('include_duplicates', 'false').lower() == 'true'
    search_ids = request.args.get('search_ids', '')
    
    query = Job.query
    
    # Filter by search IDs if provided
    if search_ids:
        search_id_list = [int(x) for x in search_ids.split(',')]
        query = query.filter(Job.search_id.in_(search_id_list))
    
    if not include_duplicates:
        query = query.filter_by(is_duplicate=False)
    
    jobs = query.order_by(Job.created_at.desc()).limit(1000).all()
    return jsonify([job.to_dict() for job in jobs])

@app.route('/api/export/<format>', methods=['POST'])
def export_jobs(format):
    """Export jobs to CSV or Excel."""
    data = request.json
    search_ids = data.get('search_ids', [])
    include_duplicates = data.get('include_duplicates', False)
    
    # Get jobs
    query = Job.query
    if search_ids:
        query = query.filter(Job.search_id.in_(search_ids))
    if not include_duplicates:
        query = query.filter_by(is_duplicate=False)
    
    jobs = query.order_by(Job.created_at.desc()).all()
    
    if not jobs:
        return jsonify({'error': 'Aucun emploi à exporter'}), 400
    
    # Convert to DataFrame
    jobs_data = []
    for job in jobs:
        jobs_data.append({
            'Site': job.site,
            'Titre': job.title,
            'Entreprise': job.company or '',
            'Lieu': job.location or '',
            'Salaire': job.salary or '',
            'Type': job.contract_type or '',
            'Remote': job.remote or 'Non',
            'Date': job.date_publication or '',
            'URL': job.url or '',
            'Description': job.description or '',
            'Recherche ID': job.search_id,
            'Doublon': 'Oui' if job.is_duplicate else 'Non'
        })
    
    df = pd.DataFrame(jobs_data)
    
    # Generate filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    try:
        if format.lower() == 'csv':
            filename = f'data/export_jobs_{timestamp}.csv'
            df.to_csv(filename, index=False, encoding='utf-8')
            return send_file(filename, as_attachment=True)
        
        elif format.lower() == 'excel':
            filename = f'data/export_jobs_{timestamp}.xlsx'
            df.to_excel(filename, index=False)
            return send_file(filename, as_attachment=True)
        
        else:
            return jsonify({'error': 'Format non supporté'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/duplicates/detect', methods=['POST'])
def detect_duplicates_api():
    """Detect and mark duplicate jobs."""
    try:
        duplicates_count = detect_duplicates()
        return jsonify({'success': True, 'duplicates_found': duplicates_count})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get statistics about searches and jobs."""
    total_searches = Search.query.count()
    completed_searches = Search.query.filter_by(status='completed').count()
    total_jobs = Job.query.count()
    unique_jobs = Job.query.filter_by(is_duplicate=False).count()
    duplicates = Job.query.filter_by(is_duplicate=True).count()
    
    # Top companies
    company_counts = db.session.query(
        Job.company, db.func.count(Job.id)
    ).filter(
        Job.company.isnot(None), 
        Job.company != '',
        Job.is_duplicate == False
    ).group_by(Job.company).order_by(db.func.count(Job.id).desc()).limit(10).all()
    
    # Jobs by site
    site_counts = db.session.query(
        Job.site, db.func.count(Job.id)
    ).filter(Job.is_duplicate == False).group_by(Job.site).all()
    
    return jsonify({
        'total_searches': total_searches,
        'completed_searches': completed_searches,
        'total_jobs': total_jobs,
        'unique_jobs': unique_jobs,
        'duplicates': duplicates,
        'top_companies': [{'name': name, 'count': count} for name, count in company_counts],
        'jobs_by_site': [{'site': site, 'count': count} for site, count in site_counts]
    })

def run_search_background(search_id, search_config):
    """Run a single search in background thread."""
    with app.app_context():
        search = Search.query.get(search_id)
        if not search:
            return
        
        try:
            search.status = 'running'
            db.session.commit()
            
            # Create filters config from search parameters
            filters_config = create_filters_config(search_config)
            
            # Run the search
            aggregator = JobAggregator('config')
            aggregator.filters_config = filters_config
            aggregator.load_configurations()
            
            # Scrape jobs
            raw_results = aggregator.scrape_all_sites(parallel=True)
            
            # Process jobs
            processed_jobs = aggregator.process_jobs(raw_results)
            
            # Save jobs to database
            total_jobs = sum(len(jobs) for jobs in raw_results.values())
            filtered_jobs_count = len(processed_jobs)
            
            for job_data in processed_jobs:
                job = Job(
                    search_id=search_id,
                    site=job_data.get('site', ''),
                    title=job_data.get('title', ''),
                    company=job_data.get('company', ''),
                    location=job_data.get('location', ''),
                    salary=job_data.get('salary', ''),
                    contract_type=job_data.get('contract_type', ''),
                    remote=job_data.get('remote', ''),
                    date_publication=job_data.get('date_publication', ''),
                    url=job_data.get('url', ''),
                    description=job_data.get('description', '')
                )
                db.session.add(job)
            
            # Update search status
            search.status = 'completed'
            search.completed_at = datetime.utcnow()
            search.total_jobs = total_jobs
            search.filtered_jobs = filtered_jobs_count
            db.session.commit()
            
            # Detect duplicates
            detect_duplicates()
            
        except Exception as e:
            search.status = 'error'
            search.error_message = str(e)
            search.completed_at = datetime.utcnow()
            db.session.commit()
            print(f"Search {search_id} failed: {e}")
        
        finally:
            # Remove from running searches
            if search_id in running_searches:
                del running_searches[search_id]

def run_batch_search_background(search_ids, search_configs):
    """Run multiple searches sequentially."""
    for i, search_id in enumerate(search_ids):
        run_search_background(search_id, search_configs[i])
        # Small delay between searches to be respectful
        time.sleep(2)

def create_filters_config(search_config):
    """Convert web search config to internal filters config."""
    # Load base config
    base_config = load_config('config/filters.json')
    
    # Override with search parameters
    base_config['search'] = {
        'keywords': search_config.get('keywords', '').split(',') if search_config.get('keywords') else [],
        'location': search_config.get('location', 'Toulouse'),
        'contract_type': search_config.get('contract_type', 'CDI'),
        'remote': False
    }
    
    base_config['filters'] = {
        'include_keywords': search_config.get('include_keywords', []),
        'exclude_keywords': search_config.get('exclude_keywords', []),
        'max_results_per_site': search_config.get('max_results', 20),
        'min_salary': None,
        'max_salary': None
    }
    
    return base_config

def open_browser():
    """Open browser after a short delay."""
    time.sleep(1.5)  # Wait for server to start
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    print("🚀 Démarrage de l'interface web de recherche d'emploi...")
    
    # Initialize database
    init_db(app)
    
    print("📱 Interface disponible sur: http://localhost:5000")
    print("🛑 Appuyez sur Ctrl+C pour arrêter le serveur")
    
    # Open browser in background
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Run Flask app
    app.run(debug=True, host='localhost', port=5000, use_reloader=False)
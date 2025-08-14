"""
Database models for the job search web interface.
"""
import os
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Search(db.Model):
    """Model for storing search history."""
    __tablename__ = 'searches'
    
    id = db.Column(db.Integer, primary_key=True)
    keywords = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(200))
    contract_type = db.Column(db.String(50))
    include_keywords = db.Column(db.Text)  # JSON array
    exclude_keywords = db.Column(db.Text)  # JSON array
    status = db.Column(db.String(20), default='pending')  # pending, running, completed, error
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    total_jobs = db.Column(db.Integer, default=0)
    filtered_jobs = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    
    # Relationship to jobs found
    jobs = db.relationship('Job', backref='search', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'keywords': self.keywords,
            'location': self.location,
            'contract_type': self.contract_type,
            'include_keywords': json.loads(self.include_keywords or '[]'),
            'exclude_keywords': json.loads(self.exclude_keywords or '[]'),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'total_jobs': self.total_jobs,
            'filtered_jobs': self.filtered_jobs,
            'error_message': self.error_message
        }

class Job(db.Model):
    """Model for storing job listings."""
    __tablename__ = 'jobs'
    
    id = db.Column(db.Integer, primary_key=True)
    search_id = db.Column(db.Integer, db.ForeignKey('searches.id'), nullable=False)
    
    # Job details
    site = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    company = db.Column(db.String(200))
    location = db.Column(db.String(200))
    salary = db.Column(db.String(100))
    contract_type = db.Column(db.String(50))
    remote = db.Column(db.String(10))
    date_publication = db.Column(db.String(50))
    url = db.Column(db.Text)
    description = db.Column(db.Text)
    
    # Duplicate detection
    job_hash = db.Column(db.String(32), index=True)  # MD5 of title+url for deduplication
    is_duplicate = db.Column(db.Boolean, default=False)
    duplicate_of = db.Column(db.Integer, db.ForeignKey('jobs.id'))
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'search_id': self.search_id,
            'site': self.site,
            'title': self.title,
            'company': self.company,
            'location': self.location,
            'salary': self.salary,
            'contract_type': self.contract_type,
            'remote': self.remote,
            'date_publication': self.date_publication,
            'url': self.url,
            'description': self.description,
            'is_duplicate': self.is_duplicate,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SavedFilter(db.Model):
    """Model for storing saved filter configurations."""
    __tablename__ = 'saved_filters'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    
    # Search parameters
    keywords = db.Column(db.Text)
    location = db.Column(db.String(200))
    contract_type = db.Column(db.String(50))
    include_keywords = db.Column(db.Text)  # JSON array
    exclude_keywords = db.Column(db.Text)  # JSON array
    max_results = db.Column(db.Integer, default=20)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    used_count = db.Column(db.Integer, default=0)
    last_used = db.Column(db.DateTime)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'keywords': self.keywords,
            'location': self.location,
            'contract_type': self.contract_type,
            'include_keywords': json.loads(self.include_keywords or '[]'),
            'exclude_keywords': json.loads(self.exclude_keywords or '[]'),
            'max_results': self.max_results,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'used_count': self.used_count,
            'last_used': self.last_used.isoformat() if self.last_used else None
        }

def init_db(app):
    """Initialize database with Flask app."""
    # Ensure data directory exists
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    os.makedirs(data_dir, exist_ok=True)
    
    # Configure SQLite database with absolute path
    db_path = os.path.join(data_dir, 'jobs.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create default saved filters if they don't exist
        create_default_filters()

def create_default_filters():
    """Create some default filter presets."""
    default_filters = [
        {
            'name': 'Responsable Technique',
            'description': 'Postes de responsable technique avec management',
            'keywords': 'responsable technique',
            'location': 'Toulouse',
            'contract_type': 'CDI',
            'include_keywords': ['management', 'équipe', 'technique'],
            'exclude_keywords': ['junior', 'stage', 'alternance', 'débutant']
        },
        {
            'name': 'Chef de Projet',
            'description': 'Postes de chef de projet expérimenté',
            'keywords': 'chef de projet',
            'location': 'Toulouse',
            'contract_type': 'CDI',
            'include_keywords': ['projet', 'management', 'agile'],
            'exclude_keywords': ['junior', 'stage', 'alternance', 'débutant']
        },
        {
            'name': 'Ingénieur Senior',
            'description': 'Postes d\'ingénieur senior tous domaines',
            'keywords': 'ingénieur senior',
            'location': 'Toulouse',
            'contract_type': 'CDI',
            'include_keywords': ['senior', 'expérimenté', 'lead'],
            'exclude_keywords': ['junior', 'stage', 'alternance', 'débutant', 'bac+2']
        }
    ]
    
    for filter_data in default_filters:
        # Check if filter already exists
        existing = SavedFilter.query.filter_by(name=filter_data['name']).first()
        if not existing:
            saved_filter = SavedFilter(
                name=filter_data['name'],
                description=filter_data['description'],
                keywords=filter_data['keywords'],
                location=filter_data['location'],
                contract_type=filter_data['contract_type'],
                include_keywords=json.dumps(filter_data['include_keywords']),
                exclude_keywords=json.dumps(filter_data['exclude_keywords']),
                max_results=20
            )
            db.session.add(saved_filter)
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Warning: Could not create default filters: {e}")

def detect_duplicates():
    """Detect and mark duplicate jobs across all searches."""
    import hashlib
    
    # Get all jobs that aren't already marked as duplicates
    jobs = Job.query.filter_by(is_duplicate=False).all()
    
    # Group by hash
    hash_groups = {}
    for job in jobs:
        # Create hash from title + URL
        hash_string = f"{job.title.lower()}{job.url or ''}"
        job_hash = hashlib.md5(hash_string.encode('utf-8')).hexdigest()
        
        if job_hash not in hash_groups:
            hash_groups[job_hash] = []
        hash_groups[job_hash].append(job)
        
        # Update job hash if needed
        if job.job_hash != job_hash:
            job.job_hash = job_hash
    
    # Mark duplicates (keep first one, mark others as duplicates)
    duplicates_found = 0
    for job_hash, group_jobs in hash_groups.items():
        if len(group_jobs) > 1:
            # Sort by creation date to keep the oldest
            group_jobs.sort(key=lambda x: x.created_at)
            original_job = group_jobs[0]
            
            # Mark others as duplicates
            for duplicate_job in group_jobs[1:]:
                duplicate_job.is_duplicate = True
                duplicate_job.duplicate_of = original_job.id
                duplicates_found += 1
    
    try:
        db.session.commit()
        return duplicates_found
    except Exception as e:
        db.session.rollback()
        print(f"Error detecting duplicates: {e}")
        return 0
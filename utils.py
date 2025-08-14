"""
Utility functions for job search aggregator.
"""
import os
import csv
import logging
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import pandas as pd


def setup_logging(verbose: bool = False, log_file: Optional[str] = None) -> None:
    """
    Set up logging configuration.
    
    Args:
        verbose: Enable verbose logging
        log_file: Optional log file path
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(log_level)
    logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        try:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(log_level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            logger.warning(f"Could not set up file logging: {e}")
            
    # Reduce noise from external libraries
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def load_config(config_path: str) -> Dict[str, Any]:
    """
    Load JSON configuration file.
    
    Args:
        config_path: Path to JSON config file
        
    Returns:
        Configuration dictionary
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config file is invalid JSON
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in config file {config_path}: {e}")


def save_config(config: Dict[str, Any], config_path: str) -> None:
    """
    Save configuration to JSON file.
    
    Args:
        config: Configuration dictionary
        config_path: Path to save config file
    """
    try:
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logging.error(f"Error saving config to {config_path}: {e}")


def export_to_csv(jobs: List[Dict[str, str]], output_path: str) -> bool:
    """
    Export jobs to CSV file.
    
    Args:
        jobs: List of job dictionaries
        output_path: Path to output CSV file
        
    Returns:
        True if export successful, False otherwise
    """
    if not jobs:
        logging.warning("No jobs to export")
        return False
        
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Define CSV columns
        columns = [
            'site', 'title', 'company', 'location', 'date_publication',
            'url', 'salary', 'contract_type', 'remote', 'description'
        ]
        
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            
            for job in jobs:
                # Ensure all columns exist with default empty values
                row = {col: job.get(col, '') for col in columns}
                
                # Clean up description (remove newlines for CSV)
                if row['description']:
                    row['description'] = row['description'].replace('\n', ' ').replace('\r', ' ')
                    row['description'] = ' '.join(row['description'].split())  # Normalize whitespace
                    
                writer.writerow(row)
                
        logging.info(f"Successfully exported {len(jobs)} jobs to {output_path}")
        return True
        
    except Exception as e:
        logging.error(f"Error exporting to CSV: {e}")
        return False


def export_to_excel(jobs: List[Dict[str, str]], output_path: str) -> bool:
    """
    Export jobs to Excel file.
    
    Args:
        jobs: List of job dictionaries
        output_path: Path to output Excel file
        
    Returns:
        True if export successful, False otherwise
    """
    if not jobs:
        logging.warning("No jobs to export")
        return False
        
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Create DataFrame
        df = pd.DataFrame(jobs)
        
        # Reorder columns
        column_order = [
            'site', 'title', 'company', 'location', 'date_publication',
            'url', 'salary', 'contract_type', 'remote', 'description'
        ]
        
        # Only include columns that exist in the data
        available_columns = [col for col in column_order if col in df.columns]
        df = df[available_columns]
        
        # Clean up description column
        if 'description' in df.columns:
            df['description'] = df['description'].str.replace('\n', ' ', regex=False)
            df['description'] = df['description'].str.replace('\r', ' ', regex=False)
            
        # Export to Excel with formatting
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Jobs')
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Jobs']
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                        
                # Set column width (with some limits)
                adjusted_width = min(max(max_length, 10), 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
                
        logging.info(f"Successfully exported {len(jobs)} jobs to {output_path}")
        return True
        
    except Exception as e:
        logging.error(f"Error exporting to Excel: {e}")
        return False


def generate_filename(base_name: str, extension: str, include_timestamp: bool = True) -> str:
    """
    Generate filename with optional timestamp.
    
    Args:
        base_name: Base name for the file
        extension: File extension (without dot)
        include_timestamp: Whether to include timestamp
        
    Returns:
        Generated filename
    """
    if include_timestamp:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{base_name}_{timestamp}.{extension}"
    else:
        return f"{base_name}.{extension}"


def print_summary(results: Dict[str, List[Dict[str, str]]], 
                 filter_stats: Optional[Dict[str, Any]] = None) -> None:
    """
    Print a summary of scraping results.
    
    Args:
        results: Dictionary with site names as keys and job lists as values
        filter_stats: Optional filtering statistics
    """
    print("\n" + "="*60)
    print("JOB SCRAPING SUMMARY")
    print("="*60)
    
    total_jobs = 0
    
    for site, jobs in results.items():
        job_count = len(jobs)
        total_jobs += job_count
        print(f"[{site.upper()}] {job_count} offres trouvées")
        
        if jobs:
            # Show sample job titles
            sample_titles = [job.get('title', 'Unknown') for job in jobs[:3]]
            for title in sample_titles:
                print(f"  • {title}")
                
            if len(jobs) > 3:
                print(f"  • ... et {len(jobs) - 3} autres")
                
        print()
        
    print(f"TOTAL: {total_jobs} offres d'emploi trouvées")
    
    if filter_stats:
        print(f"\nFILTRAGE:")
        print(f"  - Offres initiales: {filter_stats.get('original_count', 0)}")
        print(f"  - Offres après filtrage: {filter_stats.get('filtered_count', 0)}")
        print(f"  - Offres supprimées: {filter_stats.get('removed_count', 0)}")
        if filter_stats.get('removal_percentage', 0) > 0:
            print(f"  - Pourcentage supprimé: {filter_stats['removal_percentage']:.1f}%")
            
    print("="*60)


def validate_config(config: Dict[str, Any]) -> bool:
    """
    Validate configuration structure.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        True if config is valid, False otherwise
    """
    required_keys = ['search', 'filters', 'sites', 'export']
    
    for key in required_keys:
        if key not in config:
            logging.error(f"Missing required config key: {key}")
            return False
            
    # Validate search config
    search_config = config['search']
    if not search_config.get('keywords'):
        logging.error("No keywords specified in search config")
        return False
        
    # Validate sites config
    sites_config = config['sites']
    enabled_sites = [site for site, cfg in sites_config.items() if cfg.get('enabled', True)]
    
    if not enabled_sites:
        logging.error("No sites enabled in configuration")
        return False
        
    logging.info(f"Configuration valid. Enabled sites: {enabled_sites}")
    return True


def clean_text(text: str) -> str:
    """
    Clean and normalize text.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
        
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Remove common HTML entities
    html_entities = {
        '&nbsp;': ' ',
        '&amp;': '&',
        '&lt;': '<',
        '&gt;': '>',
        '&quot;': '"',
        '&#39;': "'",
    }
    
    for entity, replacement in html_entities.items():
        text = text.replace(entity, replacement)
        
    return text.strip()


def create_output_directory(output_dir: str) -> bool:
    """
    Create output directory if it doesn't exist.
    
    Args:
        output_dir: Directory path to create
        
    Returns:
        True if directory exists or was created successfully
    """
    try:
        os.makedirs(output_dir, exist_ok=True)
        return True
    except Exception as e:
        logging.error(f"Error creating output directory {output_dir}: {e}")
        return False


def format_job_for_display(job: Dict[str, str]) -> str:
    """
    Format job for console display.
    
    Args:
        job: Job dictionary
        
    Returns:
        Formatted job string
    """
    title = job.get('title', 'Unknown Title')
    company = job.get('company', 'Unknown Company')
    location = job.get('location', 'Unknown Location')
    date = job.get('date_publication', 'Unknown Date')
    site = job.get('site', 'unknown').upper()
    
    return f"[{site}] {title} - {company} ({location}) - {date}"


def get_export_path(config: Dict[str, Any], extension: str) -> str:
    """
    Get the full export path based on configuration.
    
    Args:
        config: Export configuration
        extension: File extension
        
    Returns:
        Full path for export file
    """
    output_dir = config.get('output_dir', 'data/')
    filename_template = config.get('filename', 'jobs_{date}')
    
    # Replace placeholders in filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = filename_template.replace('{date}', timestamp)
    
    # Ensure output directory exists
    create_output_directory(output_dir)
    
    return os.path.join(output_dir, f"{filename}.{extension}")
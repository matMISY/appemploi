"""
Job filtering system for job search aggregator.
"""
import re
import logging
from typing import List, Dict, Set, Any
import hashlib

logger = logging.getLogger(__name__)


class JobFilter:
    """
    Filters job listings based on user-defined criteria.
    """
    
    def __init__(self, filter_config: Dict[str, Any]):
        """
        Initialize the job filter with configuration.
        
        Args:
            filter_config: Filter configuration dictionary
        """
        self.config = filter_config
        self.filters = filter_config.get('filters', {})
        self.options = filter_config.get('options', {})
        
        # Prepare keyword filters
        self.include_keywords = self._prepare_keywords(
            self.filters.get('include_keywords', [])
        )
        self.exclude_keywords = self._prepare_keywords(
            self.filters.get('exclude_keywords', [])
        )
        
        # Salary range
        self.min_salary = self.filters.get('min_salary')
        self.max_salary = self.filters.get('max_salary')
        
        # Duplicate tracking
        self.seen_jobs = set()
        self.duplicate_fields = self.options.get('duplicate_fields', ['title', 'company', 'location'])
        
    def _prepare_keywords(self, keywords: List[str]) -> List[str]:
        """
        Prepare keywords for case-insensitive matching.
        
        Args:
            keywords: List of keywords
            
        Returns:
            List of lowercase keywords
        """
        return [keyword.lower().strip() for keyword in keywords if keyword.strip()]
        
    def filter_jobs(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Apply all filters to a list of jobs.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of filtered job dictionaries
        """
        if not jobs:
            return []
            
        original_count = len(jobs)
        
        # Apply filters in sequence
        filtered_jobs = jobs
        
        # Remove duplicates
        if self.options.get('remove_duplicates', True):
            filtered_jobs = self._remove_duplicates(filtered_jobs)
            logger.info(f"After duplicate removal: {len(filtered_jobs)} jobs")
            
        # Apply keyword filters
        filtered_jobs = self._apply_keyword_filters(filtered_jobs)
        logger.info(f"After keyword filtering: {len(filtered_jobs)} jobs")
        
        # Apply salary filters
        filtered_jobs = self._apply_salary_filters(filtered_jobs)
        logger.info(f"After salary filtering: {len(filtered_jobs)} jobs")
        
        # Apply location filters
        filtered_jobs = self._apply_location_filters(filtered_jobs)
        logger.info(f"After location filtering: {len(filtered_jobs)} jobs")
        
        logger.info(f"Filtering complete: {original_count} -> {len(filtered_jobs)} jobs")
        return filtered_jobs
        
    def filter_jobs_with_debug(self, jobs: List[Dict[str, str]]) -> tuple:
        """
        Apply all filters to a list of jobs with debug information.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Tuple of (filtered_jobs, debug_info)
        """
        if not jobs:
            return [], []
            
        debug_info = []
        
        # First, add all jobs to debug info with initial status
        for job in jobs:
            debug_job = job.copy()
            debug_job['status'] = 'INITIAL'
            debug_job['filter_reason'] = 'Initial job'
            debug_info.append(debug_job)
        
        # Apply filters in sequence with tracking
        current_jobs = jobs.copy()
        
        # Remove duplicates
        if self.options.get('remove_duplicates', True):
            current_jobs, duplicate_info = self._remove_duplicates_with_debug(current_jobs)
            # Update debug info for duplicates
            for job_info in duplicate_info:
                # Find matching job in debug_info and update
                for debug_job in debug_info:
                    if (debug_job.get('title') == job_info['title'] and 
                        debug_job.get('url') == job_info['url']):
                        if job_info['is_duplicate']:
                            debug_job['status'] = 'FILTERED_OUT'
                            debug_job['filter_reason'] = 'Duplicate job'
                        else:
                            debug_job['status'] = 'KEPT'
                            debug_job['filter_reason'] = 'Unique job'
                        break
            logger.info(f"After duplicate removal: {len(current_jobs)} jobs")
            
        # Apply keyword filters
        current_jobs, keyword_info = self._apply_keyword_filters_with_debug(current_jobs)
        # Update debug info for keywords
        for job_info in keyword_info:
            for debug_job in debug_info:
                if (debug_job.get('title') == job_info['title'] and 
                    debug_job.get('url') == job_info['url']):
                    if job_info['filtered_out']:
                        debug_job['status'] = 'FILTERED_OUT'
                        debug_job['filter_reason'] = job_info['reason']
                    elif debug_job['status'] == 'INITIAL':
                        debug_job['status'] = 'KEPT'
                        debug_job['filter_reason'] = 'Passed keyword filters'
                    break
        logger.info(f"After keyword filtering: {len(current_jobs)} jobs")
        
        # Apply salary filters
        current_jobs, salary_info = self._apply_salary_filters_with_debug(current_jobs)
        # Update debug info for salary
        for job_info in salary_info:
            for debug_job in debug_info:
                if (debug_job.get('title') == job_info['title'] and 
                    debug_job.get('url') == job_info['url']):
                    if job_info['filtered_out']:
                        debug_job['status'] = 'FILTERED_OUT'
                        debug_job['filter_reason'] = job_info['reason']
                    elif debug_job['status'] == 'KEPT' or debug_job['status'] == 'INITIAL':
                        debug_job['status'] = 'KEPT'
                        if debug_job['filter_reason'] in ['Initial job', 'Unique job', 'Passed keyword filters']:
                            debug_job['filter_reason'] = 'Passed all filters'
                    break
        logger.info(f"After salary filtering: {len(current_jobs)} jobs")
        
        logger.info(f"Filtering complete: {len(jobs)} -> {len(current_jobs)} jobs")
        return current_jobs, debug_info
        
    def _remove_duplicates(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Remove duplicate jobs based on configured fields.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of jobs with duplicates removed
        """
        unique_jobs = []
        seen_hashes = set()
        
        for job in jobs:
            # Create hash based on duplicate_fields
            hash_string = ""
            for field in self.duplicate_fields:
                value = job.get(field, '').strip().lower()
                # Normalize common variations
                value = re.sub(r'[^\w\s]', '', value)  # Remove punctuation
                value = re.sub(r'\s+', ' ', value)     # Normalize whitespace
                hash_string += value
                
            job_hash = hashlib.md5(hash_string.encode('utf-8')).hexdigest()
            
            if job_hash not in seen_hashes:
                seen_hashes.add(job_hash)
                unique_jobs.append(job)
            else:
                logger.debug(f"Duplicate job removed: {job.get('title', '')} at {job.get('company', '')}")
                
        return unique_jobs
        
    def _remove_duplicates_with_debug(self, jobs: List[Dict[str, str]]) -> tuple:
        """
        Remove duplicate jobs with debug information.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Tuple of (unique_jobs, debug_info)
        """
        unique_jobs = []
        seen_hashes = set()
        debug_info = []
        
        for job in jobs:
            # Create hash based on duplicate_fields
            hash_string = ""
            for field in self.duplicate_fields:
                value = job.get(field, '').strip().lower()
                # Normalize common variations
                value = re.sub(r'[^\w\s]', '', value)  # Remove punctuation
                value = re.sub(r'\s+', ' ', value)     # Normalize whitespace
                hash_string += value
                
            job_hash = hashlib.md5(hash_string.encode('utf-8')).hexdigest()
            
            job_debug = {
                'title': job.get('title', ''),
                'url': job.get('url', ''),
                'is_duplicate': job_hash in seen_hashes
            }
            
            if job_hash not in seen_hashes:
                seen_hashes.add(job_hash)
                unique_jobs.append(job)
                logger.debug(f"Job kept: {job.get('title', '')} at {job.get('company', '')}")
            else:
                logger.debug(f"Duplicate job removed: {job.get('title', '')} at {job.get('company', '')}")
                
            debug_info.append(job_debug)
                
        return unique_jobs, debug_info
        
    def _apply_keyword_filters(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Apply include/exclude keyword filters.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of filtered jobs
        """
        if not self.include_keywords and not self.exclude_keywords:
            return jobs
            
        filtered_jobs = []
        
        for job in jobs:
            # Combine all job text for searching
            job_text = self._get_job_text(job).lower()
            
            # Check include keywords
            if self.include_keywords:
                has_include = any(keyword in job_text for keyword in self.include_keywords)
                if not has_include:
                    logger.debug(f"Job excluded (missing include keywords): {job.get('title', '')}")
                    continue
                    
            # Check exclude keywords
            if self.exclude_keywords:
                has_exclude = any(keyword in job_text for keyword in self.exclude_keywords)
                if has_exclude:
                    logger.debug(f"Job excluded (contains exclude keyword): {job.get('title', '')}")
                    continue
                    
            filtered_jobs.append(job)
            
        return filtered_jobs
        
    def _apply_keyword_filters_with_debug(self, jobs: List[Dict[str, str]]) -> tuple:
        """
        Apply include/exclude keyword filters with debug information.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Tuple of (filtered_jobs, debug_info)
        """
        if not self.include_keywords and not self.exclude_keywords:
            debug_info = [{'title': job.get('title', ''), 'url': job.get('url', ''), 
                         'filtered_out': False, 'reason': 'No keyword filters'} for job in jobs]
            return jobs, debug_info
            
        filtered_jobs = []
        debug_info = []
        
        for job in jobs:
            # Combine all job text for searching
            job_text = self._get_job_text(job).lower()
            job_debug = {
                'title': job.get('title', ''),
                'url': job.get('url', ''),
                'filtered_out': False,
                'reason': 'Passed keyword filters'
            }
            
            # Check include keywords
            if self.include_keywords:
                matching_includes = [kw for kw in self.include_keywords if kw in job_text]
                if not matching_includes:
                    job_debug['filtered_out'] = True
                    job_debug['reason'] = f'Missing required keywords: {self.include_keywords}'
                    logger.debug(f"Job excluded (missing include keywords): {job.get('title', '')}")
                    debug_info.append(job_debug)
                    continue
                else:
                    job_debug['reason'] = f'Contains required keywords: {matching_includes}'
                    
            # Check exclude keywords
            if self.exclude_keywords:
                matching_excludes = [kw for kw in self.exclude_keywords if kw in job_text]
                if matching_excludes:
                    job_debug['filtered_out'] = True
                    job_debug['reason'] = f'Contains excluded keywords: {matching_excludes}'
                    logger.debug(f"Job excluded (contains exclude keyword): {job.get('title', '')}")
                    debug_info.append(job_debug)
                    continue
                    
            filtered_jobs.append(job)
            debug_info.append(job_debug)
            
        return filtered_jobs, debug_info
        
    def _get_job_text(self, job: Dict[str, str]) -> str:
        """
        Get all searchable text from a job.
        
        Args:
            job: Job dictionary
            
        Returns:
            Combined job text for searching
        """
        text_fields = ['title', 'company', 'description', 'location']
        job_text = []
        
        for field in text_fields:
            value = job.get(field, '')
            if value:
                job_text.append(str(value))
                
        return ' '.join(job_text)
        
    def _apply_salary_filters(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Apply salary range filters.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of filtered jobs
        """
        if not self.min_salary and not self.max_salary:
            return jobs
            
        filtered_jobs = []
        
        for job in jobs:
            salary_text = job.get('salary', '')
            if not salary_text:
                # If no salary info, keep the job (don't filter out)
                filtered_jobs.append(job)
                continue
                
            salary_value = self._extract_salary_value(salary_text)
            if salary_value is None:
                # If can't parse salary, keep the job
                filtered_jobs.append(job)
                continue
                
            # Apply min/max filters
            if self.min_salary and salary_value < self.min_salary:
                logger.debug(f"Job excluded (salary too low): {job.get('title', '')} - {salary_text}")
                continue
                
            if self.max_salary and salary_value > self.max_salary:
                logger.debug(f"Job excluded (salary too high): {job.get('title', '')} - {salary_text}")
                continue
                
            filtered_jobs.append(job)
            
        return filtered_jobs
        
    def _apply_salary_filters_with_debug(self, jobs: List[Dict[str, str]]) -> tuple:
        """
        Apply salary range filters with debug information.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Tuple of (filtered_jobs, debug_info)
        """
        if not self.min_salary and not self.max_salary:
            debug_info = [{'title': job.get('title', ''), 'url': job.get('url', ''), 
                         'filtered_out': False, 'reason': 'No salary filters'} for job in jobs]
            return jobs, debug_info
            
        filtered_jobs = []
        debug_info = []
        
        for job in jobs:
            salary_text = job.get('salary', '')
            job_debug = {
                'title': job.get('title', ''),
                'url': job.get('url', ''),
                'filtered_out': False,
                'reason': 'Passed salary filters'
            }
            
            if not salary_text:
                # If no salary info, keep the job (don't filter out)
                job_debug['reason'] = 'No salary information available'
                filtered_jobs.append(job)
                debug_info.append(job_debug)
                continue
                
            salary_value = self._extract_salary_value(salary_text)
            if salary_value is None:
                # If can't parse salary, keep the job
                job_debug['reason'] = f'Could not parse salary: {salary_text}'
                filtered_jobs.append(job)
                debug_info.append(job_debug)
                continue
                
            # Apply min/max filters
            if self.min_salary and salary_value < self.min_salary:
                job_debug['filtered_out'] = True
                job_debug['reason'] = f'Salary too low: {salary_value} < {self.min_salary}'
                logger.debug(f"Job excluded (salary too low): {job.get('title', '')} - {salary_text}")
                debug_info.append(job_debug)
                continue
                
            if self.max_salary and salary_value > self.max_salary:
                job_debug['filtered_out'] = True
                job_debug['reason'] = f'Salary too high: {salary_value} > {self.max_salary}'
                logger.debug(f"Job excluded (salary too high): {job.get('title', '')} - {salary_text}")
                debug_info.append(job_debug)
                continue
                
            job_debug['reason'] = f'Salary within range: {salary_value}'
            filtered_jobs.append(job)
            debug_info.append(job_debug)
            
        return filtered_jobs, debug_info
        
    def _extract_salary_value(self, salary_text: str) -> float:
        """
        Extract numeric salary value from text.
        
        Args:
            salary_text: Salary text to parse
            
        Returns:
            Numeric salary value or None if can't parse
        """
        if not salary_text:
            return None
            
        # Remove spaces and normalize
        salary_text = re.sub(r'\s+', '', salary_text.lower())
        
        # Patterns for different salary formats
        patterns = [
            # Annual salary: "45000€" or "45k€"
            (r'(\d+)k?€?(?:par|/)(?:an|année)', lambda m: float(m.group(1)) * (1000 if 'k' in m.group(0) else 1)),
            # Monthly salary: "3500€/mois"
            (r'(\d+)€?(?:par|/)(?:mois|month)', lambda m: float(m.group(1)) * 12),
            # Simple number with k: "45k"
            (r'(\d+)k€?$', lambda m: float(m.group(1)) * 1000),
            # Simple number: "45000"
            (r'(\d+)€?$', lambda m: float(m.group(1))),
        ]
        
        for pattern, converter in patterns:
            match = re.search(pattern, salary_text)
            if match:
                try:
                    return converter(match)
                except (ValueError, TypeError):
                    continue
                    
        return None
        
    def _apply_location_filters(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Apply location-based filters.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of filtered jobs
        """
        # For now, just return all jobs
        # Location filtering can be added here if needed
        return jobs
        
    def get_filter_stats(self, original_jobs: List[Dict[str, str]], 
                        filtered_jobs: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Get statistics about filtering results.
        
        Args:
            original_jobs: Original job list
            filtered_jobs: Filtered job list
            
        Returns:
            Dictionary with filtering statistics
        """
        stats = {
            'original_count': len(original_jobs),
            'filtered_count': len(filtered_jobs),
            'removed_count': len(original_jobs) - len(filtered_jobs),
            'removal_percentage': 0.0
        }
        
        if len(original_jobs) > 0:
            stats['removal_percentage'] = (stats['removed_count'] / len(original_jobs)) * 100
            
        return stats


class HistoryManager:
    """
    Manages job history to track seen offers.
    """
    
    def __init__(self, history_file: str):
        """
        Initialize history manager.
        
        Args:
            history_file: Path to history file
        """
        self.history_file = history_file
        self.seen_jobs = self._load_history()
        
    def _load_history(self) -> Set[str]:
        """
        Load job history from file.
        
        Returns:
            Set of job hashes
        """
        seen = set()
        try:
            import csv
            import os
            
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    next(reader, None)  # Skip header
                    for row in reader:
                        if len(row) > 0:
                            seen.add(row[0])
                            
            logger.info(f"Loaded {len(seen)} seen jobs from history")
            
        except Exception as e:
            logger.warning(f"Error loading history: {e}")
            
        return seen
        
    def _save_history(self):
        """Save job history to file."""
        try:
            import csv
            import os
            
            os.makedirs(os.path.dirname(self.history_file), exist_ok=True)
            
            with open(self.history_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['job_hash', 'timestamp'])
                
                from datetime import datetime
                timestamp = datetime.now().isoformat()
                
                for job_hash in self.seen_jobs:
                    writer.writerow([job_hash, timestamp])
                    
        except Exception as e:
            logger.error(f"Error saving history: {e}")
            
    def is_job_seen(self, job: Dict[str, str]) -> bool:
        """
        Check if a job has been seen before.
        
        Args:
            job: Job dictionary
            
        Returns:
            True if job was seen before
        """
        job_hash = self._get_job_hash(job)
        return job_hash in self.seen_jobs
        
    def mark_job_seen(self, job: Dict[str, str]):
        """
        Mark a job as seen.
        
        Args:
            job: Job dictionary
        """
        job_hash = self._get_job_hash(job)
        self.seen_jobs.add(job_hash)
        
    def filter_new_jobs(self, jobs: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Filter out jobs that have been seen before.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of new jobs
        """
        new_jobs = []
        
        for job in jobs:
            if not self.is_job_seen(job):
                new_jobs.append(job)
                self.mark_job_seen(job)
            else:
                logger.debug(f"Job already seen: {job.get('title', '')} at {job.get('company', '')}")
                
        # Save updated history
        self._save_history()
        
        logger.info(f"History filtering: {len(jobs)} -> {len(new_jobs)} new jobs")
        return new_jobs
        
    def _get_job_hash(self, job: Dict[str, str]) -> str:
        """
        Generate a unique hash for a job.
        
        Args:
            job: Job dictionary
            
        Returns:
            Job hash string
        """
        # Use title, company, and URL for uniqueness
        hash_data = f"{job.get('title', '')}{job.get('company', '')}{job.get('url', '')}"
        return hashlib.md5(hash_data.encode('utf-8')).hexdigest()
/**
 * JavaScript for Job Search Web Interface
 */

// Global variables
let searchQueue = [];
let currentJobs = [];
let runningSearchIds = [];
let savedFilters = [];

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Load default exclude keywords
    setDefaultExcludeKeywords();
    
    // Load saved filters
    loadSavedFilters();
    
    // Set up event listeners
    setupEventListeners();
    
    // Load existing searches
    loadSearchHistory();
    
    // Auto-refresh running searches every 5 seconds
    setInterval(checkRunningSearches, 5000);
});

function setupEventListeners() {
    // Enter key on keyword inputs
    document.getElementById('includeKeywordInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            addKeyword('include');
        }
    });
    
    document.getElementById('excludeKeywordInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            addKeyword('exclude');
        }
    });
    
    // Show duplicates checkbox
    document.getElementById('showDuplicates').addEventListener('change', function() {
        loadAllJobs();
    });
    
    // Enter key on main form
    document.getElementById('searchForm').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            startSingleSearch();
        }
    });
}

function setDefaultExcludeKeywords() {
    const defaultExcludeKeywords = ['junior', 'stage', 'alternance', 'débutant'];
    defaultExcludeKeywords.forEach(keyword => {
        addKeywordToList('exclude', keyword);
    });
}

function addKeyword(type) {
    const inputId = type === 'include' ? 'includeKeywordInput' : 'excludeKeywordInput';
    const input = document.getElementById(inputId);
    const keyword = input.value.trim();
    
    if (keyword) {
        addKeywordToList(type, keyword);
        input.value = '';
    }
}

function addKeywordToList(type, keyword) {
    const containerId = type === 'include' ? 'includeKeywords' : 'excludeKeywords';
    const container = document.getElementById(containerId);
    
    // Check if keyword already exists
    const existing = container.querySelector(`[data-keyword="${keyword}"]`);
    if (existing) return;
    
    const badge = document.createElement('span');
    badge.className = `badge bg-${type === 'include' ? 'success' : 'danger'} me-2 mb-2`;
    badge.setAttribute('data-keyword', keyword);
    badge.innerHTML = `
        ${keyword}
        <button type="button" class="btn-close btn-close-white ms-2" 
                onclick="removeKeyword('${type}', '${keyword}')" 
                style="font-size: 0.7em;"></button>
    `;
    
    container.appendChild(badge);
}

function removeKeyword(type, keyword) {
    const containerId = type === 'include' ? 'includeKeywords' : 'excludeKeywords';
    const container = document.getElementById(containerId);
    const badge = container.querySelector(`[data-keyword="${keyword}"]`);
    if (badge) {
        badge.remove();
    }
}

function getKeywordsList(type) {
    const containerId = type === 'include' ? 'includeKeywords' : 'excludeKeywords';
    const container = document.getElementById(containerId);
    const badges = container.querySelectorAll('[data-keyword]');
    return Array.from(badges).map(badge => badge.getAttribute('data-keyword'));
}

function getCurrentSearchConfig() {
    return {
        keywords: document.getElementById('keywords').value.trim(),
        location: document.getElementById('location').value.trim(),
        contract_type: document.getElementById('contractType').value,
        include_keywords: getKeywordsList('include'),
        exclude_keywords: getKeywordsList('exclude'),
        max_results: parseInt(document.getElementById('maxResults').value) || 20
    };
}

function startSingleSearch() {
    const config = getCurrentSearchConfig();
    
    if (!config.keywords) {
        showAlert('Veuillez saisir des mots-clés pour la recherche.', 'warning');
        return;
    }
    
    showLoading('Lancement de la recherche...');
    
    fetch('/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            runningSearchIds.push(data.search_id);
            updateRunningSearchesDisplay();
            showAlert('Recherche lancée avec succès!', 'success');
        } else {
            showAlert('Erreur: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('Erreur lors du lancement de la recherche: ' + error, 'danger');
    });
}

function addToQueue() {
    const config = getCurrentSearchConfig();
    
    if (!config.keywords) {
        showAlert('Veuillez saisir des mots-clés pour la recherche.', 'warning');
        return;
    }
    
    searchQueue.push(config);
    updateQueueDisplay();
    showAlert('Recherche ajoutée à la file!', 'info');
}

function removeFromQueue(index) {
    searchQueue.splice(index, 1);
    updateQueueDisplay();
}

function clearQueue() {
    searchQueue = [];
    updateQueueDisplay();
}

function updateQueueDisplay() {
    const container = document.getElementById('searchQueue');
    const countSpan = document.getElementById('queueCount');
    const batchBtn = document.getElementById('batchSearchBtn');
    
    countSpan.textContent = searchQueue.length;
    
    if (searchQueue.length === 0) {
        container.innerHTML = '<p class="text-muted text-center">Aucune recherche en file</p>';
        batchBtn.disabled = true;
    } else {
        batchBtn.disabled = false;
        
        let html = '';
        searchQueue.forEach((config, index) => {
            html += `
                <div class="d-flex justify-content-between align-items-center mb-2 p-2 bg-light rounded">
                    <div class="flex-grow-1">
                        <strong>${config.keywords}</strong> - ${config.location}
                        <br><small class="text-muted">${config.include_keywords.length} inclus, ${config.exclude_keywords.length} exclus</small>
                    </div>
                    <button class="btn btn-sm btn-outline-danger" onclick="removeFromQueue(${index})">
                        <i class="bi bi-trash"></i>
                    </button>
                </div>
            `;
        });
        container.innerHTML = html;
    }
}

function startBatchSearch() {
    if (searchQueue.length === 0) {
        showAlert('Aucune recherche dans la file.', 'warning');
        return;
    }
    
    showLoading(`Lancement de ${searchQueue.length} recherches...`);
    
    fetch('/api/batch-search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ searches: searchQueue })
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            runningSearchIds = runningSearchIds.concat(data.search_ids);
            updateRunningSearchesDisplay();
            
            // Clear queue
            searchQueue = [];
            updateQueueDisplay();
            
            showAlert(`${data.search_ids.length} recherches lancées avec succès!`, 'success');
        } else {
            showAlert('Erreur: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('Erreur lors du lancement des recherches: ' + error, 'danger');
    });
}

function checkRunningSearches() {
    if (runningSearchIds.length === 0) return;
    
    runningSearchIds.forEach(searchId => {
        fetch(`/api/search/${searchId}/status`)
            .then(response => response.json())
            .then(search => {
                if (search.status === 'completed' || search.status === 'error') {
                    runningSearchIds = runningSearchIds.filter(id => id !== searchId);
                    updateRunningSearchesDisplay();
                    
                    if (search.status === 'completed') {
                        showAlert(`Recherche terminée: ${search.filtered_jobs} offres trouvées`, 'success');
                        loadAllJobs();
                        loadSearchHistory();
                    } else {
                        showAlert(`Recherche échouée: ${search.error_message}`, 'danger');
                    }
                }
            })
            .catch(error => console.error('Error checking search status:', error));
    });
}

function updateRunningSearchesDisplay() {
    const container = document.getElementById('runningSearches');
    
    if (runningSearchIds.length === 0) {
        container.innerHTML = '';
        return;
    }
    
    let html = '<div class="alert alert-info"><i class="bi bi-hourglass-split"></i> <strong>Recherches en cours:</strong> ';
    html += runningSearchIds.map(id => `#${id}`).join(', ');
    html += '</div>';
    
    container.innerHTML = html;
}

function loadAllJobs() {
    const includeDuplicates = document.getElementById('showDuplicates').checked;
    
    fetch(`/api/jobs?include_duplicates=${includeDuplicates}`)
        .then(response => response.json())
        .then(jobs => {
            currentJobs = jobs;
            displayJobs(jobs);
            updateResultsCount(jobs.length);
        })
        .catch(error => console.error('Error loading jobs:', error));
}

function displayJobs(jobs) {
    const tbody = document.getElementById('jobsTableBody');
    
    if (jobs.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center text-muted">
                    Aucune offre d'emploi trouvée.
                </td>
            </tr>
        `;
        return;
    }
    
    let html = '';
    jobs.forEach(job => {
        const duplicateClass = job.is_duplicate ? 'table-warning' : '';
        html += `
            <tr class="${duplicateClass}">
                <td>
                    <strong>${escapeHtml(job.title)}</strong>
                    ${job.is_duplicate ? '<i class="bi bi-layers text-warning ms-1" title="Doublon"></i>' : ''}
                </td>
                <td>${escapeHtml(job.company || '-')}</td>
                <td>${escapeHtml(job.location || '-')}</td>
                <td>${escapeHtml(job.salary || '-')}</td>
                <td>
                    <span class="badge bg-secondary">${job.contract_type || '-'}</span>
                    ${job.remote === 'Oui' ? '<i class="bi bi-house text-success ms-1" title="Télétravail"></i>' : ''}
                </td>
                <td><span class="badge bg-primary">${job.site}</span></td>
                <td>
                    <div class="btn-group btn-group-sm">
                        <button class="btn btn-outline-primary" onclick="showJobDetails(${job.id})" title="Détails">
                            <i class="bi bi-eye"></i>
                        </button>
                        ${job.url ? `<a href="${escapeHtml(job.url)}" target="_blank" class="btn btn-outline-success" title="Voir l'offre"><i class="bi bi-box-arrow-up-right"></i></a>` : ''}
                    </div>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

function showJobDetails(jobId) {
    const job = currentJobs.find(j => j.id === jobId);
    if (!job) return;
    
    document.getElementById('jobModalTitle').textContent = job.title;
    document.getElementById('jobModalLink').href = job.url || '#';
    
    let html = `
        <div class="row">
            <div class="col-md-6">
                <h6>Informations générales</h6>
                <table class="table table-sm">
                    <tr><th>Entreprise:</th><td>${escapeHtml(job.company || '-')}</td></tr>
                    <tr><th>Lieu:</th><td>${escapeHtml(job.location || '-')}</td></tr>
                    <tr><th>Salaire:</th><td>${escapeHtml(job.salary || '-')}</td></tr>
                    <tr><th>Type de contrat:</th><td>${escapeHtml(job.contract_type || '-')}</td></tr>
                    <tr><th>Télétravail:</th><td>${job.remote || 'Non'}</td></tr>
                    <tr><th>Site source:</th><td><span class="badge bg-primary">${job.site}</span></td></tr>
                </table>
            </div>
            <div class="col-md-6">
                <h6>Métadonnées</h6>
                <table class="table table-sm">
                    <tr><th>Date publication:</th><td>${escapeHtml(job.date_publication || '-')}</td></tr>
                    <tr><th>Ajouté le:</th><td>${new Date(job.created_at).toLocaleString('fr-FR')}</td></tr>
                    <tr><th>Doublon:</th><td>${job.is_duplicate ? '<span class="text-warning">Oui</span>' : 'Non'}</td></tr>
                </table>
            </div>
        </div>
    `;
    
    if (job.description) {
        html += `
            <div class="mt-3">
                <h6>Description</h6>
                <div class="border rounded p-3 bg-light" style="max-height: 200px; overflow-y: auto;">
                    ${escapeHtml(job.description)}
                </div>
            </div>
        `;
    }
    
    document.getElementById('jobModalBody').innerHTML = html;
    new bootstrap.Modal(document.getElementById('jobModal')).show();
}

function updateResultsCount(count) {
    document.getElementById('resultsCount').textContent = count;
}

function detectDuplicates() {
    showLoading('Détection des doublons...');
    
    fetch('/api/duplicates/detect', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showAlert(`${data.duplicates_found} doublons détectés`, 'info');
            loadAllJobs();
        } else {
            showAlert('Erreur: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('Erreur lors de la détection des doublons: ' + error, 'danger');
    });
}

function exportJobs(format) {
    if (currentJobs.length === 0) {
        showAlert('Aucun emploi à exporter.', 'warning');
        return;
    }
    
    const includeDuplicates = document.getElementById('showDuplicates').checked;
    
    showLoading('Préparation de l\'export...');
    
    fetch(`/api/export/${format}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            search_ids: [], // Export all
            include_duplicates: includeDuplicates
        })
    })
    .then(response => {
        hideLoading();
        if (response.ok) {
            return response.blob().then(blob => {
                // Create download link
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `jobs_export.${format}`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                showAlert(`Export ${format.toUpperCase()} téléchargé avec succès!`, 'success');
            });
        } else {
            return response.json().then(data => {
                showAlert('Erreur d\'export: ' + data.error, 'danger');
            });
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('Erreur lors de l\'export: ' + error, 'danger');
    });
}

function loadSearchHistory() {
    fetch('/api/searches')
        .then(response => response.json())
        .then(data => {
            displaySearchHistory(data.searches);
        })
        .catch(error => console.error('Error loading search history:', error));
}

function displaySearchHistory(searches) {
    const container = document.getElementById('searchHistory');
    
    if (searches.length === 0) {
        container.innerHTML = '<p class="text-muted">Aucune recherche effectuée.</p>';
        return;
    }
    
    let html = '';
    searches.forEach(search => {
        const statusBadge = getStatusBadge(search.status);
        const date = new Date(search.created_at).toLocaleString('fr-FR');
        
        html += `
            <div class="card mb-2">
                <div class="card-body py-2">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <strong>${escapeHtml(search.keywords)}</strong> - ${escapeHtml(search.location)}
                            ${statusBadge}
                        </div>
                        <div class="text-muted small">
                            ${date}
                            ${search.status === 'completed' ? ` - ${search.filtered_jobs} offres` : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

function getStatusBadge(status) {
    const badges = {
        'pending': '<span class="badge bg-secondary">En attente</span>',
        'running': '<span class="badge bg-primary">En cours</span>',
        'completed': '<span class="badge bg-success">Terminé</span>',
        'error': '<span class="badge bg-danger">Erreur</span>'
    };
    return badges[status] || '';
}

function loadSavedFilters() {
    fetch('/api/saved-filters')
        .then(response => response.json())
        .then(filters => {
            savedFilters = filters;
            displaySavedFilters(filters);
        })
        .catch(error => console.error('Error loading saved filters:', error));
}

function displaySavedFilters(filters) {
    const container = document.getElementById('savedFilters');
    
    if (filters.length === 0) {
        container.innerHTML = '<p class="text-muted small">Aucun filtre sauvegardé.</p>';
        return;
    }
    
    let html = '';
    filters.forEach(filter => {
        html += `
            <div class="d-flex justify-content-between align-items-center mb-2 p-2 bg-light rounded">
                <div class="flex-grow-1" style="cursor: pointer;" onclick="loadFilter(${filter.id})">
                    <strong>${escapeHtml(filter.name)}</strong>
                    <br><small class="text-muted">${escapeHtml(filter.description || filter.keywords)}</small>
                </div>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteSavedFilter(${filter.id})">
                    <i class="bi bi-trash"></i>
                </button>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

function loadFilter(filterId) {
    const filter = savedFilters.find(f => f.id === filterId);
    if (!filter) return;
    
    // Clear existing keywords
    document.getElementById('includeKeywords').innerHTML = '';
    document.getElementById('excludeKeywords').innerHTML = '';
    
    // Load filter data
    document.getElementById('keywords').value = filter.keywords || '';
    document.getElementById('location').value = filter.location || '';
    document.getElementById('contractType').value = filter.contract_type || '';
    document.getElementById('maxResults').value = filter.max_results || 20;
    
    // Load keywords
    filter.include_keywords.forEach(keyword => addKeywordToList('include', keyword));
    filter.exclude_keywords.forEach(keyword => addKeywordToList('exclude', keyword));
    
    showAlert(`Filtre "${filter.name}" chargé!`, 'info');
}

function saveCurrentFilter() {
    new bootstrap.Modal(document.getElementById('saveFilterModal')).show();
}

function savePendingFilter() {
    const name = document.getElementById('filterName').value.trim();
    const description = document.getElementById('filterDescription').value.trim();
    
    if (!name) {
        showAlert('Veuillez saisir un nom pour le filtre.', 'warning');
        return;
    }
    
    const config = getCurrentSearchConfig();
    config.name = name;
    config.description = description;
    
    fetch('/api/saved-filters', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            bootstrap.Modal.getInstance(document.getElementById('saveFilterModal')).hide();
            document.getElementById('filterName').value = '';
            document.getElementById('filterDescription').value = '';
            loadSavedFilters();
            showAlert('Filtre sauvegardé avec succès!', 'success');
        } else {
            showAlert('Erreur: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        showAlert('Erreur lors de la sauvegarde: ' + error, 'danger');
    });
}

function deleteSavedFilter(filterId) {
    if (!confirm('Êtes-vous sûr de vouloir supprimer ce filtre?')) return;
    
    fetch(`/api/saved-filters/${filterId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            loadSavedFilters();
            showAlert('Filtre supprimé.', 'info');
        } else {
            showAlert('Erreur: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        showAlert('Erreur lors de la suppression: ' + error, 'danger');
    });
}

function loadStats() {
    fetch('/api/stats')
        .then(response => response.json())
        .then(stats => {
            displayStats(stats);
            // Switch to stats tab
            new bootstrap.Tab(document.getElementById('stats-tab')).show();
        })
        .catch(error => console.error('Error loading stats:', error));
}

function displayStats(stats) {
    const container = document.getElementById('statsContent');
    
    let html = `
        <div class="row">
            <div class="col-md-6">
                <div class="card bg-primary text-white mb-3">
                    <div class="card-body">
                        <h5>${stats.total_searches}</h5>
                        <p>Recherches totales</p>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card bg-success text-white mb-3">
                    <div class="card-body">
                        <h5>${stats.unique_jobs}</h5>
                        <p>Offres uniques</p>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="row">
            <div class="col-md-6">
                <div class="card bg-info text-white mb-3">
                    <div class="card-body">
                        <h5>${stats.total_jobs}</h5>
                        <p>Total offres (avec doublons)</p>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card bg-warning text-white mb-3">
                    <div class="card-body">
                        <h5>${stats.duplicates}</h5>
                        <p>Doublons détectés</p>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    if (stats.top_companies.length > 0) {
        html += `
            <div class="card mb-3">
                <div class="card-header"><h6>Top entreprises</h6></div>
                <div class="card-body">
                    <ul class="list-unstyled">
        `;
        stats.top_companies.forEach(company => {
            html += `<li>${escapeHtml(company.name)}: <span class="badge bg-secondary">${company.count}</span></li>`;
        });
        html += `</ul></div></div>`;
    }
    
    if (stats.jobs_by_site.length > 0) {
        html += `
            <div class="card mb-3">
                <div class="card-header"><h6>Offres par site</h6></div>
                <div class="card-body">
                    <ul class="list-unstyled">
        `;
        stats.jobs_by_site.forEach(site => {
            html += `<li><span class="badge bg-primary">${site.site}</span>: ${site.count} offres</li>`;
        });
        html += `</ul></div></div>`;
    }
    
    container.innerHTML = html;
}

// Utility functions
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alertDiv);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            bootstrap.Alert.getOrCreateInstance(alertDiv).close();
        }
    }, 5000);
}

function showLoading(text = 'Chargement...') {
    document.getElementById('loadingText').textContent = text;
    document.getElementById('loadingOverlay').classList.remove('d-none');
}

function hideLoading() {
    document.getElementById('loadingOverlay').classList.add('d-none');
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Load jobs on page load
setTimeout(loadAllJobs, 1000);
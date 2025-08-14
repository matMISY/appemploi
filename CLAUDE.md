# Job Search Aggregator - Context Claude

## Project Overview
This is a Python-based job search aggregation tool that scrapes multiple French job sites and applies custom filtering. The tool includes both a command-line interface and a modern web interface for easy management.

## Key Technical Details

### Core Scraper Architecture
- **Language**: Python 3.11+
- **Main Framework**: BeautifulSoup4 for HTML parsing, requests for HTTP
- **Anti-blocking**: fake_useragent, retry logic with tenacity, optimized delays (0.5-2s)
- **Parallel execution**: ThreadPoolExecutor for multi-site scraping
- **Data export**: CSV + Excel via pandas
- **Configuration**: External JSON files for easy modification

### Web Interface Architecture (NEW)
- **Backend**: Flask 3.0+ with SQLAlchemy ORM
- **Frontend**: Bootstrap 5 + JavaScript vanilla
- **Database**: SQLite local (data/jobs.db)
- **API**: REST endpoints for all operations
- **Real-time**: Background threading for searches

### Current Status - FULLY FUNCTIONAL ✅
- ✅ All core CLI features implemented and optimized (40x faster)
- ✅ Web interface fully functional with modern UI
- ✅ Both single and batch search capabilities
- ✅ Global deduplication across searches
- ✅ Saved filter configurations
- ✅ Real-time progress monitoring
- ✅ Export functionality (CSV/Excel)

## Project Structure
```
appemploi/
├── config/
│   ├── sites.json          # Site configurations (CSS selectors, URLs)
│   └── filters.json        # User search criteria and filtering rules
├── scrapers/               # Site-specific scrapers
│   ├── base_scraper.py     # Abstract base class with optimizations
│   ├── hellowork.py        # Working ✅ (optimized selectors)
│   ├── indeed.py           # Disabled (403 errors)
│   ├── monster.py          # Disabled (403 errors)  
│   └── optioncarriere.py   # Available but disabled
├── templates/              # Web interface templates
│   └── index.html          # Main web interface
├── static/                 # Web interface assets
│   ├── app.js              # Frontend JavaScript
│   └── style.css           # Custom CSS
├── data/                   # Output directory + SQLite DB
│   ├── jobs.db             # Web interface database
│   └── *.csv/*.xlsx        # Export files
├── web_app.py              # Flask web server (NEW)
├── database.py             # SQLAlchemy models (NEW)
├── main.py                 # CLI orchestration script
├── filters.py              # Filtering and deduplication system
├── utils.py                # Export utilities
├── README.md               # Complete documentation
├── GUIDE_FILTRES.md        # Filter configuration guide
└── INTERFACE_WEB.md        # Web interface documentation (NEW)
```

## Current Configuration (Working)
**Enabled Sites**: Hellowork only (others get 403 blocked)

**Active Search**: 
- Keywords: ["responsable méthodes", "industrialisation"]
- Location: "Toulouse" (not "Occitanie" - doesn't work)
- Contract: CDI
- Results: 7 relevant offers found including ALTEN, Expectra, Safran

## Key Learning Points

### Troubleshooting Lessons
1. **Location specificity**: Use city names ("Toulouse") instead of regions ("Occitanie")
2. **Keyword strategy**: Keep `search.keywords` broad, use `include_keywords` for filtering
3. **Deduplication**: Use title+URL hash, not title+company+location
4. **Site blocking**: Indeed/Monster return 403, focus on Hellowork
5. **CSS selectors**: Fixed Hellowork selectors to `.tw-flex.tw-flex-col`

### Configuration Strategy
- **search.keywords**: 2-3 broad terms sent to site search
- **include_keywords**: Specific terms for post-scraping filtering (can be empty [])
- **exclude_keywords**: Terms to eliminate unwanted offers
- **max_results_per_site**: 20 for normal use, 5-10 for testing

## Commands & Usage

### Web Interface (Recommended)
```bash
python3 web_app.py                 # Launch web interface
# Opens automatically at http://localhost:5000
```

### Command Line Interface
```bash
python3 main.py                    # Standard CLI run
python3 main.py --verbose          # Debug mode
python3 main.py --debug-filters    # Debug filtering reasons
python3 main.py --sequential       # Non-parallel (if blocked)
```

### Testing Configuration
```bash
python3 -c "import json; json.load(open('config/filters.json'))"  # Validate JSON
python3 test_optimized_scraper.py  # Test scraper performance
```

## File Locations
- **Configuration**: `config/filters.json` (main user config)
- **Site settings**: `config/sites.json` (technical selectors)
- **CLI Output**: `data/jobs_YYYYMMDD_HHMMSS.csv` and `.xlsx`
- **Web Database**: `data/jobs.db` (SQLite)
- **Documentation**: `README.md`, `GUIDE_FILTRES.md`, `INTERFACE_WEB.md`

## Known Issues & Workarounds
- Indeed/Monster: 403 Forbidden → Use Hellowork only
- Empty results: Check location (use cities) and broaden keywords
- Duplicates: Already fixed with title+URL deduplication
- Performance: Limit max_pages (1-3) and max_results_per_site (10-30)

## Usage Recommendations

### For Daily Use
1. **Start web interface**: `python3 web_app.py`
2. **Configure searches** via the web form
3. **Use batch mode** for multiple searches
4. **Save frequent configurations** as presets
5. **Export results** directly from the interface

### For Advanced Users
1. **CLI for automation**: `python3 main.py --verbose`
2. **Modify `config/filters.json`** for fine-tuning
3. **Refer to `GUIDE_FILTRES.md`** for advanced filtering
4. **Use `--debug-filters`** to understand filtering decisions

## Key Optimizations Made
- **40x performance improvement**: < 3s vs 120s+ previously
- **Precise CSS selectors**: `header:has(a[href*='/emplois/'])` vs generic `.tw-flex`
- **Disabled detail fetching**: Major speed boost by default
- **Optimized delays**: 0.5-2s vs 1-5s between requests
- **Smart deduplication**: Title+URL hash instead of multiple fields

## Important Notes for AI Context
- **Do NOT launch builds** (per user's CLAUDE.md instructions)
- **Two interfaces available**: Web (preferred) and CLI
- **Project is complete and optimized** - avoid unnecessary changes
- **Focus on usage help** rather than code modifications
- **Web interface is the primary method** for daily use
- **User prefers concise responses** and direct solutions
```markdown
# Changelog

All notable changes to this project will be documented in this file.

---

## v0.3.0 - Price Pipeline

### Added

- Historical price ingestion pipeline
- Incremental loading support
- Automatic append to existing datasets
- Dataset deduplication
- Automatic sorting before storage
- Validation for downloaded price data
- Progress logging during downloads

### Improved

- Production-style ETL architecture
- Separation of Provider and Pipeline responsibilities

---

## v0.2.0 - Universe Pipeline

### Added

- Universe ingestion pipeline
- NIFTY 500 CSV processing
- Company metadata generation
- Yahoo symbol generation
- Validation framework
- companies.parquet dataset

---

## v0.1.0 - Project Foundation

### Added

- Project structure
- Configuration module
- Shared logger
- Yahoo Finance provider
- Standardized market data schema
- Initial testing framework
```

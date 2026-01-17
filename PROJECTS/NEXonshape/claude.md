# NEXonshape - Onshape API Integration Tool

## Project Overview
- **Created**: 2025-11-13
- **Updated**: 2025-11-13
- **Purpose**: Python-based tool for interacting with the Onshape API to manage CAD documents, parts, assemblies, and metadata
- **Target User**: Engineers and developers needing programmatic access to Onshape CAD data
- **Current Status**: Initial project setup
- **Stack**: Python 3.x + Onshape API

## Project Scope

### What We're Building

**Core API Integration:**
- Authentication and API client setup
- Document management (create, read, update, delete)
- Part and assembly operations
- Metadata extraction and manipulation
- Version control integration

**Key Features:**
- RESTful API wrapper for Onshape
- Bulk operations support
- Export functionality (STEP, IGES, STL, etc.)
- BOM (Bill of Materials) extraction
- Property/metadata management
- Workspace and version management

### What We're NOT Building (Out of Scope)

- Full CAD modeling capabilities (use Onshape UI for this)
- 3D visualization/rendering
- Real-time collaboration features
- Custom CAD kernel

## Architecture Decisions

### Technology Stack

**Core Dependencies:**
```python
{
  "requests": "^2.31.0",      # HTTP client for API calls
  "python-dotenv": "^1.0.0",  # Environment variable management
  "pydantic": "^2.5.0",       # Data validation and settings
  "click": "^8.1.0",          # CLI interface (optional)
  "pytest": "^7.4.0",         # Testing framework
}
```

### API Authentication

Onshape uses OAuth 2.0 or API keys for authentication:
- **Access Keys**: For server-to-server integrations
- **Secret Keys**: Paired with access keys
- **Base URL**: `https://cad.onshape.com/api/v6/`

### Project Structure

```
NEXonshape/
├── src/
│   ├── __init__.py
│   ├── client.py           # Main API client
│   ├── auth.py             # Authentication handler
│   ├── models/             # Pydantic models for API responses
│   │   ├── __init__.py
│   │   ├── document.py
│   │   ├── part.py
│   │   └── assembly.py
│   ├── endpoints/          # API endpoint wrappers
│   │   ├── __init__.py
│   │   ├── documents.py
│   │   ├── parts.py
│   │   ├── assemblies.py
│   │   └── metadata.py
│   └── utils/              # Utility functions
│       ├── __init__.py
│       └── helpers.py
├── tests/                  # Test suite
│   ├── __init__.py
│   ├── test_client.py
│   ├── test_documents.py
│   └── fixtures/
├── examples/               # Usage examples
│   ├── basic_usage.py
│   ├── export_parts.py
│   └── extract_bom.py
├── docs/                   # Documentation
│   └── API_REFERENCE.md
├── .env.example            # Environment template
├── .gitignore
├── README.md
├── requirements.txt
├── setup.py
└── claude.md              # This file
```

## Onshape API Concepts

### Document Structure

Onshape organizes CAD data hierarchically:

```
Document
├── Workspace (main editable version)
├── Versions (saved snapshots)
│   └── Version 1, 2, 3...
└── Elements (tabs in the document)
    ├── Part Studios
    ├── Assemblies
    └── Drawings
```

### Key API Endpoints

**Documents:**
- `GET /documents` - List documents
- `POST /documents` - Create document
- `GET /documents/{did}` - Get document details
- `DELETE /documents/{did}` - Delete document

**Parts:**
- `GET /parts/d/{did}/[w|v]/{wvid}/e/{eid}` - Get parts from element
- `POST /parts/d/{did}/w/{wid}/e/{eid}` - Create part

**Metadata:**
- `GET /metadata/d/{did}/[w|v]/{wvid}/e/{eid}` - Get metadata
- `POST /metadata/d/{did}/[w|v]/{wvid}/e/{eid}` - Update metadata

**Export:**
- `POST /parts/d/{did}/[w|v]/{wvid}/e/{eid}/partid/{partid}/stl` - Export STL
- `POST /assemblies/d/{did}/[w|v]/{wvid}/e/{eid}/translations` - Export assembly

### URL Parameters

- `{did}` - Document ID
- `{wvid}` - Workspace or Version ID
- `{eid}` - Element ID (part studio, assembly)
- `{partid}` - Part ID

## Quick Reference

### Installation

```bash
# Clone or navigate to project
cd PROJECTS/NEXonshape

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your Onshape API keys
```

### Environment Variables

```bash
# .env file
ONSHAPE_ACCESS_KEY=your_access_key_here
ONSHAPE_SECRET_KEY=your_secret_key_here
ONSHAPE_BASE_URL=https://cad.onshape.com/api/v6
```

### Basic Usage

```python
from src.client import OnshapeClient

# Initialize client
client = OnshapeClient()

# List documents
documents = client.documents.list()

# Get document details
doc = client.documents.get(document_id="your_doc_id")

# Get parts from a part studio
parts = client.parts.list(
    document_id="did",
    workspace_id="wid",
    element_id="eid"
)

# Export part as STL
stl_data = client.parts.export_stl(
    document_id="did",
    workspace_id="wid",
    element_id="eid",
    part_id="partid"
)
```

## Development Workflow

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_client.py
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

## Use Cases

### 1. Bulk Export
Export multiple parts from a document to STEP format for manufacturing.

### 2. BOM Extraction
Extract Bill of Materials from assemblies for procurement.

### 3. Metadata Management
Programmatically update part properties (material, supplier, cost).

### 4. Version Control
Automate creation of named versions for release management.

### 5. Automated Documentation
Generate technical documentation from Onshape metadata.

## Onshape API Resources

### Official Documentation
- **API Reference**: https://cad.onshape.com/glassworks/explorer/
- **Developer Portal**: https://dev-portal.onshape.com/
- **API Keys**: https://dev-portal.onshape.com/keys

### Authentication Guide
1. Create API keys in Onshape Developer Portal
2. Store access key and secret key securely
3. Use HMAC-SHA256 signing for requests
4. Include required headers: `Authorization`, `Date`, `Content-Type`

### Rate Limits
- **Default**: 100 requests per 10 seconds
- **Burst**: Up to 300 requests
- Respect `X-Rate-Limit-*` headers in responses

## Key Technical Decisions

### Why Python?
- Rich ecosystem for API clients (requests, pydantic)
- Easy integration with data processing tools
- Excellent for automation and scripting
- Strong typing with type hints

### Why Pydantic?
- Automatic data validation
- Type safety for API responses
- Easy serialization/deserialization
- Self-documenting models

### Why Click (for CLI)?
- Simple command-line interface creation
- Automatic help generation
- Subcommand support for organized tooling

## Integration Notes

This tool is designed to be:
- **Standalone**: Can be used independently
- **Embeddable**: Import as library in other projects
- **CLI-friendly**: Optionally use via command line

## Best Practices

### API Client Design

1. **Connection Pooling**: Reuse HTTP connections
2. **Retry Logic**: Handle transient failures (429, 503)
3. **Caching**: Cache document metadata to reduce API calls
4. **Batch Operations**: Group multiple operations when possible
5. **Error Handling**: Provide clear error messages

### Security

1. **Never commit API keys** - Use environment variables
2. **Rotate keys regularly** - Update every 90 days
3. **Use minimal permissions** - Request only needed scopes
4. **HTTPS only** - Always use secure connections

## Future Enhancements

### Potential Features (Post-MVP)
- Webhook support for real-time updates
- GraphQL API integration (when available)
- Advanced caching layer with Redis
- Async/await support for concurrent operations
- CLI with rich terminal UI
- Configuration management for multiple Onshape instances

## Notes for Future AI Assistants

**Context for new sessions:**
1. This is a Python library for Onshape API integration
2. Focus on clean, well-documented API wrappers
3. All API keys should be managed via environment variables
4. Follow Onshape API best practices and rate limits
5. Prioritize error handling and retry logic
6. Write comprehensive tests for API interactions
7. Use Pydantic models for all API responses
8. Document all public methods with docstrings

**Common Tasks:**
- Adding new endpoint? Create wrapper in `src/endpoints/`
- New data model? Add Pydantic model in `src/models/`
- Testing API calls? Use pytest with fixtures for mocked responses
- Need examples? Add to `examples/` directory

**Getting Started:**
1. Set up Onshape developer account and API keys
2. Review Onshape API documentation
3. Implement basic authentication in `src/auth.py`
4. Create client wrapper in `src/client.py`
5. Add endpoint wrappers incrementally
6. Write tests for each endpoint
7. Create usage examples

## Current Status

**Completed:**
- ✅ Project structure created
- ✅ Documentation initialized

**Next Steps:**
1. Set up Python virtual environment
2. Create requirements.txt with dependencies
3. Implement authentication module
4. Create base API client
5. Add document endpoint wrappers
6. Write initial tests
7. Create basic usage examples

---

**Last Updated**: 2025-11-13
**Maintained By**: Active Claude Code sessions

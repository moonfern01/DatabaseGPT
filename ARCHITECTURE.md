# DatabaseGPT Architecture

## System Overview

DatabaseGPT is a three-tier web application:

1. **Presentation Layer**: React SPA with Material-UI
2. **Application Layer**: Django REST Framework API
3. **Data Layer**: PostgreSQL via NeonDB

```
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT BROWSER                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              React SPA (Vite + MUI)                   │  │
│  │   Home | Dashboard | DatabaseTester | Login           │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTPS
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                   BACKEND (Django REST)                      │
│  ┌─────────────┐ ┌─────────────┐ ┌───────────────┐         │
│  │    user/    │ │  databases/ │ │  llm_agent/   │         │
│  └─────────────┘ └─────────────┘ └───────────────┘         │
│                         │                                    │
│              ┌──────────┴──────────┐                        │
│              ▼                     ▼                        │
│       ┌─────────────┐      ┌─────────────┐                 │
│       │  Query      │      │    LLM      │                 │
│       │  Cache      │      │  Service    │                 │
│       └─────────────┘      └─────────────┘                 │
└────────────────────────────┬────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │   NeonDB    │     │   LLM APIs  │     │  In-Memory  │
  │ PostgreSQL  │     │  DeepSeek   │     │    Cache    │
  └─────────────┘     │   OpenAI    │     └─────────────┘
                      └─────────────┘
```

---

## Backend Architecture

### Directory Structure

```
backend/
├── backend/              # Django project config
│   ├── settings.py
│   └── urls.py
├── user/                 # Authentication
│   ├── models.py         # User, TokenUsage
│   └── views.py          # Login, Register
├── databases/            # Database management
│   ├── models.py         # ClientDatabase, Metadata
│   ├── views.py          # CRUD, Query endpoints
│   ├── services.py       # Connector, Extractor
│   └── query_cache.py    # LRU caching
├── llm_agent/            # LLM integration
│   ├── views.py          # SQL generation
│   └── services.py       # Provider abstraction
└── session/              # Chat sessions
    └── models.py         # Session, Message
```

### Django Apps

| App | Purpose |
|-----|---------|
| `user` | Authentication, token tracking |
| `databases` | Database connections, queries, caching |
| `llm_agent` | NL→SQL translation |
| `session` | Chat history |

---

## Frontend Architecture

### Component Structure

```
frontend/src/
├── pages/
│   ├── Home.jsx           # Chat interface
│   ├── Dashboard.jsx      # Statistics
│   ├── DatabaseTester.jsx # Database management
│   ├── Login.jsx
│   └── Register.jsx
├── components/
│   ├── Navbar.jsx
│   ├── ProviderSelector.jsx
│   └── database/
│       ├── QueryPanel.jsx
│       ├── SchemaPanel.jsx
│       ├── CacheStatsPanel.jsx
│       └── ...
└── api.js                 # Axios client
```

### DatabaseTester Tabs

| Tab | Component |
|-----|-----------|
| Connection | DatabaseConnectionForm |
| Schema | SchemaPanel |
| Relationships | RelationshipsPanel |
| Query | QueryPanel |
| Search | SearchPanel |
| ER Diagram | ERDiagramPanel |
| Cache | CacheStatsPanel |

---

## Query Cache Architecture

### Implementation (`query_cache.py`)

```python
class QueryCache:
    """LRU cache with TTL support"""
    
    def __init__(self, max_entries=100, default_ttl=300, max_size=50MB):
        self._cache = OrderedDict()  # Maintains LRU order
        self._lock = threading.Lock()  # Thread safety
        self.stats = CacheStats()
        self._database_keys = {}  # Per-database tracking
```

### Cache Flow

```
execute_query(request):
    │
    ├─► Is SELECT query?
    │      │
    │      ├─► NO: Execute directly, bypass cache
    │      │
    │      └─► YES: Check cache
    │             │
    │             ├─► HIT: Return cached result
    │             │
    │             └─► MISS: Execute → Store → Return
```

### Cache Key Generation

```python
def _generate_cache_key(database_id, query):
    normalized = ' '.join(query.lower().split())
    content = f"{database_id}:{normalized}"
    return hashlib.sha256(content.encode()).hexdigest()[:32]
```

### LRU Eviction

- Uses `OrderedDict` to maintain access order
- `move_to_end(key)` on cache hit
- Evicts oldest entry when capacity reached

### Statistics Tracked

| Metric | Description |
|--------|-------------|
| hits | Cache hits |
| misses | Cache misses |
| hit_rate_percent | Hit rate |
| evictions | LRU evictions |
| expirations | TTL expirations |
| total_size_mb | Memory usage |

---

## LLM Integration

### Provider Configuration

```python
LLM_PROVIDERS = {
    "deepseek": {
        "api_url": "https://api.deepseek.com",
        "model": "deepseek-chat"
    },
    "openai": {
        "api_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini"
    }
}
```

### NL→SQL Flow

1. Receive natural language query
2. Fetch database schema
3. Build prompt with context
4. Call LLM API
5. Extract and validate SQL
6. Return result

---

## Database Schema

### Models

```python
class ClientDatabase(models.Model):
    owner = ForeignKey(User)
    name = CharField()
    host = CharField()
    port = IntegerField()
    database_name = CharField()
    username = CharField()
    password = CharField()  # Encrypted
    connection_status = CharField()

class TableMetadata(models.Model):
    database = ForeignKey(ClientDatabase)
    name = CharField()
    description = TextField()
    row_count = IntegerField()

class ColumnMetadata(models.Model):
    table = ForeignKey(TableMetadata)
    name = CharField()
    data_type = CharField()
    is_nullable = BooleanField()
```

### Mock Data (E-commerce)

- **categories**: 10 product categories
- **customers**: 500 customers with loyalty points
- **products**: 200 products with inventory
- **employees**: 50 staff with hierarchy
- **orders**: 1,000 orders
- **order_items**: ~2,963 line items

---

## API Design

### REST Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/databases/databases/{id}/execute_query/` | Execute SQL |
| GET | `/api/databases/databases/{id}/cache_stats/` | Cache statistics |
| POST | `/api/databases/databases/{id}/clear_cache/` | Clear cache |
| POST | `/api/llm/generate-sql/` | NL→SQL |

### Authentication

- JWT tokens via SimpleJWT
- Access token: 15 min TTL
- Refresh token: 1 day TTL

---

## Security

1. **JWT Authentication**: Stateless tokens
2. **User Isolation**: Users see only their databases
3. **SQL Injection Prevention**: Parameterized queries
4. **Password Encryption**: Secure credential storage
5. **CORS**: Configured whitelist

---

## Performance

### Caching Strategy

| Layer | TTL | Purpose |
|-------|-----|---------|
| Query Cache | 5 min | SELECT results |
| Browser | Permanent | User preferences |

### Optimization

- B+ tree indexes on all query patterns
- LRU eviction prevents memory bloat
- Only SELECT queries cached

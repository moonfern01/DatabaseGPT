# DatabaseGPT

<div align="center">

![DatabaseGPT Logo](https://img.shields.io/badge/DatabaseGPT-AI--Powered%20Database%20Assistant-blueviolet?style=for-the-badge)

[![Python](https://img.shields.io/badge/Python-3.10+-3776ab?logo=python)](https://python.org)
[![Django](https://img.shields.io/badge/Django-4.2+-092e20?logo=django)](https://djangoproject.com)
[![React](https://img.shields.io/badge/React-18+-61dafb?logo=react)](https://reactjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-NeonDB-336791?logo=postgresql)](https://neon.tech)

**An intelligent database assistant that converts natural language to SQL using AI, with query result caching for performance optimization.**

</div>

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Technology Stack](#technology-stack)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Usage Guide](#usage-guide)
7. [API Reference](#api-reference)
8. [Database Schema](#database-schema)

---

## Overview

DatabaseGPT is a full-stack web application that serves as an intelligent interface between users and databases. It leverages Large Language Models (LLMs) to translate natural language queries into SQL, enabling users without SQL expertise to interact with databases effectively.

### Key Features

- **Natural Language to SQL**: Convert plain English questions into optimized SQL queries
- **Multi-Provider LLM Support**: Switch between DeepSeek (cost-effective) and OpenAI 
- **Query Result Caching**: LRU cache with TTL for improved performance
- **Schema Exploration**: Automatic metadata extraction and ER diagram generation
- **Non-Destructive Operations**: AI-generated queries are reviewed before execution

---

## Features

### Core Features

#### Multi-Database Connection Management
Connect and manage multiple PostgreSQL databases simultaneously with secure credential storage.

#### Schema Exploration
- Automatic metadata extraction
- AI-generated descriptions for tables and columns
- ER diagram generation using Mermaid.js

#### Query Execution
- Direct SQL execution with result caching
- Execution time tracking
- Comprehensive error handling

### LLM Provider Integration

| Provider | Model | Default |
|----------|-------|---------|
| DeepSeek | `deepseek-chat` | ✓ Yes |
| OpenAI | `gpt-4o-mini` | No |

Users can switch providers at any time via the UI toggle.

### Query Result Caching

In-memory LRU cache for query results:

- **LRU Eviction**: Least Recently Used policy
- **TTL Support**: 5-minute default expiration
- **Capacity**: 100 entries, 50MB max
- **Statistics**: Hit rate, memory usage, cached queries list
- **Per-Database Isolation**: Cache invalidation per database

---

## Technology Stack

### Backend
- **Framework**: Django 4.2+ with Django REST Framework
- **Authentication**: JWT via SimpleJWT
- **Database**: PostgreSQL (NeonDB)
- **LLM Client**: OpenAI SDK (works with DeepSeek)

### Frontend
- **Framework**: React 18+ with Vite
- **UI Library**: Material-UI (MUI)
- **Charts**: Recharts
- **Animations**: Framer Motion

---

## Installation

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL database (or NeonDB account)

### Backend Setup

```bash
# Clone repository
git clone https://github.com/yourusername/DatabaseGPT.git
cd DatabaseGPT

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
cd backend
pip install -r requirements.txt

# Run migrations
python manage.py migrate
```

### Frontend Setup

```bash
cd frontend
npm install
```

### Mock Data Setup

```bash
cd backend/mock_data
python setup_mock_data.py --all
```

This creates ~4,700 records across 6 tables with B+ tree indexes.

---

## Configuration

Create `.env.local` in project root:

```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/database?sslmode=require

# LLM API Keys
DEEPSEEK_API_KEY=sk-your-deepseek-key
OPENAI_API_KEY=sk-your-openai-key

# Django
DEBUG=True
SECRET_KEY=your-secret-key
```

---

## Usage Guide

### Start the Application

```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate
python manage.py runserver

# Terminal 2: Frontend
cd frontend
npm run dev
```

Access at `http://localhost:5173`

### Using the Interface

1. **Add Database**: Connect to your PostgreSQL database
2. **Natural Language Queries**: Ask questions in plain English on the Home page
3. **Schema Explorer**: View tables, columns, and relationships
4. **Query Execution**: Run SQL directly with caching enabled
5. **Cache Tab**: Monitor cache statistics and clear if needed

---

## API Reference

### Authentication

```http
POST /api/user/login/
POST /api/user/register/
POST /api/user/token/refresh/
```

### Database Operations

```http
GET    /api/databases/databases/           # List databases
POST   /api/databases/databases/           # Create connection
POST   /api/databases/databases/{id}/execute_query/
POST   /api/databases/databases/{id}/extract_metadata/
GET    /api/databases/databases/{id}/schema/
```

### Cache Operations

```http
GET    /api/databases/databases/{id}/cache_stats/
POST   /api/databases/databases/{id}/clear_cache/
```

### LLM Operations

```http
POST   /api/llm/generate-sql/
```

---

## Database Schema

### Mock Data Tables

| Table | Records | Description |
|-------|---------|-------------|
| categories | 10 | Product categories |
| customers | 500 | Customer data with loyalty tracking |
| products | 200 | Product catalog |
| employees | 50 | Staff with department hierarchy |
| orders | 1,000 | Order transactions |
| order_items | ~2,963 | Line items |

### B+ Tree Indexes

Optimized indexes for common query patterns:
- `idx_customers_name` - Name search
- `idx_orders_customer` - Order history
- `idx_orders_date` - Date filtering
- `idx_products_category` - Category browsing

---

## Contributing

Contributions welcome! Please submit pull requests to the main branch.

---

## License

MIT License

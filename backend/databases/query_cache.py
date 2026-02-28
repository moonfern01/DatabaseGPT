"""
Query Result Cache

Provides in-memory LRU caching for query results with configurable TTL.
Includes cache statistics for performance monitoring.

Key features for performance optimization:
- LRU eviction policy
- TTL-based expiration
- Query fingerprinting for cache keys
- Hit/miss statistics
- Memory usage tracking
"""

import hashlib
import json
import threading
import time
import sys
from datetime import datetime
from collections import OrderedDict
from typing import Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class CacheEntry:
    """Represents a single cache entry"""
    
    def __init__(self, key: str, value: Any, ttl_seconds: int = 300):
        self.key = key
        self.value = value
        self.created_at = time.time()
        self.last_accessed = time.time()
        self.expires_at = self.created_at + ttl_seconds
        self.access_count = 0
        self.size_bytes = self._estimate_size(value)
    
    def _estimate_size(self, obj) -> int:
        """Estimate the memory size of an object"""
        try:
            return sys.getsizeof(json.dumps(obj))
        except (TypeError, OverflowError):
            return sys.getsizeof(str(obj))
    
    def is_expired(self) -> bool:
        """Check if the entry has expired"""
        return time.time() > self.expires_at
    
    def touch(self):
        """Update last accessed time and access count"""
        self.last_accessed = time.time()
        self.access_count += 1


class CacheStats:
    """Tracks cache statistics"""
    
    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.expirations = 0
        self.entries_added = 0
        self.entries_removed = 0
        self.total_size_bytes = 0
        self.created_at = datetime.now()
        self._lock = threading.Lock()
    
    def record_hit(self):
        with self._lock:
            self.hits += 1
    
    def record_miss(self):
        with self._lock:
            self.misses += 1
    
    def record_eviction(self):
        with self._lock:
            self.evictions += 1
    
    def record_expiration(self):
        with self._lock:
            self.expirations += 1
    
    def record_add(self, size_bytes: int):
        with self._lock:
            self.entries_added += 1
            self.total_size_bytes += size_bytes
    
    def record_remove(self, size_bytes: int):
        with self._lock:
            self.entries_removed += 1
            self.total_size_bytes = max(0, self.total_size_bytes - size_bytes)
    
    def get_summary(self) -> dict:
        with self._lock:
            total_requests = self.hits + self.misses
            hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "hits": self.hits,
                "misses": self.misses,
                "total_requests": total_requests,
                "hit_rate_percent": round(hit_rate, 2),
                "evictions": self.evictions,
                "expirations": self.expirations,
                "entries_added": self.entries_added,
                "entries_removed": self.entries_removed,
                "current_entries": self.entries_added - self.entries_removed,
                "total_size_bytes": self.total_size_bytes,
                "total_size_mb": round(self.total_size_bytes / (1024 * 1024), 3),
                "uptime_seconds": (datetime.now() - self.created_at).total_seconds()
            }


class QueryCache:
    """
    LRU cache for query results with TTL support.
    Thread-safe implementation.
    """
    
    def __init__(self, max_entries: int = 100, default_ttl_seconds: int = 300, 
                 max_size_bytes: int = 50 * 1024 * 1024):  # 50MB default
        self.max_entries = max_entries
        self.default_ttl_seconds = default_ttl_seconds
        self.max_size_bytes = max_size_bytes
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()
        self.stats = CacheStats()
        self._database_keys: dict[int, set] = {}  # Track keys by database
    
    def _generate_cache_key(self, database_id: int, query: str) -> str:
        """Generate a unique cache key from database ID and query"""
        # Normalize the query
        normalized = ' '.join(query.lower().split())
        
        # Create hash
        content = f"{database_id}:{normalized}"
        return hashlib.sha256(content.encode()).hexdigest()[:32]
    
    def _generate_query_fingerprint(self, query: str) -> str:
        """Generate a human-readable fingerprint for the query"""
        # Take first 50 chars of normalized query
        normalized = ' '.join(query.split())
        return normalized[:50] + ("..." if len(normalized) > 50 else "")
    
    def get(self, database_id: int, query: str) -> Tuple[bool, Optional[Any]]:
        """
        Get a cached result.
        
        Returns:
            Tuple of (cache_hit: bool, result: Optional[Any])
        """
        key = self._generate_cache_key(database_id, query)
        
        with self._lock:
            if key not in self._cache:
                self.stats.record_miss()
                return False, None
            
            entry = self._cache[key]
            
            # Check expiration
            if entry.is_expired():
                self._remove_entry(key)
                self.stats.record_miss()
                self.stats.record_expiration()
                return False, None
            
            # Update LRU order
            self._cache.move_to_end(key)
            entry.touch()
            
            self.stats.record_hit()
            return True, entry.value
    
    def set(self, database_id: int, query: str, result: Any, 
            ttl_seconds: Optional[int] = None) -> str:
        """
        Cache a query result.
        
        Returns:
            The cache key used
        """
        key = self._generate_cache_key(database_id, query)
        ttl = ttl_seconds or self.default_ttl_seconds
        
        with self._lock:
            # Remove existing entry if present
            if key in self._cache:
                self._remove_entry(key)
            
            # Create new entry
            entry = CacheEntry(key, result, ttl)
            
            # Check size constraints
            while (len(self._cache) >= self.max_entries or 
                   self.stats.total_size_bytes + entry.size_bytes > self.max_size_bytes):
                if not self._cache:
                    break
                self._evict_oldest()
            
            # Add to cache
            self._cache[key] = entry
            self.stats.record_add(entry.size_bytes)
            
            # Track by database
            if database_id not in self._database_keys:
                self._database_keys[database_id] = set()
            self._database_keys[database_id].add(key)
            
            logger.debug(f"Cached query result for database {database_id}, key: {key[:8]}...")
            
            return key
    
    def _remove_entry(self, key: str):
        """Remove an entry from cache"""
        if key in self._cache:
            entry = self._cache[key]
            self.stats.record_remove(entry.size_bytes)
            del self._cache[key]
            
            # Clean up database tracking
            for db_id, keys in self._database_keys.items():
                keys.discard(key)
    
    def _evict_oldest(self):
        """Evict the oldest (least recently used) entry"""
        if self._cache:
            oldest_key = next(iter(self._cache))
            self._remove_entry(oldest_key)
            self.stats.record_eviction()
            logger.debug(f"Evicted cache entry: {oldest_key[:8]}...")
    
    def invalidate(self, database_id: int, query: Optional[str] = None) -> int:
        """
        Invalidate cache entries.
        
        Args:
            database_id: Database ID to invalidate
            query: Optional specific query to invalidate
            
        Returns:
            Number of entries invalidated
        """
        with self._lock:
            if query:
                # Invalidate specific query
                key = self._generate_cache_key(database_id, query)
                if key in self._cache:
                    self._remove_entry(key)
                    return 1
                return 0
            else:
                # Invalidate all entries for database
                if database_id not in self._database_keys:
                    return 0
                
                keys_to_remove = list(self._database_keys[database_id])
                for key in keys_to_remove:
                    self._remove_entry(key)
                
                self._database_keys[database_id] = set()
                return len(keys_to_remove)
    
    def clear(self) -> int:
        """Clear all cache entries"""
        with self._lock:
            count = len(self._cache)
            for key in list(self._cache.keys()):
                self._remove_entry(key)
            self._database_keys.clear()
            return count
    
    def cleanup_expired(self) -> int:
        """Remove all expired entries"""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items() 
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                self._remove_entry(key)
                self.stats.record_expiration()
            
            return len(expired_keys)
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        stats = self.stats.get_summary()
        stats["config"] = {
            "max_entries": self.max_entries,
            "default_ttl_seconds": self.default_ttl_seconds,
            "max_size_mb": self.max_size_bytes / (1024 * 1024)
        }
        return stats
    
    def get_cached_queries(self, database_id: Optional[int] = None) -> list:
        """Get list of cached queries"""
        with self._lock:
            entries = []
            for key, entry in self._cache.items():
                # Check if we should filter by database
                if database_id is not None:
                    if database_id not in self._database_keys:
                        continue
                    if key not in self._database_keys[database_id]:
                        continue
                
                entries.append({
                    "key": key[:16] + "...",  # Truncate for display
                    "created_at": datetime.fromtimestamp(entry.created_at).isoformat(),
                    "expires_at": datetime.fromtimestamp(entry.expires_at).isoformat(),
                    "ttl_remaining_seconds": max(0, int(entry.expires_at - time.time())),
                    "access_count": entry.access_count,
                    "size_bytes": entry.size_bytes,
                    "is_expired": entry.is_expired()
                })
            
            return sorted(entries, key=lambda x: x["access_count"], reverse=True)


# Global cache instance
query_cache = QueryCache()


def cached_query(database_id: int, query: str, execute_fn, 
                 ttl_seconds: Optional[int] = None) -> Tuple[Any, dict]:
    """
    Decorator/helper function for cached query execution.
    
    Args:
        database_id: Database ID
        query: SQL query
        execute_fn: Function to execute if cache miss
        ttl_seconds: Optional custom TTL
        
    Returns:
        Tuple of (result, cache_metadata)
    """
    # Check cache
    cache_hit, cached_result = query_cache.get(database_id, query)
    
    if cache_hit:
        return cached_result, {
            "cache_hit": True,
            "ttl_remaining": None  # Would need entry access for this
        }
    
    # Execute query
    result = execute_fn()
    
    # Cache result
    query_cache.set(database_id, query, result, ttl_seconds)
    
    return result, {
        "cache_hit": False,
        "cached": True
    }

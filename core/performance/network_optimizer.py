"""
Network Optimizer for WinTestLab v6.1.0+
Advanced network optimization, caching, compression, and traffic management
"""

import asyncio
import logging
import time
import hashlib
import gzip
import zlib
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, OrderedDict
import json
import pickle


class CachePolicy(Enum):
    """Cache eviction policies"""
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    TTL = "ttl"  # Time To Live
    FIFO = "fifo"  # First In, First Out


class CompressionType(Enum):
    """Compression algorithms"""
    NONE = "none"
    GZIP = "gzip"
    ZLIB = "zlib"
    AUTO = "auto"


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    value: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    ttl_seconds: Optional[float] = None
    size_bytes: int = 0
    compressed: bool = False
    compression_type: Optional[CompressionType] = None
    
    @property
    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        if self.ttl_seconds is None:
            return False
        return (datetime.now() - self.created_at).total_seconds() > self.ttl_seconds
    
    @property
    def age_seconds(self) -> float:
        """Get age of cache entry in seconds"""
        return (datetime.now() - self.created_at).total_seconds()


@dataclass
class NetworkMetrics:
    """Network performance metrics"""
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    compressed_bytes_saved: int = 0
    average_response_time: float = 0.0
    connection_pool_hits: int = 0
    connection_pool_misses: int = 0
    
    @property
    def cache_hit_rate(self) -> float:
        """Calculate cache hit rate"""
        total = self.cache_hits + self.cache_misses
        return (self.cache_hits / total) if total > 0 else 0.0
    
    @property
    def compression_ratio(self) -> float:
        """Calculate compression ratio"""
        total_bytes = self.bytes_sent + self.bytes_received
        return (self.compressed_bytes_saved / total_bytes) if total_bytes > 0 else 0.0


class NetworkOptimizer:
    """Advanced network optimization system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize network optimizer"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.NetworkOptimizer')
        
        # Cache configuration
        self.max_cache_size = self.config.get('max_cache_size', 100 * 1024 * 1024)  # 100MB
        self.max_cache_entries = self.config.get('max_cache_entries', 10000)
        self.default_ttl = self.config.get('default_ttl', 3600)  # 1 hour
        self.cache_policy = CachePolicy(self.config.get('cache_policy', 'lru'))
        
        # Compression configuration
        self.enable_compression = self.config.get('enable_compression', True)
        self.compression_threshold = self.config.get('compression_threshold', 1024)  # 1KB
        self.compression_level = self.config.get('compression_level', 6)
        self.auto_compression = self.config.get('auto_compression', True)
        
        # Connection optimization
        self.enable_keepalive = self.config.get('enable_keepalive', True)
        self.max_connections_per_host = self.config.get('max_connections_per_host', 10)
        self.connection_timeout = self.config.get('connection_timeout', 30.0)
        self.read_timeout = self.config.get('read_timeout', 30.0)
        
        # Cache storage
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.cache_size = 0
        self.access_frequency: Dict[str, int] = defaultdict(int)
        
        # Network metrics
        self.metrics = NetworkMetrics()
        
        # Cache locks for thread safety
        self.cache_lock = asyncio.Lock()
        
        # Cleanup task
        self.cleanup_task: Optional[asyncio.Task] = None
        self.cleanup_interval = self.config.get('cleanup_interval', 300)  # 5 minutes
        self.running = False
    
    async def start(self):
        """Start network optimizer"""
        self.running = True
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        self.logger.info("Network optimizer started")
    
    async def stop(self):
        """Stop network optimizer"""
        self.running = False
        
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        # Clear cache
        async with self.cache_lock:
            self.cache.clear()
            self.cache_size = 0
        
        self.logger.info("Network optimizer stopped")
    
    async def get_cached(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self.cache_lock:
            if key not in self.cache:
                self.metrics.cache_misses += 1
                return None
            
            entry = self.cache[key]
            
            # Check if expired
            if entry.is_expired:
                await self._remove_cache_entry(key)
                self.metrics.cache_misses += 1
                return None
            
            # Update access metadata
            entry.last_accessed = datetime.now()
            entry.access_count += 1
            self.access_frequency[key] += 1
            
            # Move to end for LRU
            if self.cache_policy == CachePolicy.LRU:
                self.cache.move_to_end(key)
            
            self.metrics.cache_hits += 1
            
            # Decompress if needed
            value = entry.value
            if entry.compressed:
                value = await self._decompress_data(value, entry.compression_type)
            
            return value
    
    async def set_cached(self, key: str, value: Any, ttl_seconds: Optional[float] = None) -> bool:
        """Set value in cache"""
        async with self.cache_lock:
            # Serialize and optionally compress data
            serialized_data = await self._serialize_data(value)
            compressed_data = serialized_data
            compression_type = CompressionType.NONE
            
            if (self.enable_compression and 
                len(serialized_data) >= self.compression_threshold):
                compressed_data, compression_type = await self._compress_data(serialized_data)
            
            # Calculate size
            data_size = len(compressed_data)
            
            # Check cache capacity
            if not await self._ensure_cache_capacity(data_size):
                self.logger.warning(f"Failed to cache key '{key}': insufficient capacity")
                return False
            
            # Create cache entry
            entry = CacheEntry(
                key=key,
                value=compressed_data,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                ttl_seconds=ttl_seconds or self.default_ttl,
                size_bytes=data_size,
                compressed=(compression_type != CompressionType.NONE),
                compression_type=compression_type
            )
            
            # Remove existing entry if present
            if key in self.cache:
                await self._remove_cache_entry(key)
            
            # Add to cache
            self.cache[key] = entry
            self.cache_size += data_size
            self.access_frequency[key] = 1
            
            return True
    
    async def invalidate_cache(self, key: str) -> bool:
        """Invalidate cache entry"""
        async with self.cache_lock:
            if key in self.cache:
                await self._remove_cache_entry(key)
                return True
            return False
    
    async def clear_cache(self):
        """Clear all cache entries"""
        async with self.cache_lock:
            self.cache.clear()
            self.cache_size = 0
            self.access_frequency.clear()
            self.logger.info("Cache cleared")
    
    async def optimize_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize network request"""
        optimized_request = request_data.copy()
        
        # Add compression headers if enabled
        if self.enable_compression:
            headers = optimized_request.get('headers', {})
            headers['Accept-Encoding'] = 'gzip, deflate'
            optimized_request['headers'] = headers
        
        # Add keep-alive headers
        if self.enable_keepalive:
            headers = optimized_request.get('headers', {})
            headers['Connection'] = 'keep-alive'
            optimized_request['headers'] = headers
        
        # Set optimized timeouts
        optimized_request['timeout'] = {
            'connect': self.connection_timeout,
            'read': self.read_timeout,
            'total': self.connection_timeout + self.read_timeout
        }
        
        return optimized_request
    
    async def optimize_response(self, response_data: bytes, 
                               content_type: str = None) -> Tuple[bytes, Dict[str, Any]]:
        """Optimize network response"""
        optimized_data = response_data
        optimization_info = {'original_size': len(response_data)}
        
        # Apply compression if beneficial
        if (self.enable_compression and 
            len(response_data) >= self.compression_threshold):
            
            compressed_data, compression_type = await self._compress_data(response_data)
            
            if len(compressed_data) < len(response_data):
                optimized_data = compressed_data
                optimization_info.update({
                    'compressed': True,
                    'compression_type': compression_type.value,
                    'compressed_size': len(compressed_data),
                    'compression_ratio': len(compressed_data) / len(response_data),
                    'bytes_saved': len(response_data) - len(compressed_data)
                })
                
                # Update metrics
                self.metrics.compressed_bytes_saved += optimization_info['bytes_saved']
        
        return optimized_data, optimization_info
    
    async def _serialize_data(self, data: Any) -> bytes:
        """Serialize data for caching"""
        try:
            # Try JSON first for common data types
            if isinstance(data, (dict, list, str, int, float, bool)):
                return json.dumps(data).encode('utf-8')
            else:
                # Use pickle for complex objects
                return pickle.dumps(data)
        except Exception as e:
            self.logger.warning(f"Serialization failed: {e}")
            return pickle.dumps(data)
    
    async def _deserialize_data(self, data: bytes) -> Any:
        """Deserialize cached data"""
        try:
            # Try JSON first
            try:
                return json.loads(data.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                # Fall back to pickle
                return pickle.loads(data)
        except Exception as e:
            self.logger.error(f"Deserialization failed: {e}")
            raise
    
    async def _compress_data(self, data: bytes) -> Tuple[bytes, CompressionType]:
        """Compress data using best available algorithm"""
        if not self.enable_compression:
            return data, CompressionType.NONE
        
        best_compression = data
        best_type = CompressionType.NONE
        
        # Try different compression algorithms
        if self.auto_compression:
            compression_methods = [
                (CompressionType.GZIP, lambda d: gzip.compress(d, compresslevel=self.compression_level)),
                (CompressionType.ZLIB, lambda d: zlib.compress(d, level=self.compression_level))
            ]
            
            for comp_type, compress_func in compression_methods:
                try:
                    compressed = compress_func(data)
                    if len(compressed) < len(best_compression):
                        best_compression = compressed
                        best_type = comp_type
                except Exception as e:
                    self.logger.debug(f"Compression {comp_type} failed: {e}")
        else:
            # Use default compression (gzip)
            try:
                compressed = gzip.compress(data, compresslevel=self.compression_level)
                if len(compressed) < len(data):
                    best_compression = compressed
                    best_type = CompressionType.GZIP
            except Exception as e:
                self.logger.debug(f"Default compression failed: {e}")
        
        return best_compression, best_type
    
    async def _decompress_data(self, data: bytes, compression_type: CompressionType) -> bytes:
        """Decompress data"""
        if compression_type == CompressionType.NONE:
            return data
        
        try:
            if compression_type == CompressionType.GZIP:
                return gzip.decompress(data)
            elif compression_type == CompressionType.ZLIB:
                return zlib.decompress(data)
            else:
                self.logger.warning(f"Unknown compression type: {compression_type}")
                return data
        except Exception as e:
            self.logger.error(f"Decompression failed: {e}")
            return data
    
    async def _ensure_cache_capacity(self, required_size: int) -> bool:
        """Ensure cache has capacity for new entry"""
        # Check entry count limit
        if len(self.cache) >= self.max_cache_entries:
            await self._evict_cache_entries(count=1)
        
        # Check size limit
        while self.cache_size + required_size > self.max_cache_size and self.cache:
            await self._evict_cache_entries(count=1)
        
        return self.cache_size + required_size <= self.max_cache_size
    
    async def _evict_cache_entries(self, count: int = 1):
        """Evict cache entries based on policy"""
        if not self.cache:
            return
        
        for _ in range(min(count, len(self.cache))):
            if self.cache_policy == CachePolicy.LRU:
                # Remove least recently used (first in OrderedDict)
                key = next(iter(self.cache))
            elif self.cache_policy == CachePolicy.LFU:
                # Remove least frequently used
                key = min(self.access_frequency.keys(), key=self.access_frequency.get)
            elif self.cache_policy == CachePolicy.TTL:
                # Remove oldest entry
                key = min(self.cache.keys(), key=lambda k: self.cache[k].created_at)
            elif self.cache_policy == CachePolicy.FIFO:
                # Remove first entry
                key = next(iter(self.cache))
            else:
                # Default to LRU
                key = next(iter(self.cache))
            
            await self._remove_cache_entry(key)
    
    async def _remove_cache_entry(self, key: str):
        """Remove cache entry and update metrics"""
        if key in self.cache:
            entry = self.cache[key]
            self.cache_size -= entry.size_bytes
            del self.cache[key]
            
            if key in self.access_frequency:
                del self.access_frequency[key]
    
    async def _cleanup_loop(self):
        """Background cleanup of expired entries"""
        while self.running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                await self._cleanup_expired_entries()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Cache cleanup error: {e}")
    
    async def _cleanup_expired_entries(self):
        """Remove expired cache entries"""
        async with self.cache_lock:
            expired_keys = [
                key for key, entry in self.cache.items()
                if entry.is_expired
            ]
            
            for key in expired_keys:
                await self._remove_cache_entry(key)
            
            if expired_keys:
                self.logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        if not self.cache:
            return {
                "entries": 0,
                "size_bytes": 0,
                "hit_rate": 0.0,
                "entries_by_age": {},
                "compression_stats": {}
            }
        
        # Age distribution
        now = datetime.now()
        age_buckets = {"0-1h": 0, "1-6h": 0, "6-24h": 0, "1d+": 0}
        compressed_count = 0
        compression_savings = 0
        
        for entry in self.cache.values():
            age_hours = (now - entry.created_at).total_seconds() / 3600
            
            if age_hours < 1:
                age_buckets["0-1h"] += 1
            elif age_hours < 6:
                age_buckets["1-6h"] += 1
            elif age_hours < 24:
                age_buckets["6-24h"] += 1
            else:
                age_buckets["1d+"] += 1
            
            if entry.compressed:
                compressed_count += 1
        
        return {
            "entries": len(self.cache),
            "size_bytes": self.cache_size,
            "max_size_bytes": self.max_cache_size,
            "size_utilization": self.cache_size / self.max_cache_size,
            "hit_rate": self.metrics.cache_hit_rate,
            "hits": self.metrics.cache_hits,
            "misses": self.metrics.cache_misses,
            "entries_by_age": age_buckets,
            "compression_stats": {
                "compressed_entries": compressed_count,
                "compression_rate": compressed_count / len(self.cache),
                "bytes_saved": self.metrics.compressed_bytes_saved
            },
            "policy": self.cache_policy.value,
            "default_ttl": self.default_ttl
        }
    
    def get_network_stats(self) -> Dict[str, Any]:
        """Get comprehensive network statistics"""
        return {
            "requests": {
                "total": self.metrics.total_requests,
                "cache_hits": self.metrics.cache_hits,
                "cache_misses": self.metrics.cache_misses,
                "cache_hit_rate": self.metrics.cache_hit_rate
            },
            "traffic": {
                "bytes_sent": self.metrics.bytes_sent,
                "bytes_received": self.metrics.bytes_received,
                "total_bytes": self.metrics.bytes_sent + self.metrics.bytes_received
            },
            "compression": {
                "bytes_saved": self.metrics.compressed_bytes_saved,
                "compression_ratio": self.metrics.compression_ratio,
                "enabled": self.enable_compression
            },
            "connections": {
                "pool_hits": self.metrics.connection_pool_hits,
                "pool_misses": self.metrics.connection_pool_misses,
                "keepalive_enabled": self.enable_keepalive,
                "max_per_host": self.max_connections_per_host
            },
            "performance": {
                "average_response_time": self.metrics.average_response_time
            }
        }
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get comprehensive optimization report"""
        cache_stats = self.get_cache_stats()
        network_stats = self.get_network_stats()
        
        # Calculate efficiency metrics
        total_requests = self.metrics.total_requests
        efficiency_score = 0.0
        
        if total_requests > 0:
            # Cache efficiency (40% weight)
            cache_efficiency = cache_stats["hit_rate"]
            
            # Compression efficiency (30% weight)  
            compression_efficiency = min(1.0, network_stats["compression"]["compression_ratio"] * 2)
            
            # Connection efficiency (30% weight)
            connection_total = self.metrics.connection_pool_hits + self.metrics.connection_pool_misses
            connection_efficiency = (
                self.metrics.connection_pool_hits / connection_total 
                if connection_total > 0 else 0.0
            )
            
            efficiency_score = (
                cache_efficiency * 0.4 + 
                compression_efficiency * 0.3 + 
                connection_efficiency * 0.3
            )
        
        return {
            "efficiency_score": efficiency_score,
            "cache": cache_stats,
            "network": network_stats,
            "recommendations": self._generate_optimization_recommendations()
        }
    
    def _generate_optimization_recommendations(self) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        cache_stats = self.get_cache_stats()
        
        # Cache recommendations
        if cache_stats.get("hit_rate", 0) < 0.5:
            recommendations.append("Consider increasing cache TTL or cache size to improve hit rate")
        
        if cache_stats.get("size_utilization", 0) > 0.9:
            recommendations.append("Cache is near capacity - consider increasing max_cache_size")
        
        # Compression recommendations
        if not self.enable_compression:
            recommendations.append("Enable compression to reduce network traffic")
        elif self.metrics.compression_ratio < 0.1:
            recommendations.append("Compression ratio is low - check compression threshold settings")
        
        # Connection recommendations
        if not self.enable_keepalive:
            recommendations.append("Enable connection keep-alive to improve performance")
        
        return recommendations
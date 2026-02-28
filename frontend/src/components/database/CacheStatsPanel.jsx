import React, { useState, useEffect, useCallback } from 'react';
import {
    Box,
    Typography,
    Paper,
    Button,
    Chip,
    CircularProgress,
    Alert,
    Grid,
    IconButton,
    Tooltip,
    Card,
    CardContent,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Dialog,
    DialogTitle,
    DialogContent,
    DialogActions
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import CachedIcon from '@mui/icons-material/Cached';
import DeleteSweepIcon from '@mui/icons-material/DeleteSweep';
import MemoryIcon from '@mui/icons-material/Memory';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import TimerIcon from '@mui/icons-material/Timer';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip, Legend } from 'recharts';
import api from '../../api';

// Colors for the pie chart
const COLORS = {
    hits: '#4caf50',
    misses: '#f44336'
};

// Stat card component
const StatCard = ({ title, value, subtitle, icon, color = 'primary', trend }) => (
    <Card sx={{ backgroundColor: 'rgba(31, 39, 54, 0.8)', height: '100%' }}>
        <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <Box sx={{ color: `${color}.main` }}>{icon}</Box>
                <Typography variant="caption" color="text.secondary">{title}</Typography>
                {trend !== undefined && (
                    <Chip
                        size="small"
                        label={`${trend > 0 ? '+' : ''}${trend.toFixed(1)}%`}
                        color={trend > 0 ? 'success' : 'error'}
                        sx={{ ml: 'auto', height: 20, fontSize: '0.65rem' }}
                    />
                )}
            </Box>
            <Typography variant="h4" sx={{ fontWeight: 700, color: `${color}.main` }}>
                {value}
            </Typography>
            {subtitle && (
                <Typography variant="caption" color="text.secondary">
                    {subtitle}
                </Typography>
            )}
        </CardContent>
    </Card>
);

const CacheStatsPanel = ({ selectedDb, showSnackbar }) => {
    const [loading, setLoading] = useState(false);
    const [clearLoading, setClearLoading] = useState(false);
    const [stats, setStats] = useState(null);
    const [cachedQueries, setCachedQueries] = useState([]);
    const [error, setError] = useState(null);
    const [lastRefresh, setLastRefresh] = useState(null);
    const [confirmDialog, setConfirmDialog] = useState(false);

    const fetchCacheStats = useCallback(async () => {
        if (!selectedDb) return;

        setLoading(true);
        setError(null);

        try {
            const response = await api.get(`/api/databases/databases/${selectedDb}/cache_stats/`);
            setStats(response.data.cache_stats);
            setCachedQueries(response.data.cached_queries || []);
            setLastRefresh(new Date());
        } catch (err) {
            const errorMsg = err.response?.data?.error || err.message || 'Failed to fetch cache stats';
            setError(errorMsg);
        } finally {
            setLoading(false);
        }
    }, [selectedDb]);

    const handleClearCache = async () => {
        setConfirmDialog(false);
        setClearLoading(true);

        try {
            const response = await api.post(`/api/databases/databases/${selectedDb}/clear_cache/`);
            showSnackbar?.(response.data.message || 'Cache cleared', 'success');
            fetchCacheStats();
        } catch (err) {
            showSnackbar?.('Failed to clear cache', 'error');
        } finally {
            setClearLoading(false);
        }
    };

    useEffect(() => {
        fetchCacheStats();

        // Auto-refresh every 15 seconds
        const interval = setInterval(fetchCacheStats, 15000);
        return () => clearInterval(interval);
    }, [fetchCacheStats]);

    if (!selectedDb) {
        return (
            <Alert severity="info">
                Please select a database to view cache statistics.
            </Alert>
        );
    }

    if (loading && !stats) {
        return (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                <CircularProgress />
            </Box>
        );
    }

    // Prepare pie chart data
    const pieData = stats ? [
        { name: 'Hits', value: stats.hits || 0, color: COLORS.hits },
        { name: 'Misses', value: stats.misses || 0, color: COLORS.misses }
    ] : [];

    const hasData = pieData.some(d => d.value > 0);

    return (
        <Box>
            {/* Header */}
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <CachedIcon color="primary" />
                    <Typography variant="h6">Query Cache Statistics</Typography>
                </Box>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    {lastRefresh && (
                        <Typography variant="caption" color="text.secondary">
                            Last updated: {lastRefresh.toLocaleTimeString()}
                        </Typography>
                    )}
                    <Tooltip title="Refresh stats">
                        <IconButton onClick={fetchCacheStats} disabled={loading}>
                            <RefreshIcon />
                        </IconButton>
                    </Tooltip>
                    <Button
                        variant="outlined"
                        color="error"
                        startIcon={clearLoading ? <CircularProgress size={16} /> : <DeleteSweepIcon />}
                        onClick={() => setConfirmDialog(true)}
                        disabled={clearLoading || cachedQueries.length === 0}
                        size="small"
                    >
                        Clear Cache
                    </Button>
                </Box>
            </Box>

            {error && (
                <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
                    {error}
                </Alert>
            )}

            {stats && (
                <>
                    {/* Stats Cards */}
                    <Grid container spacing={2} sx={{ mb: 3 }}>
                        <Grid item xs={6} md={3}>
                            <StatCard
                                title="Hit Rate"
                                value={`${stats.hit_rate_percent?.toFixed(1) || 0}%`}
                                subtitle="cache efficiency"
                                icon={<TrendingUpIcon />}
                                color={stats.hit_rate_percent >= 50 ? 'success' : 'warning'}
                            />
                        </Grid>
                        <Grid item xs={6} md={3}>
                            <StatCard
                                title="Total Requests"
                                value={stats.total_requests || 0}
                                subtitle={`${stats.hits || 0} hits, ${stats.misses || 0} misses`}
                                icon={<CachedIcon />}
                                color="primary"
                            />
                        </Grid>
                        <Grid item xs={6} md={3}>
                            <StatCard
                                title="Cached Entries"
                                value={stats.current_entries || 0}
                                subtitle={`of ${stats.config?.max_entries || '?'} max`}
                                icon={<MemoryIcon />}
                                color="info"
                            />
                        </Grid>
                        <Grid item xs={6} md={3}>
                            <StatCard
                                title="Memory Usage"
                                value={`${stats.total_size_mb?.toFixed(2) || 0} MB`}
                                subtitle={`of ${stats.config?.max_size_mb?.toFixed(0) || '?'} MB`}
                                icon={<MemoryIcon />}
                                color={stats.total_size_mb > (stats.config?.max_size_mb * 0.8) ? 'warning' : 'secondary'}
                            />
                        </Grid>
                    </Grid>

                    {/* Charts Row */}
                    <Grid container spacing={3} sx={{ mb: 3 }}>
                        {/* Hit/Miss Pie Chart */}
                        <Grid item xs={12} md={6}>
                            <Paper sx={{ p: 2, backgroundColor: 'rgba(31, 39, 54, 0.8)', height: 300 }}>
                                <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
                                    Cache Hit/Miss Ratio
                                </Typography>
                                {hasData ? (
                                    <ResponsiveContainer width="100%" height="80%">
                                        <PieChart>
                                            <Pie
                                                data={pieData}
                                                cx="50%"
                                                cy="50%"
                                                innerRadius={60}
                                                outerRadius={80}
                                                paddingAngle={5}
                                                dataKey="value"
                                                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                                            >
                                                {pieData.map((entry, index) => (
                                                    <Cell key={`cell-${index}`} fill={entry.color} />
                                                ))}
                                            </Pie>
                                            <RechartsTooltip />
                                            <Legend />
                                        </PieChart>
                                    </ResponsiveContainer>
                                ) : (
                                    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '80%' }}>
                                        <Typography color="text.secondary">No cache requests yet</Typography>
                                    </Box>
                                )}
                            </Paper>
                        </Grid>

                        {/* Cache Statistics */}
                        <Grid item xs={12} md={6}>
                            <Paper sx={{ p: 2, backgroundColor: 'rgba(31, 39, 54, 0.8)', height: 300 }}>
                                <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
                                    Cache Operations
                                </Typography>
                                <Grid container spacing={2}>
                                    <Grid item xs={6}>
                                        <Box sx={{ textAlign: 'center', p: 2 }}>
                                            <CheckCircleIcon sx={{ fontSize: 40, color: 'success.main' }} />
                                            <Typography variant="h5" sx={{ fontWeight: 600, mt: 1 }}>
                                                {stats.hits || 0}
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                Cache Hits
                                            </Typography>
                                        </Box>
                                    </Grid>
                                    <Grid item xs={6}>
                                        <Box sx={{ textAlign: 'center', p: 2 }}>
                                            <CancelIcon sx={{ fontSize: 40, color: 'error.main' }} />
                                            <Typography variant="h5" sx={{ fontWeight: 600, mt: 1 }}>
                                                {stats.misses || 0}
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                Cache Misses
                                            </Typography>
                                        </Box>
                                    </Grid>
                                    <Grid item xs={6}>
                                        <Box sx={{ textAlign: 'center', p: 2 }}>
                                            <DeleteSweepIcon sx={{ fontSize: 40, color: 'warning.main' }} />
                                            <Typography variant="h5" sx={{ fontWeight: 600, mt: 1 }}>
                                                {stats.evictions || 0}
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                Evictions
                                            </Typography>
                                        </Box>
                                    </Grid>
                                    <Grid item xs={6}>
                                        <Box sx={{ textAlign: 'center', p: 2 }}>
                                            <TimerIcon sx={{ fontSize: 40, color: 'info.main' }} />
                                            <Typography variant="h5" sx={{ fontWeight: 600, mt: 1 }}>
                                                {stats.expirations || 0}
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                Expirations
                                            </Typography>
                                        </Box>
                                    </Grid>
                                </Grid>
                            </Paper>
                        </Grid>
                    </Grid>

                    {/* Cached Queries Table */}
                    {cachedQueries.length > 0 && (
                        <Paper sx={{ p: 2, backgroundColor: 'rgba(31, 39, 54, 0.8)' }}>
                            <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
                                Cached Queries ({cachedQueries.length})
                            </Typography>
                            <TableContainer>
                                <Table size="small">
                                    <TableHead>
                                        <TableRow>
                                            <TableCell>Key</TableCell>
                                            <TableCell>Access Count</TableCell>
                                            <TableCell>Size</TableCell>
                                            <TableCell>TTL Remaining</TableCell>
                                            <TableCell>Status</TableCell>
                                        </TableRow>
                                    </TableHead>
                                    <TableBody>
                                        {cachedQueries.map((query, idx) => (
                                            <TableRow key={idx}>
                                                <TableCell sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
                                                    {query.key}
                                                </TableCell>
                                                <TableCell>{query.access_count}</TableCell>
                                                <TableCell>{(query.size_bytes / 1024).toFixed(2)} KB</TableCell>
                                                <TableCell>
                                                    {query.is_expired ? (
                                                        <Chip label="Expired" size="small" color="error" />
                                                    ) : (
                                                        `${query.ttl_remaining_seconds}s`
                                                    )}
                                                </TableCell>
                                                <TableCell>
                                                    <Chip
                                                        label={query.is_expired ? 'Expired' : 'Active'}
                                                        size="small"
                                                        color={query.is_expired ? 'error' : 'success'}
                                                    />
                                                </TableCell>
                                            </TableRow>
                                        ))}
                                    </TableBody>
                                </Table>
                            </TableContainer>
                        </Paper>
                    )}

                    {/* Cache Configuration */}
                    {stats.config && (
                        <Paper sx={{ p: 2, mt: 2, backgroundColor: 'rgba(31, 39, 54, 0.8)' }}>
                            <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
                                Cache Configuration
                            </Typography>
                            <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
                                <Chip
                                    label={`Max Entries: ${stats.config.max_entries}`}
                                    variant="outlined"
                                />
                                <Chip
                                    label={`Default TTL: ${stats.config.default_ttl_seconds}s`}
                                    variant="outlined"
                                />
                                <Chip
                                    label={`Max Size: ${stats.config.max_size_mb?.toFixed(0)} MB`}
                                    variant="outlined"
                                />
                                <Chip
                                    label={`Uptime: ${Math.floor(stats.uptime_seconds / 60)}m`}
                                    variant="outlined"
                                />
                            </Box>
                        </Paper>
                    )}
                </>
            )}

            {/* Confirm Clear Dialog */}
            <Dialog open={confirmDialog} onClose={() => setConfirmDialog(false)}>
                <DialogTitle>Clear Cache?</DialogTitle>
                <DialogContent>
                    <Typography>
                        This will remove all {cachedQueries.length} cached queries for this database.
                        Subsequent queries will need to be executed again.
                    </Typography>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setConfirmDialog(false)}>Cancel</Button>
                    <Button onClick={handleClearCache} color="error" variant="contained">
                        Clear Cache
                    </Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default CacheStatsPanel;

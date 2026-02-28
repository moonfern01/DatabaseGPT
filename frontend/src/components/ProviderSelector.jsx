import React, { useState, useEffect } from 'react';
import {
    Box,
    ToggleButtonGroup,
    ToggleButton,
    Tooltip,
    Typography,
    alpha
} from '@mui/material';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';

// Default provider is 'deepseek'
const DEFAULT_PROVIDER = 'deepseek';
const STORAGE_KEY = 'llm_provider';

// Provider configurations
export const LLM_PROVIDERS = {
    deepseek: {
        name: 'DeepSeek',
        model: 'deepseek-chat',
        color: '#00D9FF',
        description: 'Cost-effective, great for most queries'
    },
    openai: {
        name: 'OpenAI',
        model: 'gpt-4o-mini',
        color: '#10A37F',
        description: 'High quality, slightly higher cost'
    }
};

// Hook to manage provider state with localStorage persistence
export const useProvider = () => {
    const [provider, setProvider] = useState(() => {
        // Load from localStorage or use default
        const saved = localStorage.getItem(STORAGE_KEY);
        return saved && LLM_PROVIDERS[saved] ? saved : DEFAULT_PROVIDER;
    });

    useEffect(() => {
        // Save to localStorage when provider changes
        localStorage.setItem(STORAGE_KEY, provider);
    }, [provider]);

    return [provider, setProvider];
};

// Get the currently selected provider (for use outside React components)
export const getStoredProvider = () => {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved && LLM_PROVIDERS[saved] ? saved : DEFAULT_PROVIDER;
};

// Provider selector component
const ProviderSelector = ({
    provider,
    onChange,
    size = 'small',
    showLabel = true,
    compact = false
}) => {
    const handleChange = (event, newProvider) => {
        if (newProvider !== null) {
            onChange(newProvider);
        }
    };

    return (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            {showLabel && (
                <Tooltip title="Select AI Provider">
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <AutoAwesomeIcon sx={{ fontSize: 16, color: 'text.secondary' }} />
                        <Typography variant="caption" color="text.secondary">
                            AI:
                        </Typography>
                    </Box>
                </Tooltip>
            )}
            <ToggleButtonGroup
                value={provider}
                exclusive
                onChange={handleChange}
                size={size}
                sx={{
                    '& .MuiToggleButtonGroup-grouped': {
                        border: '1px solid',
                        borderColor: 'divider',
                        '&:not(:first-of-type)': {
                            borderLeft: '1px solid',
                            borderColor: 'divider',
                        },
                    },
                }}
            >
                <ToggleButton
                    value="deepseek"
                    sx={{
                        px: compact ? 1 : 1.5,
                        py: compact ? 0.25 : 0.5,
                        textTransform: 'none',
                        fontSize: compact ? '0.7rem' : '0.75rem',
                        fontWeight: 500,
                        '&.Mui-selected': {
                            backgroundColor: alpha(LLM_PROVIDERS.deepseek.color, 0.15),
                            color: LLM_PROVIDERS.deepseek.color,
                            borderColor: alpha(LLM_PROVIDERS.deepseek.color, 0.5),
                            '&:hover': {
                                backgroundColor: alpha(LLM_PROVIDERS.deepseek.color, 0.25),
                            }
                        }
                    }}
                >
                    <Tooltip title={LLM_PROVIDERS.deepseek.description} arrow>
                        <span>DeepSeek</span>
                    </Tooltip>
                </ToggleButton>
                <ToggleButton
                    value="openai"
                    sx={{
                        px: compact ? 1 : 1.5,
                        py: compact ? 0.25 : 0.5,
                        textTransform: 'none',
                        fontSize: compact ? '0.7rem' : '0.75rem',
                        fontWeight: 500,
                        '&.Mui-selected': {
                            backgroundColor: alpha(LLM_PROVIDERS.openai.color, 0.15),
                            color: LLM_PROVIDERS.openai.color,
                            borderColor: alpha(LLM_PROVIDERS.openai.color, 0.5),
                            '&:hover': {
                                backgroundColor: alpha(LLM_PROVIDERS.openai.color, 0.25),
                            }
                        }
                    }}
                >
                    <Tooltip title={LLM_PROVIDERS.openai.description} arrow>
                        <span>OpenAI</span>
                    </Tooltip>
                </ToggleButton>
            </ToggleButtonGroup>
        </Box>
    );
};

export default ProviderSelector;

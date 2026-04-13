/**
 * apiConfig.js
 * API configuration with environment-aware base URL
 *
 * Priority:
 * 1. window.API_URL (injected via HTML or set globally)
 * 2. localStorage API_URL (set during initialization)
 * 3. Production environment check
 * 4. Fallback to localhost:5000 (development)
 */

/**
 * Get the API base URL from environment or configuration
 * @returns {string} The API base URL
 */
export function getApiBaseUrl() {
    // Check for globally injected URL (from HTML or build process)
    if (typeof window !== 'undefined' && window.API_URL) {
        console.log('[API Config] Using injected API_URL:', window.API_URL);
        return window.API_URL;
    }

    // Check localStorage for previously set URL
    const savedUrl = localStorage.getItem('API_BASE_URL');
    if (savedUrl) {
        console.log('[API Config] Using saved API_URL:', savedUrl);
        return savedUrl;
    }

    // Production detection: if not on localhost, check for environment
    const hostname = window.location.hostname;
    if (hostname !== 'localhost' && hostname !== 'https://ai-ppt-template-designer.onrender.com') {
        // In production, assume API is on the same host
        const protocol = window.location.protocol;
        const apiUrl = `${protocol}//${window.location.host}`;
        console.log('[API Config] Using production URL:', apiUrl);
        return apiUrl;
    }

    // Default to localhost for development
    const defaultUrl = 'http://localhost:5000';
    console.log('[API Config] Using default development URL:', defaultUrl);
    return defaultUrl;
}

/**
 * Set a custom API URL (useful for testing or configuration)
 * @param {string} url - The API base URL to use
 */
export function setApiBaseUrl(url) {
    localStorage.setItem('API_BASE_URL', url);
    window.API_URL = url;
    console.log('[API Config] API URL set to:', url);
}

/**
 * Clear custom API URL and reset to defaults
 */
export function clearApiBaseUrl() {
    localStorage.removeItem('API_BASE_URL');
    delete window.API_URL;
    console.log('[API Config] API URL cleared, will use defaults');
}

// Export the base URL as a constant for backward compatibility
export const API_BASE_URL = getApiBaseUrl();

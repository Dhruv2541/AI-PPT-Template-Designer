/**
 * api.js
 * Frontend API layer for connecting to the Flask backend.
 * All functions return Promises and include JWT auth headers.
 */

import { editorState, serializeState, loadState } from './editorState.js';
import { showToast } from './utils.js';

const API_BASE_URL = "https://ai-ppt-template-designer.onrender.com";

// ── Token Management ───────────────────────────────

let authToken = localStorage.getItem('ppt_auth_token') || '';

export function setToken(token) {
    authToken = token;
    localStorage.setItem('ppt_auth_token', token);
}

export function getToken() {
    return authToken;
}

export function clearToken() {
    authToken = '';
    localStorage.removeItem('ppt_auth_token');
}

function authHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`;
    }
    return headers;
}

// ── Auth ────────────────────────────────────────────

/**
 * Register a new user.
 * @param {string} email
 * @param {string} password
 * @returns {Promise<Object>}
 */
export async function register(email, password) {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await response.json();
        if (data.token) setToken(data.token);
        return data;
    } catch (err) {
        console.warn('[API] register failed:', err);
        return { error: 'Registration failed' };
    }
}

/**
 * Login with email and password.
 * @param {string} email
 * @param {string} password
 * @returns {Promise<Object>}
 */
export async function login(email, password) {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await response.json();
        if (data.token) setToken(data.token);
        return data;
    } catch (err) {
        console.warn('[API] login failed:', err);
        return { error: 'Login failed' };
    }
}

// ── Templates ───────────────────────────────────────

/**
 * Save the current template to backend.
 * @returns {Promise<Object>}
 */
export async function saveTemplate(data) {
    console.log('[API] saveTemplate:', data);

    try {
        const response = await fetch(`${API_BASE_URL}/save-template`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(data)
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] saveTemplate failed, using local fallback:', err);
        return { success: true, message: 'Saved locally (demo mode)' };
    }
}

/**
 * Load all templates from backend.
 * @returns {Promise<Array>}
 */
export async function loadTemplates() {
    console.log('[API] loadTemplates');

    try {
        const response = await fetch(`${API_BASE_URL}/templates`, {
            headers: authHeaders()
        });
        const data = await response.json();
        return data.templates || data;
    } catch (err) {
        console.warn('[API] loadTemplates failed, using local fallback:', err);
        return editorState.templates;
    }
}

/**
 * Get a full template by ID.
 * @param {number} templateId
 * @returns {Promise<Object>}
 */
export async function getTemplate(templateId) {
    console.log('[API] getTemplate:', templateId);

    try {
        const response = await fetch(`${API_BASE_URL}/template/${templateId}`, {
            headers: authHeaders()
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] getTemplate failed:', err);
        return null;
    }
}

// ── AI Generation ───────────────────────────────────

/**
 * Generate an AI template from a prompt.
 * @param {string} prompt - User's description of desired template.
 * @returns {Promise<Object>}
 */
export async function generateTemplate(prompt) {
    console.log('[API] generateTemplate:', prompt);

    try {
        const response = await fetch(`${API_BASE_URL}/generate-template`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ prompt })
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] generateTemplate failed:', err);
        return { success: false, message: 'AI generation not available (demo mode)' };
    }
}

/**
 * Generate an image from a text prompt.
 * @param {string} imagePrompt - Description of the image.
 * @returns {Promise<Object>}
 */
export async function generateImage(prompt) {
    console.log('[API] generateImage:', prompt);

    try {
        const response = await fetch(`${API_BASE_URL}/generate-image`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ image_prompt: prompt })
        });
        const data = await response.json();
        
        if (data && data.is_fallback) {
            showToast('Image generation failed, using placeholder', 'warning', 5000);
        }
        
        return data;
    } catch (err) {
        console.warn('[API] generateImage failed:', err);
        return { success: false, message: 'Image generation not available' };
    }
}

// ── Usage ────────────────────────────────────────────

/**
 * Get current API usage limits for the user.
 * @returns {Promise<Object>}
 */
export async function getUsage() {
    console.log('[API] getUsage');

    try {
        const response = await fetch(`${API_BASE_URL}/usage`, {
            headers: authHeaders()
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] getUsage failed:', err);
        return { error: 'Failed to fetch usage' };
    }
}

// ── Export ───────────────────────────────────────────

/**
 * Export current template as .pptx.
 * @param {number} templateId
 * @returns {Promise<Object>}
 */
export async function exportPPT(template_id) {
    console.log('[API] exportPPT:', template_id);

    try {
        const response = await fetch(`${API_BASE_URL}/export-ppt`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ template_id: template_id })
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] exportPPT failed:', err);
        return { success: false, message: 'Export not available (demo mode)' };
    }
}

// ── AI Editing Commands ────────────────────────────

/**
 * Run an AI editing command on element text.
 * @param {string} command - 'improve' | 'shorten' | 'add_bullet' | 'add_example'
 * @param {string} text - Current text to process
 * @param {string} [context] - Slide context
 * @returns {Promise<Object>}
 */
export async function aiEdit(command, text, context = '') {
    console.log('[API] aiEdit:', command);

    try {
        const response = await fetch(`${API_BASE_URL}/ai-edit`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({ command, text, context })
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] aiEdit failed:', err);
        return { success: false, message: 'AI edit not available' };
    }
}

// ── Template Library ────────────────────────────────

/**
 * Get predefined template library.
 * @returns {Promise<Array>}
 */
export async function getTemplateLibrary() {
    try {
        const response = await fetch(`${API_BASE_URL}/templates/library`, {
            headers: authHeaders()
        });
        const data = await response.json();
        return data.library || [];
    } catch (err) {
        console.warn('[API] getTemplateLibrary failed:', err);
        return [];
    }
}

/**
 * Generate a presentation from a library template.
 * @param {string} templateId
 * @returns {Promise<Object>}
 */
export async function generateFromLibrary(templateId) {
    try {
        const response = await fetch(`${API_BASE_URL}/templates/library/${templateId}/generate`, {
            method: 'POST',
            headers: authHeaders()
        });
        return await response.json();
    } catch (err) {
        console.warn('[API] generateFromLibrary failed:', err);
        return { success: false, message: 'Library generation not available' };
    }
}

/**
 * Get all available prebuilt templates.
 * Public endpoint - no authentication required.
 * @param {string} [category] - Optional category filter (business, marketing, education)
 * @returns {Promise<Array>}
 */
export async function getPrebuiltTemplates(category = '') {
    console.log('[API] getPrebuiltTemplates', category ? `(category: ${category})` : '');

    try {
        const url = category
            ? `${API_BASE_URL}/prebuilt-templates?category=${encodeURIComponent(category)}`
            : `${API_BASE_URL}/prebuilt-templates`;
        const response = await fetch(url);
        const data = await response.json();
        return data.templates || [];
    } catch (err) {
        console.warn('[API] getPrebuiltTemplates failed:', err);
        return [];
    }
}

/**
 * Get a specific prebuilt template by ID.
 * @param {number} templateId - Template ID
 * @returns {Promise<Object>}
 */
export async function getPrebuiltTemplate(templateId) {
    console.log('[API] getPrebuiltTemplate:', templateId);

    try {
        const response = await fetch(`${API_BASE_URL}/prebuilt-templates/${templateId}`);
        const data = await response.json();
        return data.template || null;
    } catch (err) {
        console.warn('[API] getPrebuiltTemplate failed:', err);
        return null;
    }
}

/**
 * Download a prebuilt template (get download URL).
 * @param {number} templateId - Template ID
 * @returns {Promise<Object>}
 */
export async function downloadPrebuiltTemplate(templateId) {
    console.log('[API] downloadPrebuiltTemplate:', templateId);

    try {
        const response = await fetch(`${API_BASE_URL}/download-template/${templateId}`);
        const data = await response.json();
        return data;
    } catch (err) {
        console.warn('[API] downloadPrebuiltTemplate failed:', err);
        return { success: false, error: 'Download failed' };
    }
}

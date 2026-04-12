/**
 * utils.js
 * Shared utility functions: ID generation, debounce, deep clone, autosave,
 * keyboard shortcuts, AI editing commands, toast notifications.
 */

// ─── ID Generation ────────────────────────────────────────────
export function generateId(prefix = 'el') {
    return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
}

// ─── Debounce ─────────────────────────────────────────────────
export function debounce(fn, delay = 300) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), delay);
    };
}

// ─── Deep Clone ───────────────────────────────────────────────
export function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
}

// ─── Format animation name ────────────────────────────────────
export function formatAnimationName(name) {
    return name.replace(/([A-Z])/g, ' $1').trim();
}


// ═══════════════════════════════════════════════════════════════
//  AUTOSAVE — Interval-based with dirty tracking
// ═══════════════════════════════════════════════════════════════

let _autosaveInterval = null;
let _autosaveFn = null;
let _lastStateHash = null;
let _getStateFn = null;
let _statusEl = null;
let _isSaving = false;

/**
 * Initialize autosave system.
 * @param {Function} saveFn   - Async function to save state.
 * @param {Function} getState - Function returning the serializable state object.
 * @param {number}   intervalMs - Check interval (default 10000ms = 10s).
 */
export function initAutosave(saveFn, getState, intervalMs = 10000) {
    _autosaveFn = saveFn;
    _getStateFn = getState;

    // Take initial snapshot
    _lastStateHash = _hashState(getState());

    // Create status indicator in the studio nav bar
    _createStatusIndicator();

    // Clear any previous interval
    if (_autosaveInterval) clearInterval(_autosaveInterval);

    // Start interval
    _autosaveInterval = setInterval(_autosaveTick, intervalMs);
    console.log(`[Autosave] Initialized — every ${intervalMs / 1000}s`);
}

/**
 * Force an immediate save (e.g. from Ctrl+S). Returns promise.
 */
export async function forceSave() {
    return _doSave();
}

/**
 * Mark state as dirty (call after any mutation).
 * This is optional — the interval will also detect changes via hash comparison.
 */
export function triggerAutosave() {
    // No-op kept for backwards compat — interval handles it
}

async function _autosaveTick() {
    if (_isSaving || !_autosaveFn || !_getStateFn) return;

    const currentState = _getStateFn();
    const currentHash = _hashState(currentState);

    if (currentHash !== _lastStateHash) {
        await _doSave();
    }
}

async function _doSave() {
    if (_isSaving || !_autosaveFn) return;
    _isSaving = true;

    _showStatus('saving');
    try {
        await _autosaveFn();
        _lastStateHash = _hashState(_getStateFn());
        _showStatus('saved');
        setTimeout(() => _showStatus('idle'), 2500);
    } catch (e) {
        console.error('[Autosave] Save failed:', e);
        _showStatus('error');
        setTimeout(() => _showStatus('idle'), 4000);
    } finally {
        _isSaving = false;
    }
}

function _hashState(state) {
    try {
        return JSON.stringify(state);
    } catch {
        return '' + Date.now();
    }
}

function _createStatusIndicator() {
    // Inject into the studio top bar next to Save button
    if (document.getElementById('autosave-status')) {
        _statusEl = document.getElementById('autosave-status');
        return;
    }

    const el = document.createElement('span');
    el.id = 'autosave-status';
    el.className = 'autosave-status';
    document.body.appendChild(el);
    _statusEl = el;
}

function _showStatus(state) {
    if (!_statusEl) return;
    switch (state) {
        case 'saving':
            _statusEl.innerHTML = '<span class="autosave-spinner"></span> Saving...';
            _statusEl.className = 'autosave-status visible saving';
            break;
        case 'saved':
            _statusEl.innerHTML = '✓ Saved';
            _statusEl.className = 'autosave-status visible saved';
            break;
        case 'error':
            _statusEl.innerHTML = '✕ Save failed';
            _statusEl.className = 'autosave-status visible error';
            break;
        default:
            _statusEl.className = 'autosave-status';
    }
}


// ═══════════════════════════════════════════════════════════════
//  TOAST NOTIFICATIONS
// ═══════════════════════════════════════════════════════════════

let _toastContainer = null;

function _ensureToastContainer() {
    if (_toastContainer) return;
    const c = document.createElement('div');
    c.id = 'toast-container';
    c.className = 'toast-container';
    document.body.appendChild(c);
    _toastContainer = c;
}

/**
 * Show a toast notification.
 * @param {string} message   - The message text.
 * @param {'success'|'error'|'info'|'warning'} type - Toast type.
 * @param {number} duration  - Duration in ms (default 3500).
 * @param {Object} [action]  - Optional action config { label: 'Retry', onClick: () => {} }.
 */
export function showToast(message, type = 'info', duration = 3500, action = null) {
    _ensureToastContainer();

    const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || 'ℹ'}</span>
        <div class="toast-content" style="display:flex; flex-direction:column; gap:6px;">
            <span class="toast-msg">${message}</span>
            ${action ? `<button class="btn btn-sm btn-${type === 'error' ? 'danger' : 'primary'} toast-action-btn" style="align-self: flex-start; margin-top: 2px; padding: 4px 12px; font-size: 12px; height: auto;">${action.label}</button>` : ''}
        </div>
        <button class="toast-close" aria-label="Close" style="align-self: flex-start;">✕</button>
    `;

    if (action && action.onClick) {
        toast.querySelector('.toast-action-btn').addEventListener('click', () => {
            _removeToast(toast);
            action.onClick();
        });
    }

    // Close button
    toast.querySelector('.toast-close').addEventListener('click', () => _removeToast(toast));

    _toastContainer.appendChild(toast);

    // Trigger entrance animation
    requestAnimationFrame(() => toast.classList.add('toast-visible'));

    // Auto-dismiss
    setTimeout(() => _removeToast(toast), duration);
}

function _removeToast(toast) {
    toast.classList.remove('toast-visible');
    toast.classList.add('toast-exit');
    setTimeout(() => toast.remove(), 300);
}


// ═══════════════════════════════════════════════════════════════
//  LOADING BUTTON HELPER
// ═══════════════════════════════════════════════════════════════

/**
 * Set a button to loading state with spinner.
 * @param {HTMLElement} btn - The button element.
 * @param {boolean} loading - true = loading, false = restore.
 * @param {string} [loadingText] - Text to show while loading.
 */
export function setButtonLoading(btn, loading, loadingText) {
    if (!btn) return;
    if (loading) {
        btn._originalText = btn.innerHTML;
        btn._originalDisabled = btn.disabled;
        btn.disabled = true;
        btn.classList.add('btn-loading');
        btn.innerHTML = `<span class="btn-spinner"></span> ${loadingText || 'Processing...'}`;
    } else {
        btn.disabled = btn._originalDisabled || false;
        btn.classList.remove('btn-loading');
        btn.innerHTML = btn._originalText || btn.innerHTML;
    }
}


// ─── Keyboard Shortcuts ───────────────────────────────────────
const _shortcuts = {};

/**
 * Register a keyboard shortcut.
 * @param {string} combo - e.g. 'ctrl+s', 'delete', 'ctrl+d'
 * @param {Function} handler - Function to call when shortcut fires.
 */
export function registerShortcut(combo, handler) {
    _shortcuts[combo.toLowerCase()] = handler;
}

/**
 * Initialize global keyboard shortcut listener.
 * Call once on page load.
 */
export function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Skip if typing in an input/textarea
        const tag = e.target.tagName.toLowerCase();
        if (tag === 'input' || tag === 'textarea' || e.target.isContentEditable) {
            // Still allow Escape
            if (e.key !== 'Escape') return;
        }

        const parts = [];
        if (e.ctrlKey || e.metaKey) parts.push('ctrl');
        if (e.shiftKey) parts.push('shift');
        if (e.altKey) parts.push('alt');

        const key = e.key.toLowerCase();
        if (!['control', 'shift', 'alt', 'meta'].includes(key)) {
            parts.push(key);
        }

        const combo = parts.join('+');
        if (_shortcuts[combo]) {
            e.preventDefault();
            _shortcuts[combo](e);
        }
    });
}

// ─── AI Edit Command Parser ───────────────────────────────────
/**
 * Parse an in-editor AI command from text input.
 * Returns {command, text} or null if not an AI command.
 *
 * Supported commands:
 *   /improve [text]
 *   /shorten [text]
 *   /add bullet [text]
 *   /add example [text]
 */
export function parseAICommand(input) {
    if (!input || !input.startsWith('/')) return null;

    const lower = input.toLowerCase().trim();

    if (lower.startsWith('/improve')) {
        return { command: 'improve', text: input.slice(8).trim() };
    }
    if (lower.startsWith('/shorten')) {
        return { command: 'shorten', text: input.slice(8).trim() };
    }
    if (lower.startsWith('/add bullet')) {
        return { command: 'add_bullet', text: input.slice(11).trim() };
    }
    if (lower.startsWith('/add example')) {
        return { command: 'add_example', text: input.slice(12).trim() };
    }

    return null;
}

// ─── Coordinate helpers ───────────────────────────────────────
export function relativeToPercent(val) {
    return `${(val * 100).toFixed(1)}%`;
}

export function clamp(val, min, max) {
    return Math.max(min, Math.min(val, max));
}

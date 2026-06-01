/**
 * editorEvents.js
 * Central event handler file for the PPT Template Designer.
 * Replaces all inline onclick handlers with proper event listeners.
 */

import { editorState, deleteTemplate as removeTemplate, updateCredits, serializeState, loadState } from './editorState.js';
import { playAllAnimations, stopAllAnimations, resetAnimations } from './animationEngine.js';
import { initTimelineResize, renderTimelineBlocks } from './timelineResize.js';
import { saveTemplate as apiSaveTemplate, exportPPT as apiExportPPT, generateTemplate, setToken, login, register, getUsage } from './api.js';
import { initAutosave, forceSave, triggerAutosave, initKeyboardShortcuts, registerShortcut, showToast, setButtonLoading } from './utils.js';
import { TemplateGallery } from './templateGallery.js';

// ─── Theme Management ────────────────────────────────────────
function toggleTheme() {
    console.log('[Theme] Toggle clicked, current:', editorState.theme);
    editorState.theme = editorState.theme === 'light' ? 'dark' : 'light';
    console.log('[Theme] Switching to:', editorState.theme);
    applyTheme(editorState.theme);
    localStorage.setItem('ppt-theme', editorState.theme);
}

function applyTheme(theme) {
    document.body.classList.remove('light', 'dark');
    document.body.classList.add(theme);
    updateThemeIcon();
    // Force repaint
    document.body.style.display = 'none';
    document.body.offsetHeight; // trigger reflow
    document.body.style.display = '';
    console.log('[Theme] Applied:', theme, 'Body classes:', document.body.className);
}

function updateThemeIcon() {
    const icons = document.querySelectorAll('.theme-toggle');
    icons.forEach(icon => {
        icon.textContent = editorState.theme === 'light' ? '🌙' : '☀️';
    });
}

function initTheme() {
    const savedTheme = localStorage.getItem('ppt-theme') || 'light';
    editorState.theme = savedTheme;
    applyTheme(savedTheme);
    console.log('[Theme] Initialized to:', savedTheme);
}

// ─── Page Navigation ─────────────────────────────────────────
function showPage(pageId) {
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    document.getElementById(pageId).classList.add('active');
    editorState.currentPage = pageId;

    applyTheme(editorState.theme);
}

function showAuth(type) {
    showPage(type + '-page');
}

function showDashboard() {
    showPage('dashboard-page');

    // Initialize template gallery (prebuilt templates)
    // This will fetch and render prebuilt templates on the dashboard
    if (!window.templateGallery) {
        const gallery = new TemplateGallery();
        gallery.init();
        window.templateGallery = gallery;
    } else {
        // Refresh gallery if already initialized
        window.templateGallery.refresh();
    }

    // Check and show API usage
    updateApiUsageBadge();
}

async function updateApiUsageBadge() {
    const badge = document.getElementById('api-usage-badge');
    if (!badge) return;

    // Only fetch if logged in (token exists)
    if (!localStorage.getItem('ppt_auth_token')) return;

    try {
        const usage = await getUsage();
        if (usage && !usage.error) {
            badge.style.display = 'inline-flex';
            // Save to dataset for modal
            badge.dataset.ai = usage.ai_requests_count || 0;
            badge.dataset.image = usage.image_requests_count || 0;
            badge.dataset.export = usage.export_count || 0;
        }
    } catch (err) {
        console.warn('Could not fetch API usage:', err);
    }
}

function showUsageModal() {
    const badge = document.getElementById('api-usage-badge');
    const modal = document.getElementById('usage-modal');
    if (!badge || !modal) return;

    document.getElementById('usage-ai').textContent = badge.dataset.ai || 0;
    document.getElementById('usage-image').textContent = badge.dataset.image || 0;
    document.getElementById('usage-export').textContent = badge.dataset.export || 0;

    modal.style.setProperty('display', 'flex', 'important');
}

function closeUsageModal() {
    const modal = document.getElementById('usage-modal');
    if (modal) {
        modal.style.setProperty('display', 'none', 'important');
    }
}

function showStudio() {
    showPage('studio-page');
    resetAnimations();
    // Initialize/re-render the visual timeline
    renderTimelineBlocks();
}

// ─── Auth Handlers ───────────────────────────────────────────
async function handleLogin(e) {
    e.preventDefault();
    const form = e.target;
    const email = form.querySelector('input[type="email"]')?.value || '';
    const password = form.querySelector('input[type="password"]')?.value || '';
    if (email && password) {
        const result = await login(email, password);
        if (result.error) {
            showToast('Login failed: ' + result.error, 'error');
            return;
        }
    }
    showToast('Welcome back!', 'success');
    showDashboard();
}

async function handleRegister(e) {
    e.preventDefault();
    const form = e.target;
    const email = form.querySelector('input[type="email"]')?.value || '';
    const password = form.querySelector('input[type="password"]')?.value || '';
    if (email && password) {
        const result = await register(email, password);
        if (result.error) {
            showToast('Registration failed: ' + result.error, 'error');
            return;
        }
    }
    showToast('Account created!', 'success');
    showDashboard();
}

// ─── Dashboard Functions ─────────────────────────────────────
function renderTemplates() {
    console.log('[renderTemplates] Starting');
    const grid = document.getElementById('templates-grid');
    console.log('[renderTemplates] Grid element:', grid);
    
    if (!grid) {
        console.error('[renderTemplates] ERROR: templates-grid element not found!');
        return;
    }

    if (editorState.templates.length === 0) {
        grid.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                <div class="empty-icon">📊</div>
                <div class="empty-title">No templates yet</div>
                <p>Create your first presentation template to get started</p>
                <button class="btn btn-primary" id="empty-create-btn" style="margin-top: 1rem;">
                    + Create Template
                </button>
            </div>
        `;
        const emptyBtn = document.getElementById('empty-create-btn');
        if (emptyBtn) emptyBtn.addEventListener('click', showStudio);
        return;
    }

    grid.innerHTML = editorState.templates.map((template, index) => `
        <div class="template-card" data-template-index="${index}">
            <div class="template-preview">
                <div class="template-preview-content">
                    <div class="template-preview-title">${template.slides} slides</div>
                </div>
            </div>
            <div class="template-info">
                <div class="template-name">${template.name}</div>
                <div class="template-meta">
                    <span>Edited ${template.lastEdited}</span>
                    <span>${template.slides} slides</span>
                </div>
                <div class="template-actions">
                    <button class="btn btn-secondary btn-sm template-edit-btn">
                        ✏️ Edit
                    </button>
                    <button class="btn btn-ghost btn-sm template-delete-btn" data-index="${index}">
                        🗑️
                    </button>
                </div>
            </div>
        </div>
    `).join('');

    // Bind card clicks
    grid.querySelectorAll('.template-card').forEach(card => {
        card.addEventListener('click', (e) => {
            if (!e.target.closest('.template-actions')) {
                showStudio();
            }
        });
    });

    grid.querySelectorAll('.template-edit-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            showStudio();
        });
    });

    grid.querySelectorAll('.template-delete-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const index = parseInt(btn.getAttribute('data-index'));
            removeTemplate(index);
            renderTemplates();
        });
    });
    console.log('[renderTemplates] Completed successfully');
}

// ─── Studio Functions ────────────────────────────────────────
function switchSidebarTab(tabName) {
    document.querySelectorAll('.sidebar-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`)?.classList.add('active');

    document.querySelectorAll('.sidebar-panel').forEach(panel => {
        panel.style.display = 'none';
    });
    const targetPanel = document.getElementById(`tab-${tabName}`);
    if (targetPanel) {
        targetPanel.style.display = 'block';
    }
}

function selectSlide(index) {
    editorState.selectedSlide = index;
    document.querySelectorAll('.slide-thumb').forEach((thumb, i) => {
        thumb.classList.toggle('active', i === index);
    });
}

function selectTheme(index) {
    editorState.themeSettings.colorIndex = index;
    document.querySelectorAll('.theme-preset').forEach((preset, i) => {
        preset.classList.toggle('active', i === index);
    });
}

function selectAnimationPack(index) {
    editorState.themeSettings.animationPack = index;
    // Only toggle in the Animation Packs section (first grid)
    const packsSection = document.querySelector('#tab-animation .sidebar-section:first-child .animation-packs-grid');
    if (packsSection) {
        packsSection.querySelectorAll('.animation-pack').forEach((pack, i) => {
            pack.classList.toggle('active', i === index);
        });
    }
}

function addQuickAnimation(type) {
    const timelineTrack = document.querySelector('.timeline-track:last-child .timeline-blocks');
    if (!timelineTrack) return;

    const newBlock = document.createElement('div');
    newBlock.className = 'timeline-block trigger-auto';
    newBlock.setAttribute('data-element', 'content');
    newBlock.setAttribute('data-animation', type);
    newBlock.setAttribute('data-trigger', 'auto');
    newBlock.setAttribute('data-delay', '0');
    newBlock.setAttribute('data-duration', '0.6');
    newBlock.textContent = type.charAt(0).toUpperCase() + type.slice(1);
    newBlock.addEventListener('click', function () { toggleBlockTrigger(this); });
    timelineTrack.insertBefore(newBlock, timelineTrack.lastElementChild);
}

function quickPrompt(type) {
    if (editorState.credits >= 5) {
        updateCredits(-5);
        refreshCreditsDisplay();
        showToast(`${type} template would be generated... (Demo)`, 'info');
    } else {
        showToast('Not enough credits! Need 5 credits.', 'warning');
    }
}

function refreshCreditsDisplay() {
    const el = document.getElementById('credits-count');
    if (el) el.textContent = editorState.credits;
}

// ─── Animation Play/Stop ─────────────────────────────────────
function handlePlayAnimation() {
    if (editorState.isAnimating) {
        stopAllAnimations();
    } else {
        playAllAnimations();
    }
}

// ─── Save / Export ───────────────────────────────────────────
async function handleSaveTemplate() {
    try {
        const result = await apiSaveTemplate(serializeState());
        showToast('Template saved successfully!', 'success');
        console.log('[Save]', result);
    } catch (e) {
        showToast('Failed to save template: ' + e.message, 'error');
    }
}

async function handleExportPPT() {
    if (editorState.credits < 5) {
        showToast('Not enough credits! Need 5 credits.', 'warning');
        return;
    }

    const exportBtn = document.querySelector('[id*="export"], .export-btn, [class*="export"]');
    setButtonLoading(exportBtn, true, 'Exporting...');

    try {
        updateCredits(-5);
        refreshCreditsDisplay();

        // First save to get/confirm a template_id
        let tid = editorState.template_id;
        if (!tid) {
            const saved = await apiSaveTemplate(serializeState());
            if (saved && saved.template && saved.template.id) {
                tid = saved.template.id;
                editorState.template_id = tid;
            }
        }
        if (!tid) {
            showToast('Please save the template first before exporting.', 'warning');
            return;
        }

        const result = await apiExportPPT(tid);
        if (result && result.download_url) {
            const a = document.createElement('a');
            a.href = result.download_url;
            a.download = 'template.pptx';
            a.click();
            showToast('Export complete! Download started.', 'success');
        } else {
            showToast(result.error || 'Export completely failed', 'error', 5000, {
                label: 'Retry',
                onClick: handleExportPPT
            });
        }
    } catch (e) {
        showToast('Export critical failure. Server unreachable.', 'error', 5000, {
            label: 'Retry',
            onClick: handleExportPPT
        });
    } finally {
        setButtonLoading(exportBtn, false);
    }
}

async function handleGenerateAI() {
    if (editorState.credits < 10) {
        showToast('Not enough credits! Need 10 credits.', 'warning');
        return;
    }

    const textarea = document.getElementById('ai-prompt-input');
    const prompt = textarea ? textarea.value.trim() : '';
    if (!prompt) {
        showToast('Please enter a prompt first.', 'warning');
        return;
    }

    const btn = document.getElementById('generate-ai-template');
    setButtonLoading(btn, true, 'Generating...');

    try {
        updateCredits(-10);
        refreshCreditsDisplay();

        const result = await generateTemplate(prompt);
        if (result && result.success && result.editor_state) {
            loadState(result.editor_state);
            showStudio();
            
            if (result.is_fallback) {
                showToast('AI generation failed, using fallback template', 'warning', 5000);
            } else {
                showToast('Template generated! Check the studio.', 'success');
            }
        } else {
            showToast(result?.error || 'System failed to parse prompt.', 'error');
        }
    } catch (e) {
        showToast('AI generation failed: ' + e.message, 'error');
    } finally {
        setButtonLoading(btn, false);
    }
}

function showAnimationPicker() {
    showToast('Animation picker coming soon!', 'info');
}

// ─── Mobile Panel Functions ──────────────────────────────────
function toggleSidebar() {
    document.getElementById('studio-sidebar')?.classList.toggle('open');
    document.getElementById('overlay')?.classList.toggle('visible');
    document.getElementById('studio-properties')?.classList.remove('open');
}

function toggleProperties() {
    document.getElementById('studio-properties')?.classList.toggle('open');
    document.getElementById('overlay')?.classList.toggle('visible');
    document.getElementById('studio-sidebar')?.classList.remove('open');
}

function closeAllPanels() {
    document.getElementById('studio-sidebar')?.classList.remove('open');
    document.getElementById('studio-properties')?.classList.remove('open');
    document.getElementById('overlay')?.classList.remove('visible');
}

// ─── Safe Event Listener Attachment Helper ──────────────────
function safeAttach(element, event, handler, name = 'unknown') {
    try {
        if (!element) {
            console.warn(`[safeAttach] Element not found for ${name}`);
            return false;
        }
        if (!handler || typeof handler !== 'function') {
            console.error(`[safeAttach] Invalid handler for ${name}:`, handler);
            return false;
        }
        element.addEventListener(event, handler);
        console.log(`[safeAttach] ✓ ${name}`);
        return true;
    } catch (error) {
        console.error(`[safeAttach] Error attaching ${name}:`, error);
        return false;
    }
}

// ─── Bind All Event Listeners ────────────────────────────────
function bindEvents() {
    console.log('[bindEvents] Starting to attach event listeners');
    
    // DIAGNOSTIC: Test basic button finding
    const testButtons = {
        themeToggles: document.querySelectorAll('.theme-toggle'),
        loginPageBtns: document.querySelectorAll('#landing-page .btn-ghost'),
        heroButtons: document.querySelectorAll('.hero-actions .btn-primary'),
        landingLoginById: document.getElementById('landing-login-btn'),
        landingSignupById: document.getElementById('landing-signup-btn'),
        heroStartById: document.getElementById('hero-start-btn'),
        heroDemoById: document.getElementById('hero-demo-btn'),
        ctaSignupById: document.getElementById('cta-signup-btn'),
    };
    console.log('[bindEvents] Diagnostic - buttons found:', {
        themeToggles: testButtons.themeToggles.length,
        loginPageBtns: testButtons.loginPageBtns.length,
        heroButtons: testButtons.heroButtons.length,
        landingLoginById: !!testButtons.landingLoginById,
        landingSignupById: !!testButtons.landingSignupById,
        heroStartById: !!testButtons.heroStartById,
        heroDemoById: !!testButtons.heroDemoById,
        ctaSignupById: !!testButtons.ctaSignupById,
    });
    
    // Theme toggles
    let toggleCount = 0;
    document.querySelectorAll('.theme-toggle').forEach(btn => {
        if (safeAttach(btn, 'click', toggleTheme, `Theme Toggle ${++toggleCount}`)) {
            // Attached successfully
        }
    });
    console.log(`[bindEvents] Theme toggles attached (${toggleCount} total)`);

    // Landing page nav links (no-ops)
    document.querySelectorAll('.landing-nav a').forEach(link => {
        link.addEventListener('click', (e) => e.preventDefault());
    });

    // Landing page auth buttons
    const loginBtn = document.querySelector('#landing-page .btn-ghost');
    const loginBtnById = document.getElementById('landing-login-btn');
    const actualLoginBtn = loginBtn || loginBtnById;
    safeAttach(actualLoginBtn, 'click', () => showAuth('login'), 'Landing Login Button');

    const signupBtn = document.querySelector('#landing-page .btn-primary');
    const signupBtnById = document.getElementById('landing-signup-btn');
    const actualSignupBtn = signupBtn || signupBtnById;
    safeAttach(actualSignupBtn, 'click', () => showAuth('register'), 'Landing Signup Button');

    // Hero CTA
    const heroStartBtn = document.getElementById('hero-start-btn') || document.querySelector('.hero-actions .btn-primary');
    safeAttach(heroStartBtn, 'click', showDashboard, 'Hero Start Button');

    const heroDemoBtn = document.getElementById('hero-demo-btn') || document.querySelector('.hero-actions .btn-secondary');
    safeAttach(heroDemoBtn, 'click', (e) => e.preventDefault(), 'Hero Demo Button');

    // CTA section
    const ctaBtn = document.getElementById('cta-signup-btn') || document.querySelector('.cta-section .btn-primary');
    safeAttach(ctaBtn, 'click', () => showAuth('register'), 'CTA Signup Button');

    // API Usage Modal Events
    const apiUsageBadge = document.getElementById('api-usage-badge');
    safeAttach(apiUsageBadge, 'click', showUsageModal, 'API Usage Badge');

    const closeUsageBtn = document.getElementById('close-usage-modal');
    safeAttach(closeUsageBtn, 'click', closeUsageModal, 'Close Usage Modal Btn');

    // Login form
    const loginForm = document.querySelector('#login-page .auth-form');
    if (loginForm) loginForm.addEventListener('submit', handleLogin);

    // Login page links
    const loginSignupLink = document.querySelector('#login-page .form-footer a');
    if (loginSignupLink) loginSignupLink.addEventListener('click', (e) => { e.preventDefault(); showAuth('register'); });

    const loginBackBtn = document.querySelector('#login-page .btn-ghost');
    if (loginBackBtn) loginBackBtn.addEventListener('click', () => showPage('landing-page'));

    // Register form
    const registerForm = document.querySelector('#register-page .auth-form');
    if (registerForm) registerForm.addEventListener('submit', handleRegister);

    // Register page links
    const registerLoginLink = document.querySelector('#register-page .form-footer a');
    if (registerLoginLink) registerLoginLink.addEventListener('click', (e) => { e.preventDefault(); showAuth('login'); });

    const registerBackBtn = document.querySelector('#register-page .btn-ghost');
    if (registerBackBtn) registerBackBtn.addEventListener('click', () => showPage('landing-page'));

    // Social buttons (no-ops)
    document.querySelectorAll('.social-btn').forEach(btn => {
        btn.addEventListener('click', (e) => e.preventDefault());
    });

    // Dashboard: Create New Template
    const createNewBtn = document.querySelector('#dashboard-page .btn-primary');
    if (createNewBtn) createNewBtn.addEventListener('click', showStudio);

    // Studio navbar: Exit
    const exitBtn = document.querySelector('.studio-nav-center .btn-ghost');
    if (exitBtn) exitBtn.addEventListener('click', () => showPage('dashboard-page'));

    // Studio navbar: Save
    const saveBtn = document.getElementById('save-template-btn');
    if (saveBtn) saveBtn.addEventListener('click', handleSaveTemplate);

    // Studio navbar: Export
    const exportBtn = document.getElementById('export-pptx-btn');
    if (exportBtn) exportBtn.addEventListener('click', handleExportPPT);

    // Mobile sidebar toggle
    const mobileToggleBtn = document.querySelector('.mobile-toggle');
    if (mobileToggleBtn) mobileToggleBtn.addEventListener('click', toggleSidebar);

    // Sidebar panel close buttons
    document.querySelectorAll('.panel-close').forEach(btn => {
        const panel = btn.closest('.studio-sidebar');
        if (panel) {
            btn.addEventListener('click', toggleSidebar);
        } else {
            btn.addEventListener('click', toggleProperties);
        }
    });

    // Sidebar tabs
    document.querySelectorAll('.sidebar-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const tabName = tab.getAttribute('data-tab');
            if (tabName) switchSidebarTab(tabName);
        });
    });

    // Slide thumbnails
    document.querySelectorAll('.slide-thumb').forEach((thumb, i) => {
        thumb.addEventListener('click', () => selectSlide(i));
    });

    // Theme presets
    document.querySelectorAll('.theme-preset').forEach((preset, i) => {
        preset.addEventListener('click', () => selectTheme(i));
    });

    // Animation packs (first section)
    const animPacksSection = document.querySelector('#tab-animation .sidebar-section:first-child .animation-packs-grid');
    if (animPacksSection) {
        animPacksSection.querySelectorAll('.animation-pack').forEach((pack, i) => {
            pack.addEventListener('click', () => selectAnimationPack(i));
        });
    }

    // Quick Add animations
    const quickAddSection = document.querySelector('#tab-animation .sidebar-section:nth-child(2) .animation-packs-grid');
    if (quickAddSection) {
        const quickPacks = quickAddSection.querySelectorAll('.animation-pack');
        const quickTypes = ['fadeIn', 'slideUp', 'scaleIn', 'pulse'];
        quickPacks.forEach((pack, i) => {
            pack.addEventListener('click', () => addQuickAnimation(quickTypes[i]));
        });
    }

    // AI tab: generate & quick prompts
    const generateBtn = document.getElementById('generate-ai-template');
    if (generateBtn) generateBtn.addEventListener('click', handleGenerateAI);

    const promptTypes = ['business', 'creative', 'minimal', 'bold'];
    const quickPromptSection = document.querySelector('#tab-ai .sidebar-section:nth-child(2) .animation-packs-grid');
    if (quickPromptSection) {
        quickPromptSection.querySelectorAll('.animation-pack').forEach((pack, i) => {
            pack.addEventListener('click', () => quickPrompt(promptTypes[i]));
        });
    }

    // Play animation button
    const playBtn = document.getElementById('play-animation-btn');
    if (playBtn) playBtn.addEventListener('click', handlePlayAnimation);

    // Timeline blocks: toggle trigger (placeholder - timeline system needs full implementation)
    // document.querySelectorAll('.timeline-block[data-animation]').forEach(block => {
    //     block.addEventListener('click', function () { toggleBlockTrigger(this); });
    // });

    // Timeline "+" buttons (placeholder - timeline system needs full implementation)
    // document.querySelectorAll('.timeline-block:not([data-animation])').forEach(block => {
    //     if (block.textContent.trim() === '+') {
    //         block.addEventListener('click', function () { addAnimationBlockToTrack(this); });
    //     }
    // });

    // Add Animation to Element button
    const addAnimBtn = document.querySelector('.add-animation-btn');
    if (addAnimBtn) addAnimBtn.addEventListener('click', showAnimationPicker);

    // Reset animation button
    const resetBtn = document.querySelector('.timeline-actions .btn-ghost');
    if (resetBtn) resetBtn.addEventListener('click', () => resetAnimations());

    // Overlay
    const overlay = document.getElementById('overlay');
    if (overlay) overlay.addEventListener('click', closeAllPanels);
}

// ─── Initialize ──────────────────────────────────────────────
try {
    document.addEventListener('DOMContentLoaded', () => {
        try {
            console.log('[Init] DOMContentLoaded fired');
            initTheme();
            renderTemplates();
            console.log('[Init] Calling bindEvents()');
            bindEvents();
            console.log('[Init] bindEvents() completed');

    // ── Autosave (10s interval, dirty-tracking) ─────
    initAutosave(
        async () => {
            if (editorState.currentPage === 'studio-page') {
                await apiSaveTemplate(serializeState());
            }
        },
        () => serializeState(),
        10000
    );

    // ── Keyboard Shortcuts ─────────────────────
    initKeyboardShortcuts();

    // Ctrl+S — Immediate save
    registerShortcut('ctrl+s', async () => {
        if (editorState.currentPage === 'studio-page') {
            await forceSave();
            showToast('Template saved!', 'success');
        }
    });

    // Ctrl+D — Duplicate active slide (placeholder — extend later)
    registerShortcut('ctrl+d', () => {
        if (editorState.currentPage === 'studio-page') {
            const currentSlide = editorState.slides[editorState.selectedSlide];
            if (currentSlide) {
                const cloned = JSON.parse(JSON.stringify(currentSlide));
                cloned.id = `slide_${Date.now()}`;
                cloned.title = cloned.title + ' (Copy)';
                editorState.slides.push(cloned);
                triggerAutosave();
            }
        }
    });

    // Escape — Close mobile panels
    registerShortcut('escape', closeAllPanels);

    // ── Timeline Resize ───────────────────────
    initTimelineResize();

    // Reset timeline button
    const resetTimelineBtn = document.getElementById('reset-timeline-btn');
    if (resetTimelineBtn) {
        resetTimelineBtn.addEventListener('click', () => {
            resetAnimations();
            renderTimelineBlocks();
        });
    }
        } catch (error) {
            console.error('[Init] Error in DOMContentLoaded handler:', error);
            console.error('[Init] Error stack:', error.stack);
        }
    });
} catch (error) {
    console.error('[Init] Fatal error setting up event listener:', error);
}

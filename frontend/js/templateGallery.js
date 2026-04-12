/**
 * templateGallery.js
 * Prebuilt Template Gallery UI component
 * Displays, filters, and manages prebuilt templates with category support
 */

import { getPrebuiltTemplates, downloadPrebuiltTemplate } from './api.js';

const CATEGORY_CONFIG = {
    all: { label: 'All Templates', icon: '📋', color: '#6366f1' },
    business: { label: 'Business', icon: '💼', color: '#3b82f6' },
    marketing: { label: 'Marketing', icon: '📢', color: '#8b5cf6' },
    education: { label: 'Education', icon: '📚', color: '#10b981' }
};

class TemplateGallery {
    constructor() {
        this.container = document.getElementById('templates-gallery-grid');
        this.filterContainer = document.getElementById('gallery-filters');
        this.templates = [];
        this.activeCategory = 'all';
        this.isLoading = false;
        this.error = null;
    }

    /**
     * Initialize gallery and load templates
     */
    async init() {
        console.log('[TemplateGallery] Initializing...');
        this.renderFilters();
        await this.loadTemplates();
    }

    /**
     * Render category filter pills
     */
    renderFilters() {
        if (!this.filterContainer) return;

        this.filterContainer.innerHTML = '';
        Object.entries(CATEGORY_CONFIG).forEach(([key, config]) => {
            const pill = document.createElement('button');
            pill.className = `gallery-filter-pill${key === this.activeCategory ? ' active' : ''}`;
            pill.dataset.category = key;
            pill.innerHTML = `<span class="filter-icon">${config.icon}</span> ${config.label}`;
            pill.addEventListener('click', () => this.filterByCategory(key));
            this.filterContainer.appendChild(pill);
        });
    }

    /**
     * Filter templates by category
     */
    async filterByCategory(category) {
        if (category === this.activeCategory && this.templates.length > 0) return;

        this.activeCategory = category;

        // Update active pill
        this.filterContainer.querySelectorAll('.gallery-filter-pill').forEach(pill => {
            pill.classList.toggle('active', pill.dataset.category === category);
        });

        await this.loadTemplates();
    }

    /**
     * Fetch templates from API
     */
    async loadTemplates() {
        if (this.isLoading) return;

        this.isLoading = true;
        this.showLoading();

        try {
            const apiCategory = this.activeCategory === 'all' ? '' : this.activeCategory;
            console.log('[TemplateGallery] Fetching templates...', apiCategory || 'all');
            this.templates = await getPrebuiltTemplates(apiCategory);

            if (!this.templates || this.templates.length === 0) {
                this.showEmpty();
                return;
            }

            console.log(`[TemplateGallery] Loaded ${this.templates.length} templates`);
            this.render();

        } catch (err) {
            console.error('[TemplateGallery] Error loading templates:', err);
            this.error = err.message || 'Failed to load templates';
            this.showError();
        } finally {
            this.isLoading = false;
        }
    }

    /**
     * Render all template cards in the gallery grid
     */
    render() {
        if (!this.container) {
            console.error('[TemplateGallery] Container not found');
            return;
        }

        this.container.innerHTML = '';
        this.templates.forEach((template, index) => {
            const card = this.createTemplateCard(template, index);
            this.container.appendChild(card);
        });
    }

    /**
     * Create a template card element
     */
    createTemplateCard(template, index) {
        const categoryConfig = CATEGORY_CONFIG[template.category] || CATEGORY_CONFIG.business;

        const card = document.createElement('div');
        card.className = 'gallery-card';
        card.style.animationDelay = `${index * 0.05}s`;
        card.innerHTML = `
            <div class="gallery-card-preview">
                <img
                    src="${template.preview_image_url || 'https://placehold.co/640x360/1e1b4b/6366f1?text=' + encodeURIComponent(template.name)}"
                    alt="${this.escapeHtml(template.name || 'Presentation Template')}"
                    class="gallery-card-image"
                    loading="lazy"
                    onerror="this.src='https://placehold.co/640x360/1e1b4b/6366f1?text=Template'"
                />
                <div class="gallery-card-overlay">
                    <button class="btn btn-primary btn-download" id="download-btn-${template.id}" data-template-id="${template.id}">
                        <span class="btn-download-icon">⬇</span>
                        Download .pptx
                    </button>
                </div>
            </div>
            <div class="gallery-card-body">
                <div class="gallery-card-category" style="--cat-color: ${categoryConfig.color}">
                    ${categoryConfig.icon} ${categoryConfig.label}
                </div>
                <h3 class="gallery-card-name">${this.escapeHtml(template.name)}</h3>
                <p class="gallery-card-desc">${this.escapeHtml(template.description)}</p>
            </div>
        `;

        // Download handler
        const downloadBtn = card.querySelector('.btn-download');
        downloadBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            this.handleDownload(template.id, template.name);
        });

        return card;
    }

    /**
     * Handle template download
     */
    async handleDownload(templateId, templateName) {
        const btn = document.getElementById(`download-btn-${templateId}`);
        if (!btn) return;
        const originalText = btn.innerHTML;

        try {
            btn.disabled = true;
            btn.innerHTML = '<span class="btn-download-icon spinning">⏳</span> Downloading...';

            const result = await downloadPrebuiltTemplate(templateId);

            if (!result || !result.success) {
                throw new Error(result?.error || 'Download failed');
            }

            this.triggerDownload(result.download_url, templateName);

            btn.innerHTML = '<span class="btn-download-icon">✓</span> Downloaded!';
            btn.classList.add('success');

            setTimeout(() => {
                btn.disabled = false;
                btn.innerHTML = originalText;
                btn.classList.remove('success');
            }, 2500);

        } catch (err) {
            console.error('[TemplateGallery] Download error:', err);
            btn.innerHTML = '<span class="btn-download-icon">✗</span> Error';
            btn.classList.add('error');
            this.showToast(`Failed to download "${templateName}"`, 'error');

            setTimeout(() => {
                btn.disabled = false;
                btn.innerHTML = originalText;
                btn.classList.remove('error');
            }, 2500);
        }
    }

    /**
     * Trigger browser download
     */
    triggerDownload(url, filename) {
        const link = document.createElement('a');
        link.href = url;
        link.download = filename.replace(/\s+/g, '_') + '.pptx';
        link.target = '_blank';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }

    /**
     * Show loading skeleton state
     */
    showLoading() {
        if (!this.container) return;
        this.container.innerHTML = `
            <div class="gallery-state-wrapper">
                <div class="loading-spinner"></div>
                <p class="loading-text">Loading templates...</p>
            </div>
        `;
    }

    /**
     * Show empty state
     */
    showEmpty() {
        if (!this.container) return;
        const isAll = this.activeCategory === 'all';
        const catLabel = CATEGORY_CONFIG[this.activeCategory]?.label || 'Selected';
        this.container.innerHTML = `
            <div class="gallery-state-wrapper">
                <div class="empty-icon">📦</div>
                <h3>${isAll ? 'No Templates Available' : `No ${catLabel} Templates`}</h3>
                <p>No templates found${!isAll ? ' in this category' : ''}. Check back soon!</p>
                ${!isAll ? '<button class="btn btn-secondary" id="reset-filter-btn">Show All Templates</button>' : ''}
            </div>
        `;

        const resetBtn = this.container.querySelector('#reset-filter-btn');
        if (resetBtn) {
            resetBtn.addEventListener('click', () => this.filterByCategory('all'));
        }
    }

    /**
     * Show error state
     */
    showError() {
        if (!this.container) return;
        this.container.innerHTML = `
            <div class="gallery-state-wrapper">
                <div class="error-icon">⚠️</div>
                <h3>Failed to Load Templates</h3>
                <p>${this.escapeHtml(this.error || 'Unknown error')}</p>
                <button class="btn btn-secondary" id="retry-btn">Retry</button>
            </div>
        `;

        const retryBtn = this.container.querySelector('#retry-btn');
        if (retryBtn) {
            retryBtn.addEventListener('click', () => this.loadTemplates());
        }
    }

    /**
     * Show toast notification
     */
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => toast.classList.add('show'), 10);
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => document.body.removeChild(toast), 300);
        }, 3000);
    }

    /**
     * Escape HTML
     */
    escapeHtml(text) {
        if (!text) return '';
        const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
        return text.replace(/[&<>"']/g, m => map[m]);
    }

    /**
     * Refresh gallery
     */
    async refresh() {
        await this.loadTemplates();
    }
}

// ── Auto-initialize when gallery page becomes visible ──────────
let galleryInstance = null;

export function initGallery() {
    if (!galleryInstance) {
        galleryInstance = new TemplateGallery();
        galleryInstance.init();
        window.templateGallery = galleryInstance;
    } else {
        galleryInstance.refresh();
    }
}

// Also auto-init if the container already exists on DOMContentLoaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        if (document.getElementById('templates-gallery-grid')) {
            initGallery();
        }
    });
} else {
    if (document.getElementById('templates-gallery-grid')) {
        initGallery();
    }
}

export { TemplateGallery };

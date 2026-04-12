/**
 * editorState.js
 * Global editor state object for the PPT Template Designer.
 * Manages templates, slides, animations, theme, and elements.
 */

export const editorState = {
    // Current template being edited
    template_id: null,

    // Current page/view
    currentPage: 'landing-page',

    // UI theme: 'light' or 'dark'
    theme: 'light',

    // User credits
    credits: 50,

    // All saved templates (dashboard list)
    templates: [
        { id: 1, name: 'Marketing Presentation', lastEdited: '2 hours ago', slides: 5 },
        { id: 2, name: 'Product Launch', lastEdited: 'Yesterday', slides: 8 },
        { id: 3, name: 'Quarterly Review', lastEdited: '3 days ago', slides: 12 },
        { id: 4, name: 'Startup Pitch', lastEdited: '1 week ago', slides: 10 },
    ],

    // Currently selected slide index
    selectedSlide: 0,

    // Whether animation is playing
    isAnimating: false,

    // Slides array — each slide has its own elements
    slides: [
        {
            id: "slide_1",
            title: "Title Slide",
            elements: [
                {
                    id: "title_1",
                    type: "text",
                    content: "AI-Powered Presentations",
                    x: 0.5,
                    y: 0.15
                },
                {
                    id: "subtitle_1",
                    type: "text",
                    content: "Create. Animate. Export.",
                    x: 0.5,
                    y: 0.35
                },
                {
                    id: "content_1",
                    type: "grid",
                    content: [
                        { icon: "🎨", text: "Custom Designs" },
                        { icon: "⚡", text: "AI Powered" },
                        { icon: "📦", text: "Easy Export" }
                    ],
                    x: 0.5,
                    y: 0.55
                }
            ]
        },
        {
            id: "slide_2",
            title: "Content Slide",
            elements: []
        },
        {
            id: "slide_3",
            title: "Stats Slide",
            elements: []
        }
    ],

    // Animations array — references element IDs
    // `start` = absolute start time in seconds, `duration` = length in seconds
    animations: [
        {
            element: "title_1",
            animation: "fadeIn",
            trigger: "auto",
            start: 0,
            delay: 0,
            duration: 0.6
        },
        {
            element: "subtitle_1",
            animation: "slideUp",
            trigger: "auto",
            start: 0.3,
            delay: 0.3,
            duration: 0.6
        },
        {
            element: "content_1",
            animation: "scaleIn",
            trigger: "click",
            start: 0,
            delay: 0,
            duration: 0.6
        },
        {
            element: "content_1",
            animation: "pulse",
            trigger: "auto",
            start: 0.6,
            delay: 0,
            duration: 2.0
        }
    ],

    // Current theme settings
    themeSettings: {
        colorIndex: 0,
        fontIndex: 0,
        animationPack: 0
    },

    // All available elements on current slide (flat reference)
    elements: []
};

/**
 * Get the current slide object
 */
export function getCurrentSlide() {
    return editorState.slides[editorState.selectedSlide] || null;
}

/**
 * Get animations for a specific element
 */
export function getAnimationsForElement(elementId) {
    return editorState.animations.filter(a => a.element === elementId);
}

/**
 * Add a new animation entry
 */
export function addAnimation(animation) {
    editorState.animations.push(animation);
}

/**
 * Remove an animation by index
 */
export function removeAnimation(index) {
    editorState.animations.splice(index, 1);
}

/**
 * Update an animation at the given index
 * @param {number} index - Index in animations array
 * @param {Object} updates - Fields to update (start, duration, etc.)
 */
export function updateAnimation(index, updates) {
    if (index >= 0 && index < editorState.animations.length) {
        Object.assign(editorState.animations[index], updates);
    }
}

/**
 * Update credits count
 */
export function updateCredits(amount) {
    editorState.credits += amount;
    return editorState.credits;
}

/**
 * Set current template id
 */
export function setTemplateId(id) {
    editorState.template_id = id;
}

/**
 * Delete a template by index
 */
export function deleteTemplate(index) {
    editorState.templates.splice(index, 1);
}

/**
 * Serialize the editor state for saving to backend
 */
export function serializeState() {
    // Try to read the template name from the editor title field if present
    const nameEl = document.getElementById('template-name-input') || document.querySelector('.breadcrumb-current');
    const name = nameEl ? (nameEl.value || nameEl.textContent || 'Untitled') : 'Untitled';

    return {
        template_id: editorState.template_id,
        name,
        editor_state_version: 1,
        slides: editorState.slides,
        animations: editorState.animations,
        theme: editorState.themeSettings,
        elements: editorState.elements
    };
}

/**
 * Load state from backend data
 */
export function loadState(data) {
    if (data.template_id) editorState.template_id = data.template_id;
    if (data.slides) editorState.slides = data.slides;
    if (data.animations) editorState.animations = data.animations;
    if (data.theme) editorState.themeSettings = data.theme;
    if (data.elements) editorState.elements = data.elements;
}

/**
 * animationEngine.js
 * Animation engine for processing timeline blocks and triggering slide animations.
 * Reads animation data attributes from timeline blocks and syncs with canvas preview.
 */

import { editorState } from './editorState.js';

/**
 * Read all timeline blocks from the DOM and return structured animation data
 * @returns {Array<Object>} Array of animation objects
 */
export function readTimelineBlocks() {
    const blocks = document.querySelectorAll('.timeline-block[data-animation]');
    const animations = [];

    blocks.forEach(block => {
        animations.push({
            element: block.getAttribute('data-element'),
            animation: block.getAttribute('data-animation'),
            trigger: block.getAttribute('data-trigger') || 'auto',
            delay: parseFloat(block.getAttribute('data-delay') || 0),
            duration: parseFloat(block.getAttribute('data-duration') || 0.6)
        });
    });

    return animations;
}

/**
 * Sync editor state animations with DOM timeline blocks
 */
export function syncAnimationsFromDOM() {
    editorState.animations = readTimelineBlocks();
}

/**
 * Trigger a single animation on an element
 * @param {string} elementId - The data-element-id of the target element
 * @param {string} animationType - Animation name (fadeIn, slideUp, scaleIn, etc.)
 * @param {number} delay - Delay in seconds before animation starts
 * @param {number} duration - Duration in seconds
 */
export function triggerAnimation(elementId, animationType, delay = 0, duration = 0.6) {
    const element = document.querySelector(`[data-element-id="${elementId}"], #${elementId}`);
    if (!element) {
        console.warn(`[AnimationEngine] Element not found: ${elementId}`);
        return;
    }

    const animClass = `animate-${animationType.replace(/([A-Z])/g, '-$1').toLowerCase()}`;

    setTimeout(() => {
        element.style.animationDuration = `${duration}s`;
        element.classList.add(animClass);

        element.addEventListener('animationend', () => {
            // Keep final state but remove the animation class to allow replays
        }, { once: true });
    }, delay * 1000);
}

/**
 * Play all animations for the current slide in sequence
 */
export function playAllAnimations() {
    if (editorState.isAnimating) return;
    editorState.isAnimating = true;

    const canvas = document.getElementById('canvas-slide');
    if (canvas) {
        canvas.classList.add('animating');
    }

    const playBtn = document.getElementById('play-animation-btn');
    if (playBtn) {
        playBtn.textContent = '⏹';
    }

    // Reset and replay
    if (canvas) {
        setTimeout(() => {
            canvas.classList.remove('animating');
            void canvas.offsetWidth; // Trigger reflow
            canvas.classList.add('animating');
        }, 50);
    }
}

/**
 * Stop all currently running animations
 */
export function stopAllAnimations() {
    const canvas = document.getElementById('canvas-slide');
    if (canvas) {
        canvas.classList.remove('animating');
    }
    editorState.isAnimating = false;

    const playBtn = document.getElementById('play-animation-btn');
    if (playBtn) {
        playBtn.textContent = '▶';
    }
}

/**
 * Reset all slide element positions to their initial (pre-animation) state
 */
export function resetAnimations() {
    stopAllAnimations();
    const canvas = document.getElementById('canvas-slide');
    canvas.classList.remove('animating');

    const title = document.getElementById('slide-title');
    const subtitle = document.getElementById('slide-subtitle');
    const content = document.getElementById('slide-content');

    if (title) {
        title.style.opacity = '0';
        title.style.transform = 'translateY(20px)';
    }
    if (subtitle) {
        subtitle.style.opacity = '0';
        subtitle.style.transform = 'translateY(20px)';
    }
    if (content) {
        content.style.opacity = '0';
        content.style.transform = 'translateY(20px)';
    }
}

/**
 * Toggle trigger type on a timeline block between 'auto' and 'click'
 * @param {HTMLElement} blockElement - The timeline block DOM element
 */
export function toggleBlockTrigger(blockElement) {
    if (blockElement.classList.contains('trigger-click')) {
        blockElement.classList.remove('trigger-click');
        blockElement.classList.add('trigger-auto');
        blockElement.setAttribute('data-trigger', 'auto');
    } else if (blockElement.classList.contains('trigger-auto')) {
        blockElement.classList.remove('trigger-auto');
        blockElement.classList.add('trigger-click');
        blockElement.setAttribute('data-trigger', 'click');
    }
    // Sync back to state
    syncAnimationsFromDOM();
}

/**
 * Add a new animation block to a timeline track
 * @param {HTMLElement} addButton - The "+" button element in the track
 */
export function addAnimationBlockToTrack(addButton) {
    const animations = ['Fade In', 'Fade Out', 'Slide Up', 'Slide Down', 'Slide Left', 'Slide Right', 'Scale In', 'Scale Out', 'Pulse', 'Bounce', 'Spin'];
    const randomAnim = animations[Math.floor(Math.random() * animations.length)];
    const animKey = randomAnim.replace(/\s+/g, '');
    const animKeyCamel = animKey.charAt(0).toLowerCase() + animKey.slice(1);

    // Determine which element this track belongs to
    const track = addButton.closest('.timeline-track');
    const elementName = track ? track.querySelector('.timeline-element')?.textContent?.trim().toLowerCase() : 'unknown';

    const newBlock = document.createElement('div');
    newBlock.className = 'timeline-block trigger-auto';
    newBlock.setAttribute('data-element', elementName);
    newBlock.setAttribute('data-animation', animKeyCamel);
    newBlock.setAttribute('data-trigger', 'auto');
    newBlock.setAttribute('data-delay', '0');
    newBlock.setAttribute('data-duration', '0.6');
    newBlock.textContent = randomAnim;

    addButton.parentNode.insertBefore(newBlock, addButton);
    syncAnimationsFromDOM();
}

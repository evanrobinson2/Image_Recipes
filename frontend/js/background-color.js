// Extract color from background image and apply complementary color to containers

/**
 * Get the dominant color from an image
 * @param {string} imageUrl - URL of the image
 * @returns {Promise<{r: number, g: number, b: number}>} RGB color object
 */
async function getDominantColor(imageUrl) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        
        img.onload = function() {
            try {
                const canvas = document.createElement('canvas');
                const ctx = canvas.getContext('2d');
                
                // Set canvas size (sample at reasonable resolution for performance)
                const sampleSize = 100;
                canvas.width = sampleSize;
                canvas.height = sampleSize;
                
                // Draw image to canvas
                ctx.drawImage(img, 0, 0, sampleSize, sampleSize);
                
                // Get image data
                const imageData = ctx.getImageData(0, 0, sampleSize, sampleSize);
                const data = imageData.data;
                
                // Calculate average color
                let r = 0, g = 0, b = 0, count = 0;
                
                // Sample every 4th pixel for performance
                for (let i = 0; i < data.length; i += 16) {
                    r += data[i];
                    g += data[i + 1];
                    b += data[i + 2];
                    count++;
                }
                
                r = Math.round(r / count);
                g = Math.round(g / count);
                b = Math.round(b / count);
                
                resolve({ r, g, b });
            } catch (error) {
                reject(error);
            }
        };
        
        img.onerror = reject;
        img.src = imageUrl;
    });
}

/**
 * Calculate a complementary color (opposite on color wheel)
 * @param {number} r - Red component (0-255)
 * @param {number} g - Green component (0-255)
 * @param {number} b - Blue component (0-255)
 * @returns {{r: number, g: number, b: number}} Complementary RGB color
 */
function getComplementaryColor(r, g, b) {
    // Convert to HSL
    const hsl = rgbToHsl(r, g, b);
    
    // Shift hue by 180 degrees for complementary color
    hsl.h = (hsl.h + 180) % 360;
    
    // Convert back to RGB
    return hslToRgb(hsl.h, hsl.s, hsl.l);
}

/**
 * Convert RGB to HSL
 */
function rgbToHsl(r, g, b) {
    r /= 255;
    g /= 255;
    b /= 255;
    
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    let h, s, l = (max + min) / 2;
    
    if (max === min) {
        h = s = 0; // achromatic
    } else {
        const d = max - min;
        s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
        
        switch (max) {
            case r: h = ((g - b) / d + (g < b ? 6 : 0)) / 6; break;
            case g: h = ((b - r) / d + 2) / 6; break;
            case b: h = ((r - g) / d + 4) / 6; break;
        }
    }
    
    return { h: h * 360, s, l };
}

/**
 * Convert HSL to RGB
 */
function hslToRgb(h, s, l) {
    h /= 360;
    let r, g, b;
    
    if (s === 0) {
        r = g = b = l; // achromatic
    } else {
        const hue2rgb = (p, q, t) => {
            if (t < 0) t += 1;
            if (t > 1) t -= 1;
            if (t < 1/6) return p + (q - p) * 6 * t;
            if (t < 1/2) return q;
            if (t < 2/3) return p + (q - p) * (2/3 - t) * 6;
            return p;
        };
        
        const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
        const p = 2 * l - q;
        r = hue2rgb(p, q, h + 1/3);
        g = hue2rgb(p, q, h);
        b = hue2rgb(p, q, h - 1/3);
    }
    
    return {
        r: Math.round(r * 255),
        g: Math.round(g * 255),
        b: Math.round(b * 255)
    };
}

/**
 * Get transparency value from localStorage or use default
 */
function getTransparencyValue() {
    const saved = localStorage.getItem('container-transparency');
    return saved !== null ? parseInt(saved, 10) : 85; // Default to 85%
}

/**
 * Apply white semi-transparent backgrounds to containers so background image shows through
 * @param {number} transparency - Transparency value (0-100)
 */
function applyColorToContainers(transparency = null) {
    // Use saved transparency or provided value
    const transparencyValue = transparency !== null ? transparency : getTransparencyValue();
    const opacity = transparencyValue / 100;
    const elevatedOpacity = Math.min(opacity + 0.1, 1.0); // Headers slightly more opaque
    
    const color = `rgba(255, 255, 255, ${opacity})`;
    const colorElevated = `rgba(255, 255, 255, ${elevatedOpacity})`;
    // Fade should be slightly more opaque than the container for visibility
    const fadeOpacity = Math.min(opacity + 0.15, 1.0);
    const fadeColor = `rgba(255, 255, 255, ${fadeOpacity})`;
    
    // Apply to main containers
    const containers = [
        '.ingredient-tray',
        '.recipe-workspace',
        '.gallery-column',
        '.layout2-inventory',
        '.layout2-recipe',
        '.layout2-gallery'
    ];
    
    containers.forEach(selector => {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => {
            el.style.backgroundColor = color;
        });
    });
    
    // Apply elevated color to headers
    const headers = [
        '.tray-header',
        '.workspace-header',
        '.gallery-header'
    ];
    
    headers.forEach(selector => {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => {
            el.style.backgroundColor = colorElevated;
        });
    });
    
    // Update fade gradients to match container background
    const fadeElements = document.querySelectorAll('.ingredients-grid, .layout2-inventory-scroll');
    fadeElements.forEach(element => {
        element.style.setProperty('--fade-color', fadeColor);
    });
}

/**
 * Initialize background color extraction and application
 */
async function initializeBackgroundColor() {
    try {
        // Apply white semi-transparent backgrounds to containers
        // This allows the background image to show through without color tinting
        applyColorToContainers();
    } catch (error) {
        console.error('Failed to initialize background colors:', error);
        // Fallback to default colors if initialization fails
    }
}

/**
 * Setup transparency slider
 */
function setupTransparencySlider() {
    const slider = document.getElementById('transparency-slider');
    const valueDisplay = document.getElementById('transparency-value');
    
    if (!slider || !valueDisplay) return;
    
    // Load saved value
    const savedValue = getTransparencyValue();
    slider.value = savedValue;
    valueDisplay.textContent = `${savedValue}%`;
    
    // Update on change
    slider.addEventListener('input', (e) => {
        const value = parseInt(e.target.value, 10);
        valueDisplay.textContent = `${value}%`;
        localStorage.setItem('container-transparency', value.toString());
        applyColorToContainers(value);
    });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        initializeBackgroundColor();
        setupTransparencySlider();
    });
} else {
    initializeBackgroundColor();
    setupTransparencySlider();
}

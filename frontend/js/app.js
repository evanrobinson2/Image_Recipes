// Main application logic

let ingredients = [];
let recipeSlots = Array(4).fill(null); // 4 recipe slots
let referenceImageId = null; // Currently selected reference image
let mostRecentImageUrl = null; // Most recently generated image URL
let viewingHistory = []; // Array of image URLs for navigation
let currentHistoryIndex = -1; // Current position in viewing history

// Ensure icon functions are available (from ingredient-icons.js)
if (typeof getIngredientIcon === 'undefined') {
    function getIngredientIcon(id) { return "⭐"; }
}
if (typeof getCategoryColor === 'undefined') {
    function getCategoryColor(category) { return "#FFB6C1"; }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initializeRecipeGrid();
    initializeRecipeGrid2(); // Layout 2
    loadIngredients();
    loadExistingImages(); // Load saved images
    loadMostRecentImage(); // Load most recent image into preview
    loadReferenceImage(); // Load saved reference image (for API use only)
    setupEventListeners();
    setupGalleryModes();
    setupLayoutToggle();
    // Load saved layout preference
    loadLayoutPreference();
    // Setup settings button last to ensure all elements exist
    setupSettingsButton();
    // Setup fade effects for inventory
    setupInventoryFadeEffects();
});

function initializeRecipeGrid() {
    const grid = document.getElementById('recipe-grid');
    if (!grid) return;
    grid.innerHTML = '';
    
    for (let i = 0; i < 4; i++) { // 4 recipe slots
        const slot = document.createElement('div');
        slot.className = 'ingredient-tile recipe-slot'; // Use same base class as ingredient tiles
        slot.dataset.slotIndex = i;
        slot.innerHTML = '<div class="slot-placeholder">➕</div>';
        // Add click handler to remove ingredient
        slot.addEventListener('click', (e) => {
            // Don't remove if clicking the remove button (though we're removing that)
            if (e.target.classList.contains('remove-btn')) return;
            // Don't remove if dragging
            if (window.isDragging) return;
            // Remove ingredient from slot
            if (recipeSlots[i]) {
                window.app.clearRecipeSlot(i);
            }
        });
        grid.appendChild(slot);
    }
}

function initializeRecipeGrid2() {
    const grid = document.getElementById('recipe-grid-2');
    if (!grid) return;
    grid.innerHTML = '';
    
    for (let i = 0; i < 4; i++) { // 4 recipe slots
        const slot = document.createElement('div');
        slot.className = 'ingredient-tile recipe-slot'; // Use same base class as ingredient tiles
        slot.dataset.slotIndex = i;
        slot.innerHTML = '<div class="slot-placeholder">➕</div>';
        // Add click handler to remove ingredient
        slot.addEventListener('click', (e) => {
            // Don't remove if clicking the remove button (though we're removing that)
            if (e.target.classList.contains('remove-btn')) return;
            // Don't remove if dragging
            if (window.isDragging) return;
            // Remove ingredient from slot
            if (recipeSlots[i]) {
                window.app.clearRecipeSlot(i);
            }
        });
        grid.appendChild(slot);
    }
}

async function loadIngredients() {
    try {
        const response = await fetch('/api/ingredients');
        ingredients = await response.json();
        renderIngredients();
    } catch (error) {
        console.error('Failed to load ingredients:', error);
    }
}

async function loadExistingImages() {
    try {
        const response = await fetch('/api/generated-images');
        const images = await response.json();
        
        if (images && images.length > 0) {
            images.forEach(image => {
                // Pass full metadata if available
                const prompt = image.prompt || (image.metadata && image.metadata.prompt) || '';
                const isDeleted = image.deleted || (image.metadata && image.metadata.deleted) || false;
                addImageToGallery(image.url, prompt, image.created_at, image.filename, image.metadata, isDeleted);
            });
        }
    } catch (error) {
        console.error('Failed to load existing images:', error);
    }
}

function loadMostRecentImage() {
    // Try to load from localStorage first
    const savedUrl = localStorage.getItem('mostRecentImageUrl');
    if (savedUrl) {
        mostRecentImageUrl = savedUrl;
        showPreviewImage(savedUrl, true, true);
        return;
    }
    
    // If no saved URL, try to get the most recent from the API
    fetch('/api/generated-images')
        .then(response => response.json())
        .then(images => {
            if (images && images.length > 0) {
                // Get the most recent image (assuming they're returned in order, or sort by date if available)
                const mostRecent = images[0];
                mostRecentImageUrl = mostRecent.url;
                localStorage.setItem('mostRecentImageUrl', mostRecent.url);
                showPreviewImage(mostRecent.url, true, true);
            }
        })
        .catch(error => {
            console.error('Failed to load most recent image:', error);
        });
}

function loadReferenceImage() {
    // Load reference image ID for API use only (no UI display)
    const savedId = localStorage.getItem('referenceImageId');
    if (savedId) {
        referenceImageId = savedId;
    }
}

// Reference image is stored for API use only - no UI display
function clearReferenceImage() {
    referenceImageId = null;
    localStorage.removeItem('referenceImageId');
    localStorage.removeItem('referenceImageUrl');
}

function renderIngredients() {
    const grid = document.getElementById('ingredients-grid');
    const grid2 = document.getElementById('ingredients-grid-2');
    
    // Render to layout 1
    if (grid) {
        grid.innerHTML = '';
        ingredients.forEach(ingredient => {
            const tile = createIngredientTile(ingredient);
            grid.appendChild(tile);
        });
    }
    
    // Render to layout 2
    if (grid2) {
        grid2.innerHTML = '';
        ingredients.forEach(ingredient => {
            const tile = createIngredientTile(ingredient);
            grid2.appendChild(tile);
        });
    }
    
    // Update visual state after rendering
    updateIngredientTilesVisualState();
    
    // Update fade effects after rendering (in case background color wasn't set yet)
    setTimeout(() => {
        if (typeof applyColorToContainers === 'function') {
            applyColorToContainers();
        }
        setupInventoryFadeEffects();
    }, 100);
}

function createIngredientTile(ingredient) {
    const tile = document.createElement('div');
    tile.className = 'ingredient-tile';
    tile.draggable = true;
    tile.dataset.ingredientId = ingredient.id;
    
    // Picture-first design: large icon/image, name underneath
    const icon = getIngredientIcon(ingredient.id);
    const categoryColor = getCategoryColor(ingredient.category);
    
    tile.style.borderColor = categoryColor;
    tile.innerHTML = `
        <div class="ingredient-icon">${icon}</div>
        <div class="ingredient-name">${ingredient.name}</div>
    `;
    
    // Add click handler to add ingredient to recipe
    tile.addEventListener('click', (e) => {
        // Don't trigger if dragging (check both class and global flag)
        if (e.target.classList.contains('dragging') || window.isDragging) return;
        handleIngredientClick(ingredient.id, tile);
    });
    
    return tile;
}

function setupEventListeners() {
    // Create buttons (both layouts)
    const createButton = document.getElementById('create-button');
    const createButton2 = document.getElementById('create-button-2');
    if (createButton) {
        createButton.addEventListener('click', handleCreate);
    }
    if (createButton2) {
        createButton2.addEventListener('click', handleCreate);
    }
    
    // Reset buttons (both layouts)
    const resetButton = document.getElementById('reset-button');
    const resetButton2 = document.getElementById('reset-button-2');
    if (resetButton) {
        resetButton.addEventListener('click', handleReset);
    }
    if (resetButton2) {
        resetButton2.addEventListener('click', handleReset);
    }
    
    // Dice buttons (both layouts)
    const diceButton = document.getElementById('dice-button');
    const diceButton2 = document.getElementById('dice-button-2');
    if (diceButton) {
        diceButton.addEventListener('click', handleDiceClick);
    }
    if (diceButton2) {
        diceButton2.addEventListener('click', handleDiceClick);
    }
    
    // Image preview modal
    setupImagePreviewModal();
    
    // Menu controls
    setupMenuControls();
    
    // Gallery mode toggles (both layouts)
    setupGalleryModes();
    setupGalleryModes2();
}

function setupSettingsButton() {
    const settingsButton = document.getElementById('settings-button');
    const menuTray = document.getElementById('menu-tray');
    const menuOverlay = document.getElementById('menu-overlay');
    
    if (!settingsButton) {
        console.error('Settings button not found');
        return;
    }
    
    if (!menuTray) {
        console.error('Menu tray not found');
        return;
    }
    
    if (!menuOverlay) {
        console.error('Menu overlay not found');
        return;
    }
    
    // Add click event listener
    settingsButton.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        console.log('Settings button clicked');
        menuTray.classList.add('active');
        menuOverlay.classList.add('active');
    });
    
    console.log('Settings button event listener attached');
}

function setupLayoutToggle() {
    const layoutOptions = document.querySelectorAll('.layout-option');
    const menuTray = document.getElementById('menu-tray');
    const menuOverlay = document.getElementById('menu-overlay');
    
    layoutOptions.forEach(option => {
        option.addEventListener('click', () => {
            const layout = option.dataset.layout;
            switchLayout(layout);
            
            // Update active state
            layoutOptions.forEach(opt => opt.classList.remove('active'));
            option.classList.add('active');
            
            // Close menu
            menuTray.classList.remove('active');
            menuOverlay.classList.remove('active');
        });
    });
}

function switchLayout(layoutNumber) {
    const body = document.body;
    const layout1 = document.getElementById('main-content');
    const layout2 = document.getElementById('main-content-2');
    
    if (layoutNumber === '1') {
        body.classList.remove('layout-2-active');
        if (layout1) layout1.style.display = 'flex';
        if (layout2) layout2.style.display = 'none';
        localStorage.setItem('layout-preference', '1');
    } else if (layoutNumber === '2') {
        body.classList.add('layout-2-active');
        if (layout1) layout1.style.display = 'none';
        if (layout2) layout2.style.display = 'flex';
        localStorage.setItem('layout-preference', '2');
    }
}

function loadLayoutPreference() {
    const savedLayout = localStorage.getItem('layout-preference') || '1';
    const layoutOptions = document.querySelectorAll('.layout-option');
    
    switchLayout(savedLayout);
    
    // Update active state in menu
    layoutOptions.forEach(opt => {
        opt.classList.remove('active');
        if (opt.dataset.layout === savedLayout) {
            opt.classList.add('active');
        }
    });
}

function setupImagePreviewModal() {
    // Image preview modal
    const closePreview = document.getElementById('close-preview');
    const previewModal = document.getElementById('image-preview-modal');
    
    if (closePreview && previewModal) {
        closePreview.addEventListener('click', () => {
            previewModal.classList.remove('active');
        });
    }
    
    // Metadata modal
    const closeMetadata = document.getElementById('close-metadata');
    const metadataModal = document.getElementById('image-metadata-modal');
    
    if (closeMetadata && metadataModal) {
        closeMetadata.addEventListener('click', () => {
            metadataModal.classList.remove('active');
        });
        
        // Close on overlay click
        metadataModal.addEventListener('click', (e) => {
            if (e.target === metadataModal) {
                metadataModal.classList.remove('active');
            }
        });
    }
}

function setupMenuControls() {
    const menuTray = document.getElementById('menu-tray');
    const menuOverlay = document.getElementById('menu-overlay');
    const closeMenu = document.getElementById('close-menu');
    
    if (!menuTray || !menuOverlay || !closeMenu) {
        console.error('Menu elements not found');
        return;
    }
    
    // Close menu button
    closeMenu.addEventListener('click', () => {
        menuTray.classList.remove('active');
        menuOverlay.classList.remove('active');
    });
    
    // Close menu when clicking overlay
    menuOverlay.addEventListener('click', () => {
        menuTray.classList.remove('active');
        menuOverlay.classList.remove('active');
    });
    
    // Setup dimensions inputs
    setupDimensionsSettings();
    
    // Setup game prompt button
    setupGamePromptButton();
}

function setupDimensionsSettings() {
    const widthInput = document.getElementById('image-width');
    const heightInput = document.getElementById('image-height');
    
    if (!widthInput || !heightInput) {
        console.error('Dimension inputs not found');
        return;
    }
    
    // Load saved values from localStorage, but validate them
    const savedWidth = localStorage.getItem('image-width');
    const savedHeight = localStorage.getItem('image-height');
    
    // Validate and convert to supported sizes
    let width = 1024;
    let height = 1024;
    
    if (savedWidth && savedHeight) {
        const w = parseInt(savedWidth, 10);
        const h = parseInt(savedHeight, 10);
        
        // Convert to valid sizes: 1024x1024, 1024x1536, 1536x1024
        if (w === h) {
            width = 1024;
            height = 1024;
        } else if (w > h) {
            width = 1536;
            height = 1024;
        } else {
            width = 1024;
            height = 1536;
        }
        
        // Only use saved values if they're already valid
        if ((w === 1024 && h === 1024) || (w === 1024 && h === 1536) || (w === 1536 && h === 1024)) {
            width = w;
            height = h;
        } else {
            // Invalid size saved - update localStorage with valid size
            localStorage.setItem('image-width', width.toString());
            localStorage.setItem('image-height', height.toString());
        }
    }
    
    widthInput.value = width;
    heightInput.value = height;
    
    // Auto-save on change, but validate first
    widthInput.addEventListener('change', (e) => {
        const value = parseInt(e.target.value, 10);
        // Only allow valid sizes
        if (value === 1024 || value === 1536) {
            localStorage.setItem('image-width', value.toString());
        } else {
            // Reset to valid value
            e.target.value = 1024;
            localStorage.setItem('image-width', '1024');
        }
    });
    
    heightInput.addEventListener('change', (e) => {
        const value = parseInt(e.target.value, 10);
        // Only allow valid sizes
        if (value === 1024 || value === 1536) {
            localStorage.setItem('image-height', value.toString());
        } else {
            // Reset to valid value
            e.target.value = 1024;
            localStorage.setItem('image-height', '1024');
        }
    });
}

function setupGamePromptButton() {
    const gamePromptButton = document.getElementById('game-prompt-button');
    const gamePromptModal = document.getElementById('game-prompt-modal');
    const closeGamePrompt = document.getElementById('close-game-prompt');
    const cancelGamePrompt = document.getElementById('cancel-game-prompt');
    const gamePromptTextarea = document.getElementById('game-prompt-textarea');
    const saveGamePrompt = document.getElementById('save-game-prompt');
    const gamePromptStatus = document.getElementById('game-prompt-status');
    
    if (!gamePromptButton || !gamePromptModal || !closeGamePrompt || !gamePromptTextarea || !saveGamePrompt) {
        console.error('Game prompt elements not found');
        return;
    }
    
    let originalPrompt = '';
    
    // Function to load prompt
    async function loadPrompt() {
        gamePromptTextarea.value = '';
        gamePromptStatus.textContent = '';
        gamePromptStatus.className = 'prompt-status';
        
        try {
            const response = await fetch('/api/game-prompt');
            if (response.ok) {
                const data = await response.json();
                const prompt = data.prompt || '';
                gamePromptTextarea.value = prompt;
                originalPrompt = prompt;
            } else {
                gamePromptStatus.textContent = 'Error loading prompt';
                gamePromptStatus.className = 'prompt-status error';
            }
        } catch (error) {
            console.error('Failed to load game prompt:', error);
            gamePromptStatus.textContent = 'Error loading prompt';
            gamePromptStatus.className = 'prompt-status error';
        }
    }
    
    // Function to close modal
    function closeModal() {
        gamePromptModal.classList.remove('active');
        gamePromptStatus.textContent = '';
        gamePromptStatus.className = 'prompt-status';
    }
    
    // Open modal
    gamePromptButton.addEventListener('click', async () => {
        gamePromptModal.classList.add('active');
        await loadPrompt();
    });
    
    // Save prompt
    saveGamePrompt.addEventListener('click', async () => {
        const newPrompt = gamePromptTextarea.value.trim();
        
        if (!newPrompt) {
            gamePromptStatus.textContent = 'Prompt cannot be empty';
            gamePromptStatus.className = 'prompt-status error';
            return;
        }
        
        saveGamePrompt.disabled = true;
        saveGamePrompt.textContent = 'Saving...';
        gamePromptStatus.textContent = '';
        gamePromptStatus.className = 'prompt-status';
        
        try {
            const response = await fetch('/api/game-prompt', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ prompt: newPrompt })
            });
            
            if (response.ok) {
                const data = await response.json();
                originalPrompt = newPrompt;
                gamePromptStatus.textContent = data.message || 'Prompt saved successfully!';
                gamePromptStatus.className = 'prompt-status success';
                
                // Clear status after 3 seconds
                setTimeout(() => {
                    gamePromptStatus.textContent = '';
                    gamePromptStatus.className = 'prompt-status';
                }, 3000);
            } else {
                const error = await response.json();
                gamePromptStatus.textContent = error.error || 'Failed to save prompt';
                gamePromptStatus.className = 'prompt-status error';
            }
        } catch (error) {
            console.error('Failed to save game prompt:', error);
            gamePromptStatus.textContent = 'Error saving prompt';
            gamePromptStatus.className = 'prompt-status error';
        } finally {
            saveGamePrompt.disabled = false;
            saveGamePrompt.textContent = 'Save Prompt';
        }
    });
    
    // Cancel button
    if (cancelGamePrompt) {
        cancelGamePrompt.addEventListener('click', () => {
            gamePromptTextarea.value = originalPrompt;
            closeModal();
        });
    }
    
    // Close modal buttons
    closeGamePrompt.addEventListener('click', closeModal);
    
    // Close modal when clicking overlay
    gamePromptModal.addEventListener('click', (e) => {
        if (e.target === gamePromptModal) {
            closeModal();
        }
    });
}

function handleCreate(event) {
    // Find which create button was clicked
    const clickedButton = event.target.closest('.create-button-recipe') || event.currentTarget;
    const createButton = clickedButton;
    const statusUpdates = document.getElementById('status-updates');
    const imagePreview = document.getElementById('image-preview');
    
    // Disable both create buttons
    const createButton1 = document.getElementById('create-button');
    const createButton2 = document.getElementById('create-button-2');
    if (createButton1) createButton1.disabled = true;
    if (createButton2) createButton2.disabled = true;
    
    // Clear previous results
    if (statusUpdates) statusUpdates.innerHTML = '';
    if (imagePreview) imagePreview.innerHTML = '';
    
    // Clear preview section and show loading
    const previewContainer = document.getElementById('preview-container');
    if (previewContainer) {
        previewContainer.innerHTML = `
            <div class="preview-loading">
                <div class="preview-loading-spinner"></div>
                <div class="preview-loading-text">Starting generation...</div>
            </div>
        `;
    }
    
    // Build request
    const recipeItems = [];
    recipeSlots.forEach((slotValue, index) => {
        // Only include ingredients (skip image slots which start with "image:")
        if (slotValue && !slotValue.startsWith('image:')) {
            recipeItems.push({
                id: slotValue,
                slotIndex: index
            });
        }
    });
    
    const requestData = {
        recipeItems: recipeItems
    };
    
    // Collect all images from recipe slots (up to 16)
    const referenceImageIds = [];
    recipeSlots.forEach(slotValue => {
        if (slotValue && slotValue.startsWith('image:')) {
            // Extract image URL and get image ID
            const imageUrl = slotValue.replace('image:', '');
            const urlParts = imageUrl.split('/');
            const filename = urlParts[urlParts.length - 1];
            const imageId = filename.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.webp', '');
            if (imageId && !referenceImageIds.includes(imageId)) {
                referenceImageIds.push(imageId);
            }
        }
    });
    
    // Also add the current referenceImageId if set and not already in the list
    if (referenceImageId && !referenceImageIds.includes(referenceImageId)) {
        referenceImageIds.push(referenceImageId);
    }
    
    // Limit to 16 images as per API specification
    if (referenceImageIds.length > 16) {
        referenceImageIds.splice(16);
    }
    
    // Add reference images (send as array)
    if (referenceImageIds.length > 0) {
        requestData.referenceImageIds = referenceImageIds;
    }
    
    // Add free text if provided
    const freeTextInput = document.getElementById('free-text-input') || document.getElementById('free-text-input-2');
    if (freeTextInput && freeTextInput.value.trim()) {
        requestData.freeTextDescription = freeTextInput.value.trim();
    }
    
    // Add image dimensions from settings
    const widthInput = document.getElementById('image-width');
    const heightInput = document.getElementById('image-height');
    if (widthInput && heightInput) {
        let width = parseInt(widthInput.value, 10) || 1024;
        let height = parseInt(heightInput.value, 10) || 1024;
        
        // Validate and convert to supported sizes for GPT-image-1
        // Supported: 1024x1024, 1024x1536, 1536x1024
        // If invalid size, convert to nearest valid size
        if (width === height) {
            // Square - ensure 1024x1024
            width = 1024;
            height = 1024;
        } else if (width > height) {
            // Landscape - use 1536x1024
            width = 1536;
            height = 1024;
        } else {
            // Portrait - use 1024x1536
            width = 1024;
            height = 1536;
        }
        
        requestData.imageWidth = width;
        requestData.imageHeight = height;
    } else {
        // Default to 1024x1024 if inputs not found
        requestData.imageWidth = 1024;
        requestData.imageHeight = 1024;
    }
    
    console.log('📤 Preparing API request:', {
        recipeItems: requestData.recipeItems.length,
        referenceImageIds: requestData.referenceImageIds?.length || 0,
        hasFreeText: !!requestData.freeTextDescription,
        dimensions: requestData.imageWidth ? `${requestData.imageWidth}x${requestData.imageHeight}` : 'default'
    });
    
    // Start SSE connection
    startSSEConnection(requestData, async (event) => {
        await handleSSEEvent(event, statusUpdates, imagePreview, createButton);
    });
}

async function handleSSEEvent(event, statusUpdates, imagePreview, createButton) {
    const status = event.status;
    const message = event.message || '';
    
    // Log event processing
    if (status === 'partial_image' || status === 'generating_image' || status === 'complete') {
        console.log(`📥 Processing SSE event:`, {
            status: status,
            message: message,
            image_url: event.image_url || null,
            is_final: event.is_final || false
        });
    }
    
    // Update preview section based on status
    updatePreviewSection(status, event);
    
    // Handle different statuses
    if (status === 'done') {
        // Re-enable both create buttons
        const createButton1 = document.getElementById('create-button');
        const createButton2 = document.getElementById('create-button-2');
        if (createButton1) createButton1.disabled = false;
        if (createButton2) createButton2.disabled = false;
        
        // Add image to gallery
        if (event.image_url) {
            const imageUrl = event.image_url;
            const urlParts = imageUrl.split('/');
            const filename = urlParts[urlParts.length - 1];
            // Try to get metadata from the API for newly created images
            let metadata = null;
            try {
                const response = await fetch('/api/generated-images');
                const images = await response.json();
                const matchingImage = images.find(img => img.url === imageUrl);
                if (matchingImage && matchingImage.metadata) {
                    metadata = matchingImage.metadata;
                }
            } catch (error) {
                console.error('Failed to fetch metadata for new image:', error);
            }
            addImageToGallery(imageUrl, event.prompt_used || '', Date.now() / 1000, filename, metadata);
        }
        
        // Also show in modal
        if (event.image_url && imagePreview) {
            const previewModal = document.getElementById('image-preview-modal');
            const previewContent = document.getElementById('image-preview');
            
            if (previewContent) {
                const img = document.createElement('img');
                img.src = event.image_url;
                img.alt = 'Generated image';
                
                previewContent.innerHTML = '';
                previewContent.appendChild(img);
                
                if (previewModal) previewModal.classList.add('active');
            }
        }
    } else if (status === 'error') {
        // Re-enable both create buttons
        const createButton1 = document.getElementById('create-button');
        const createButton2 = document.getElementById('create-button-2');
        if (createButton1) createButton1.disabled = false;
        if (createButton2) createButton2.disabled = false;
    }
}

function updatePreviewSection(status, event) {
    const previewContainer = document.getElementById('preview-container');
    if (!previewContainer) return;
    
    if (status === 'generating_prompt' || status === 'prompt_generated') {
        // Show loading state
        previewContainer.innerHTML = `
            <div class="preview-loading">
                <div class="preview-loading-spinner"></div>
                <div class="preview-loading-text">${event.message || 'Generating...'}</div>
            </div>
        `;
    } else if (status === 'generating_image') {
        // Show loading state for image generation
        previewContainer.innerHTML = `
            <div class="preview-loading">
                <div class="preview-loading-spinner"></div>
                <div class="preview-loading-text">Generating...</div>
            </div>
        `;
    } else if (status === 'partial_image' && event.image_url) {
        // Show partial image (don't add to history for partial images)
        showPreviewImage(event.image_url, false, false);
    } else if (status === 'done' && event.image_url) {
        // Store as most recent image
        mostRecentImageUrl = event.image_url;
        localStorage.setItem('mostRecentImageUrl', event.image_url);
        
        // Show the final generated image (adds to viewing history)
        showPreviewImage(event.image_url, true, true);
    } else if (status === 'error') {
        // Show error state
        previewContainer.innerHTML = '<div class="preview-empty">Error generating image</div>';
    }
}

function showPreviewImage(imageUrl, isFinal = true, addToHistory = true) {
    const previewContainer = document.getElementById('preview-container');
    if (!previewContainer) return;
    
    // Add to viewing history if this is a final image and we're adding to history
    if (isFinal && addToHistory && imageUrl) {
        // Remove any items after current index (if navigating back then forward)
        if (currentHistoryIndex < viewingHistory.length - 1) {
            viewingHistory = viewingHistory.slice(0, currentHistoryIndex + 1);
        }
        // Add new image to history
        viewingHistory.push(imageUrl);
        currentHistoryIndex = viewingHistory.length - 1;
    }
    
    const wrapper = document.createElement('div');
    wrapper.className = 'preview-image-wrapper';
    wrapper.dataset.imageUrl = imageUrl;
    if (!isFinal) {
        wrapper.classList.add('partial-image');
    }
    
    const img = document.createElement('img');
    img.src = imageUrl;
    img.alt = isFinal ? 'Generated image' : 'Partial image';
    img.onload = () => {
        // Image loaded successfully
    };
    img.onerror = () => {
        // Handle image load error
        if (isFinal) {
            previewContainer.innerHTML = '<div class="preview-empty">Failed to load image</div>';
        }
    };
    
    // Make preview clickable - clicking adds to recipe
    wrapper.addEventListener('click', (e) => {
        // Don't trigger if clicking navigation handles
        if (e.target.classList.contains('preview-nav-handle')) {
            return;
        }
        handlePreviewImageClick(imageUrl);
    });
    
    // Add navigation handles if this is a final image and we have history
    if (isFinal && viewingHistory.length > 1) {
        // Left handle (previous)
        const leftHandle = document.createElement('button');
        leftHandle.className = 'preview-nav-handle preview-nav-handle-left';
        leftHandle.innerHTML = '‹';
        leftHandle.setAttribute('aria-label', 'Previous image');
        leftHandle.disabled = currentHistoryIndex <= 0;
        leftHandle.addEventListener('click', (e) => {
            e.stopPropagation();
            navigatePreviewHistory(-1);
        });
        wrapper.appendChild(leftHandle);
        
        // Right handle (next)
        const rightHandle = document.createElement('button');
        rightHandle.className = 'preview-nav-handle preview-nav-handle-right';
        rightHandle.innerHTML = '›';
        rightHandle.setAttribute('aria-label', 'Next image');
        rightHandle.disabled = currentHistoryIndex >= viewingHistory.length - 1;
        rightHandle.addEventListener('click', (e) => {
            e.stopPropagation();
            navigatePreviewHistory(1);
        });
        wrapper.appendChild(rightHandle);
    }
    
    // Add info icon (bottom right) for server logs
    if (isFinal && imageUrl) {
        const infoIcon = document.createElement('button');
        infoIcon.className = 'preview-info-icon';
        infoIcon.innerHTML = 'ⓘ';
        infoIcon.setAttribute('aria-label', 'Show server logs');
        infoIcon.addEventListener('click', async (e) => {
            e.stopPropagation();
            await showServerLogs(imageUrl);
        });
        wrapper.appendChild(infoIcon);
    }
    
    wrapper.appendChild(img);
    previewContainer.innerHTML = '';
    previewContainer.appendChild(wrapper);
}

function navigatePreviewHistory(direction) {
    if (viewingHistory.length === 0) return;
    
    const newIndex = currentHistoryIndex + direction;
    if (newIndex < 0 || newIndex >= viewingHistory.length) return;
    
    currentHistoryIndex = newIndex;
    const imageUrl = viewingHistory[currentHistoryIndex];
    showPreviewImage(imageUrl, true, false); // Don't add to history when navigating
}

function handlePreviewImageClick(imageUrl) {
    // Same behavior as clicking gallery item - add to recipe
    handleGalleryImageClick(imageUrl);
}

async function showServerLogs(imageUrl) {
    // Extract image ID from URL
    const urlParts = imageUrl.split('/');
    const filename = urlParts[urlParts.length - 1];
    let imageId = filename.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.webp', '');
    if (imageId.includes('_partial')) {
        imageId = imageId.replace('_partial', '');
    }
    
    const logsModal = document.getElementById('logs-modal');
    const logsContainer = document.getElementById('logs-container');
    const logsLoading = logsModal.querySelector('.logs-loading');
    
    if (!logsModal || !logsContainer) return;
    
    // Show modal
    logsModal.classList.add('active');
    logsContainer.innerHTML = '';
    logsLoading.style.display = 'block';
    
    try {
        // Fetch logs filtered by image ID
        const response = await fetch(`/api/logs?image_id=${encodeURIComponent(imageId)}&lines=200`);
        const data = await response.json();
        
        logsLoading.style.display = 'none';
        
        if (data.logs && data.logs.length > 0) {
            // Create log entries
            const logEntries = document.createElement('div');
            logEntries.className = 'log-entries';
            
            data.logs.forEach(logLine => {
                const logEntry = document.createElement('div');
                logEntry.className = 'log-entry';
                logEntry.textContent = logLine;
                logEntries.appendChild(logEntry);
            });
            
            logsContainer.appendChild(logEntries);
        } else {
            // Try fetching recent logs if no image-specific logs found
            const recentResponse = await fetch('/api/logs?lines=100');
            const recentData = await recentResponse.json();
            
            if (recentData.logs && recentData.logs.length > 0) {
                const logEntries = document.createElement('div');
                logEntries.className = 'log-entries';
                
                const header = document.createElement('div');
                header.className = 'log-header';
                header.textContent = `No logs found for image ${imageId}. Showing recent logs:`;
                logEntries.appendChild(header);
                
                recentData.logs.forEach(logLine => {
                    const logEntry = document.createElement('div');
                    logEntry.className = 'log-entry';
                    logEntry.textContent = logLine;
                    logEntries.appendChild(logEntry);
                });
                
                logsContainer.appendChild(logEntries);
            } else {
                logsContainer.innerHTML = '<div class="logs-empty">No logs available</div>';
            }
        }
    } catch (error) {
        console.error('Failed to fetch logs:', error);
        logsLoading.style.display = 'none';
        logsContainer.innerHTML = '<div class="logs-error">Failed to load logs: ' + error.message + '</div>';
    }
    
    // Close button handler (replace onclick to avoid accumulation)
    const closeBtn = document.getElementById('close-logs-modal');
    if (closeBtn) {
        closeBtn.onclick = () => {
            logsModal.classList.remove('active');
        };
    }
    
    // Close on backdrop click (use once to avoid accumulation)
    const backdropHandler = (e) => {
        if (e.target === logsModal) {
            logsModal.classList.remove('active');
            logsModal.removeEventListener('click', backdropHandler);
        }
    };
    logsModal.addEventListener('click', backdropHandler, { once: true });
}

function handleGalleryImageClick(imageUrl) {
    // Extract image ID from URL (e.g., /static/generated/a721eab6-0083-4535-9a0b-6743e5bbbdfd.png)
    const urlParts = imageUrl.split('/');
    const filename = urlParts[urlParts.length - 1];
    const imageId = filename.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.webp', '');
    
    // Set as reference image (for API use only, no UI display)
    referenceImageId = imageId;
    localStorage.setItem('referenceImageId', imageId);
    localStorage.setItem('referenceImageUrl', imageUrl);
    
    // Check for duplicate - don't add if image is already in recipe
    const imageSlotValue = `image:${imageUrl}`;
    const isDuplicate = recipeSlots.some(slot => slot === imageSlotValue);
    
    if (isDuplicate) {
        // Image already in recipe - but still update preview
        showPreviewImage(imageUrl, true, true);
        return;
    }
    
    // Add image to first available recipe slot
    const availableSlotIndex = recipeSlots.findIndex(id => id === null);
    
    if (availableSlotIndex !== -1) {
        // Store image URL in recipe slot (using a special prefix to distinguish from ingredients)
        // Store as "image:URL" so we can retrieve the full URL later
        recipeSlots[availableSlotIndex] = imageSlotValue;
        updateRecipeSlotDisplay(availableSlotIndex);
    }
    
    // ALWAYS subsumes preview (replaces preview content) - this is the new behavior
    showPreviewImage(imageUrl, true, true);
}

function addImageToGallery(imageUrl, prompt, createdAt, filename, metadata = null, isDeleted = false) {
    // Add to both galleries (whichever is visible)
    const galleries = [
        document.getElementById('gallery-container'),
        document.getElementById('gallery-container-2')
    ].filter(g => g !== null);
    
    galleries.forEach(gallery => {
        const isTileMode = gallery.classList.contains('tile-mode');
        const isScrollMode = gallery.classList.contains('scroll-mode');
        const showDeleted = gallery.dataset.showDeleted === 'true';
        
        // Remove empty message if present
        const emptyMsg = gallery.querySelector('.gallery-empty');
        if (emptyMsg) {
            emptyMsg.remove();
        }
        
        // Check if image already exists in this gallery
        const existingItem = gallery.querySelector(`[data-image-url="${imageUrl}"]`);
        if (existingItem) {
            // Update deleted state if it changed
            if (isDeleted) {
                existingItem.dataset.deleted = 'true';
                if (!showDeleted) {
                    existingItem.style.display = 'none';
                } else {
                    existingItem.style.display = '';
                }
            }
            return; // Skip if already exists
        }
        
        const item = document.createElement('div');
        item.className = `gallery-item ${isTileMode ? 'tile-mode' : 'scroll-mode'}`;
        item.dataset.imageUrl = imageUrl;
        item.dataset.filename = filename || '';
        item.dataset.prompt = prompt || '';
        item.dataset.createdAt = createdAt || Date.now() / 1000;
        if (isDeleted) {
            item.dataset.deleted = 'true';
            // Hide deleted images by default
            if (!showDeleted) {
                item.style.display = 'none';
            }
        }
        // Store full metadata as JSON string if available
        if (metadata) {
            item.dataset.metadata = JSON.stringify(metadata);
        }
        
        // Create image wrapper for positioning icons
        const imgWrapper = document.createElement('div');
        imgWrapper.className = 'gallery-item-image-wrapper';
        
        const img = document.createElement('img');
        img.src = imageUrl;
        img.alt = 'Generated image';
        img.loading = 'lazy';
        
        // Create action buttons container
        const actionsContainer = document.createElement('div');
        actionsContainer.className = 'gallery-item-actions';
        
        // Info button (?)
        const infoBtn = document.createElement('button');
        infoBtn.className = 'gallery-item-action-btn gallery-item-info-btn';
        infoBtn.innerHTML = '?';
        infoBtn.setAttribute('aria-label', 'Show image info');
        infoBtn.addEventListener('click', async (e) => {
            e.stopPropagation();
            // Get metadata from dataset first
            let itemMetadata = null;
            if (item.dataset.metadata) {
                try {
                    itemMetadata = JSON.parse(item.dataset.metadata);
                } catch (e) {
                    console.error('Failed to parse metadata:', e);
                }
            }
            
            let itemPrompt = item.dataset.prompt || prompt || '';
            const itemCreatedAt = item.dataset.createdAt || createdAt || Date.now() / 1000;
            
            // If metadata or prompt is missing, try to fetch from the API
            if (!itemMetadata || !itemPrompt || itemPrompt.trim() === '') {
                try {
                    const response = await fetch('/api/generated-images');
                    const images = await response.json();
                    const matchingImage = images.find(img => img.url === imageUrl);
                    if (matchingImage) {
                        if (matchingImage.metadata) {
                            itemMetadata = matchingImage.metadata;
                            item.dataset.metadata = JSON.stringify(itemMetadata);
                        }
                        if (matchingImage.prompt) {
                            itemPrompt = matchingImage.prompt;
                            item.dataset.prompt = itemPrompt;
                        }
                    }
                } catch (error) {
                    console.error('Failed to fetch metadata from API:', error);
                }
            }
            
            // Use metadata if available, otherwise fall back to prompt
            if (itemMetadata) {
                showImageMetadata(imageUrl, itemMetadata.prompt || itemPrompt, itemCreatedAt, itemMetadata);
            } else {
                showImageMetadata(imageUrl, itemPrompt, itemCreatedAt, null);
            }
        });
        
        // Delete button
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'gallery-item-action-btn gallery-item-delete-btn';
        deleteBtn.innerHTML = '×';
        deleteBtn.setAttribute('aria-label', 'Delete image');
        deleteBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteImage(imageUrl, filename, item);
        });
        
        actionsContainer.appendChild(infoBtn);
        actionsContainer.appendChild(deleteBtn);
        imgWrapper.appendChild(img);
        imgWrapper.appendChild(actionsContainer);
        
        if (isScrollMode) {
            const info = document.createElement('div');
            info.className = 'gallery-item-info';
            
            // Title
            const title = document.createElement('div');
            title.className = 'gallery-item-title';
            title.textContent = 'Generated Image';
            info.appendChild(title);
            
            // Prompt (if available)
            let displayPrompt = prompt || '';
            if (metadata && metadata.prompt) {
                displayPrompt = metadata.prompt;
            }
            if (displayPrompt && displayPrompt.trim()) {
                const promptEl = document.createElement('div');
                promptEl.className = 'gallery-item-prompt';
                // Truncate long prompts
                const maxLength = 120;
                const truncatedPrompt = displayPrompt.length > maxLength 
                    ? displayPrompt.substring(0, maxLength) + '...' 
                    : displayPrompt;
                promptEl.textContent = truncatedPrompt;
                promptEl.title = displayPrompt; // Full prompt on hover
                info.appendChild(promptEl);
            }
            
            // Ingredients (if available)
            if (metadata && metadata.recipe_items && metadata.recipe_items.length > 0) {
                const ingredientsEl = document.createElement('div');
                ingredientsEl.className = 'gallery-item-ingredients';
                const ingredientNames = metadata.recipe_items.map(item => {
                    if (item.ingredient && item.ingredient.name) {
                        return item.ingredient.name;
                    }
                    return item.id;
                }).filter(Boolean);
                if (ingredientNames.length > 0) {
                    ingredientsEl.textContent = `Ingredients: ${ingredientNames.join(', ')}`;
                }
                info.appendChild(ingredientsEl);
            }
            
            // Reference images count (if available)
            if (metadata && metadata.reference_image_urls && metadata.reference_image_urls.length > 0) {
                const refImagesEl = document.createElement('div');
                refImagesEl.className = 'gallery-item-ref-images';
                const count = metadata.reference_image_urls.length;
                refImagesEl.textContent = `${count} reference image${count !== 1 ? 's' : ''}`;
                info.appendChild(refImagesEl);
            }
            
            // Date
            const date = document.createElement('div');
            date.className = 'gallery-item-date';
            const dateObj = createdAt ? new Date(createdAt * 1000) : new Date();
            date.textContent = dateObj.toLocaleDateString();
            info.appendChild(date);
            
            item.appendChild(imgWrapper);
            item.appendChild(info);
        } else {
            item.appendChild(imgWrapper);
        }
        
        // Touch support for showing actions on mobile
        let touchStartTime = 0;
        item.addEventListener('touchstart', (e) => {
            touchStartTime = Date.now();
            item.classList.add('touched');
        });
        
        item.addEventListener('touchend', () => {
            // Remove touched class after a delay
            setTimeout(() => {
                item.classList.remove('touched');
            }, 300);
        });
        
        // Click to add image to recipe slot (but not if clicking buttons)
        item.addEventListener('click', (e) => {
            // Don't trigger if clicking action buttons
            if (e.target.closest('.gallery-item-actions')) {
                return;
            }
            // If clicking on the image itself, add to recipe
            if (e.target.tagName === 'IMG' || e.target.closest('.gallery-item-image-wrapper')) {
                handleGalleryImageClick(imageUrl);
            }
        });
        
        // Double-click to view full size
        item.addEventListener('dblclick', () => {
            const previewModal = document.getElementById('image-preview-modal');
            const previewContent = document.getElementById('image-preview');
            previewContent.innerHTML = '';
            const clonedImg = img.cloneNode(true);
            previewContent.appendChild(clonedImg);
            previewModal.classList.add('active');
        });
        
        gallery.insertBefore(item, gallery.firstChild);
    });
}

function setupGalleryModes() {
    setupGalleryModeFor('tile-mode', 'scroll-mode', 'gallery-container');
    setupDeletedModeFor('deleted-mode', 'gallery-container');
}

function setupGalleryModes2() {
    setupGalleryModeFor('tile-mode-2', 'scroll-mode-2', 'gallery-container-2');
    setupDeletedModeFor('deleted-mode-2', 'gallery-container-2');
}

function setupDeletedModeFor(buttonId, galleryId) {
    const deletedModeBtn = document.getElementById(buttonId);
    const gallery = document.getElementById(galleryId);
    
    if (!deletedModeBtn || !gallery) return;
    
    deletedModeBtn.addEventListener('click', () => {
        const showDeleted = gallery.dataset.showDeleted !== 'true';
        gallery.dataset.showDeleted = showDeleted ? 'true' : 'false';
        
        // Update button state
        if (showDeleted) {
            deletedModeBtn.classList.add('active');
        } else {
            deletedModeBtn.classList.remove('active');
        }
        
        // Show/hide deleted images
        const deletedItems = gallery.querySelectorAll('[data-deleted="true"]');
        deletedItems.forEach(item => {
            if (showDeleted) {
                item.style.display = '';
            } else {
                item.style.display = 'none';
            }
        });
        
        // Update empty message visibility
        const visibleItems = Array.from(gallery.children).filter(item => {
            return item.style.display !== 'none' && item.classList.contains('gallery-item');
        });
        
        const emptyMsg = gallery.querySelector('.gallery-empty');
        if (visibleItems.length === 0) {
            if (!emptyMsg) {
                const empty = document.createElement('div');
                empty.className = 'gallery-empty';
                empty.textContent = showDeleted 
                    ? 'No deleted images.' 
                    : 'No images yet. Create your first picture!';
                gallery.appendChild(empty);
            } else {
                emptyMsg.textContent = showDeleted 
                    ? 'No deleted images.' 
                    : 'No images yet. Create your first picture!';
            }
        } else if (emptyMsg) {
            emptyMsg.remove();
        }
    });
}

function setupGalleryModeFor(tileId, scrollId, galleryId) {
    const tileModeBtn = document.getElementById(tileId);
    const scrollModeBtn = document.getElementById(scrollId);
    const gallery = document.getElementById(galleryId);
    
    if (!tileModeBtn || !scrollModeBtn || !gallery) return;
    
    // Initialize to tile mode
    gallery.classList.add('tile-mode');
    gallery.classList.remove('scroll-mode');
    
    tileModeBtn.addEventListener('click', () => {
        gallery.classList.remove('scroll-mode');
        gallery.classList.add('tile-mode');
        tileModeBtn.classList.add('active');
        scrollModeBtn.classList.remove('active');
        // Update existing items in this gallery
        gallery.querySelectorAll('.gallery-item').forEach(item => {
            item.classList.remove('scroll-mode');
            item.classList.add('tile-mode');
            // Remove info if in scroll mode structure
            const info = item.querySelector('.gallery-item-info');
            const imgWrapper = item.querySelector('.gallery-item-image-wrapper');
            if (info && imgWrapper) {
                // Move imgWrapper to be first child if it's not already
                if (item.firstChild !== imgWrapper) {
                    item.insertBefore(imgWrapper, item.firstChild);
                }
                info.remove();
            }
        });
    });
    
    scrollModeBtn.addEventListener('click', () => {
        gallery.classList.remove('tile-mode');
        gallery.classList.add('scroll-mode');
        scrollModeBtn.classList.add('active');
        tileModeBtn.classList.remove('active');
        // Update existing items in this gallery
        gallery.querySelectorAll('.gallery-item').forEach(item => {
            item.classList.remove('tile-mode');
            item.classList.add('scroll-mode');
            // Rebuild scroll mode structure
            if (!item.querySelector('.gallery-item-info')) {
                const imgWrapper = item.querySelector('.gallery-item-image-wrapper');
                if (imgWrapper) {
                    const info = document.createElement('div');
                    info.className = 'gallery-item-info';
                    
                    // Title
                    const title = document.createElement('div');
                    title.className = 'gallery-item-title';
                    title.textContent = 'Generated Image';
                    info.appendChild(title);
                    
                    // Prompt
                    const prompt = item.dataset.prompt || '';
                    if (prompt && prompt.trim()) {
                        const promptEl = document.createElement('div');
                        promptEl.className = 'gallery-item-prompt';
                        const maxLength = 120;
                        const truncatedPrompt = prompt.length > maxLength 
                            ? prompt.substring(0, maxLength) + '...' 
                            : prompt;
                        promptEl.textContent = truncatedPrompt;
                        promptEl.title = prompt;
                        info.appendChild(promptEl);
                    }
                    
                    // Ingredients and metadata
                    let metadata = null;
                    if (item.dataset.metadata) {
                        try {
                            metadata = JSON.parse(item.dataset.metadata);
                        } catch (e) {
                            console.error('Failed to parse metadata:', e);
                        }
                    }
                    
                    if (metadata && metadata.recipe_items && metadata.recipe_items.length > 0) {
                        const ingredientsEl = document.createElement('div');
                        ingredientsEl.className = 'gallery-item-ingredients';
                        const ingredientNames = metadata.recipe_items.map(item => {
                            if (item.ingredient && item.ingredient.name) {
                                return item.ingredient.name;
                            }
                            return item.id;
                        }).filter(Boolean);
                        if (ingredientNames.length > 0) {
                            ingredientsEl.textContent = `Ingredients: ${ingredientNames.join(', ')}`;
                        }
                        info.appendChild(ingredientsEl);
                    }
                    
                    // Reference images count
                    if (metadata && metadata.reference_image_urls && metadata.reference_image_urls.length > 0) {
                        const refImagesEl = document.createElement('div');
                        refImagesEl.className = 'gallery-item-ref-images';
                        const count = metadata.reference_image_urls.length;
                        refImagesEl.textContent = `${count} reference image${count !== 1 ? 's' : ''}`;
                        info.appendChild(refImagesEl);
                    }
                    
                    // Date
                    const date = document.createElement('div');
                    date.className = 'gallery-item-date';
                    const createdAt = item.dataset.createdAt;
                    const dateObj = createdAt ? new Date(createdAt * 1000) : new Date();
                    date.textContent = dateObj.toLocaleDateString();
                    info.appendChild(date);
                    
                    // Clear and rebuild structure
                    item.innerHTML = '';
                    item.appendChild(imgWrapper);
                    item.appendChild(info);
                }
            }
        });
    });
}

// Export functions for drag-drop.js
window.app = {
    setRecipeSlot: (slotIndex, ingredientId) => {
        recipeSlots[slotIndex] = ingredientId;
        updateRecipeSlotDisplay(slotIndex);
    },
    clearRecipeSlot: (slotIndex) => {
        recipeSlots[slotIndex] = null;
        updateRecipeSlotDisplay(slotIndex);
    },
    getIngredientById: (id) => {
        return ingredients.find(ing => ing.id === id);
    }
};

function handleIngredientClick(ingredientId, tileElement) {
    // Check if ingredient is already in recipe
    const slotIndex = recipeSlots.findIndex(id => id === ingredientId);
    
    if (slotIndex !== -1) {
        // Ingredient already in recipe - show shake animation and visual indicator
        tileElement.style.animation = 'shake 0.5s ease';
        tileElement.classList.add('already-in-recipe');
        
        setTimeout(() => {
            tileElement.style.animation = '';
            setTimeout(() => {
                tileElement.classList.remove('already-in-recipe');
            }, 1000); // Remove visual indicator after 1 second
        }, 500);
        
        return;
    }
    
    // Find first available slot
    const availableSlotIndex = recipeSlots.findIndex(id => id === null);
    
    if (availableSlotIndex === -1) {
        // All slots are full - show shake animation
        tileElement.style.animation = 'shake 0.5s ease';
        setTimeout(() => {
            tileElement.style.animation = '';
        }, 500);
        return;
    }
    
    // Add ingredient to recipe
    window.app.setRecipeSlot(availableSlotIndex, ingredientId);
    
    // Visual feedback - brief highlight
    tileElement.style.transition = 'all 0.3s ease';
    tileElement.style.transform = 'scale(1.1)';
    setTimeout(() => {
        tileElement.style.transform = 'scale(1)';
    }, 200);
}

function updateRecipeSlotDisplay(slotIndex) {
    // Update both recipe grids (layout 1 and 2)
    const slots = document.querySelectorAll(`[data-slot-index="${slotIndex}"]`);
    const slotValue = recipeSlots[slotIndex];
    
    slots.forEach(slot => {
        if (slotValue) {
            // Check if it's an image (starts with "image:")
            if (slotValue.startsWith('image:')) {
                // Extract the image URL (stored as "image:URL")
                const imageUrl = slotValue.replace('image:', '');
                slot.classList.add('filled');
                slot.style.borderColor = '#6366f1'; // Primary color for images
                slot.innerHTML = `
                    <img src="${imageUrl}" alt="Recipe image" style="width: 100%; height: 100%; object-fit: cover; border-radius: var(--radius-sm);">
                `;
            } else {
                // It's an ingredient
                const ingredient = window.app.getIngredientById(slotValue);
                if (ingredient) {
                    const icon = getIngredientIcon(slotValue);
                    const categoryColor = getCategoryColor(ingredient.category);
                    
                    slot.classList.add('filled');
                    slot.style.borderColor = categoryColor;
                    slot.innerHTML = `
                        <div class="ingredient-icon">${icon}</div>
                        <div class="ingredient-name">${ingredient.name}</div>
                    `;
                } else {
                    slot.classList.remove('filled');
                    slot.style.borderColor = '#ffb6c1';
                    slot.innerHTML = '<div class="slot-placeholder">➕</div>';
                }
            }
        } else {
            slot.classList.remove('filled');
            slot.style.borderColor = '#ffb6c1';
            slot.innerHTML = '<div class="slot-placeholder">➕</div>';
        }
    });
    
    // Update visual state of ingredient tiles to reflect if they're in recipe
    updateIngredientTilesVisualState();
}

function updateIngredientTilesVisualState() {
    // Update all ingredient tiles to show if they're already in recipe
    const ingredientTiles = document.querySelectorAll('.ingredient-tile[data-ingredient-id]');
    ingredientTiles.forEach(tile => {
        const ingredientId = tile.dataset.ingredientId;
        const isInRecipe = recipeSlots.includes(ingredientId);
        
        if (isInRecipe) {
            tile.classList.add('already-in-recipe');
        } else {
            tile.classList.remove('already-in-recipe');
        }
    });
}

function setupInventoryFadeEffects() {
    // Setup fade effects for both layout 1 and layout 2 inventory grids
    const grids = [
        document.getElementById('ingredients-grid'),
        document.getElementById('ingredients-grid-2'),
        document.querySelector('.layout2-inventory-scroll')
    ].filter(g => g !== null);
    
    grids.forEach(grid => {
        updateFadeEffect(grid);
        
        // Update on scroll (passive listener for better performance)
        grid.addEventListener('scroll', () => {
            updateFadeEffect(grid);
        }, { passive: true });
        
        // Update on resize (in case content changes)
        const resizeObserver = new ResizeObserver(() => {
            updateFadeEffect(grid);
        });
        resizeObserver.observe(grid);
    });
}

function handleDiceClick() {
    // Clear current recipe
    recipeSlots.fill(null);
    for (let i = 0; i < 4; i++) {
        updateRecipeSlotDisplay(i);
    }
    
    // Get all available ingredients
    if (ingredients.length === 0) {
        console.warn('No ingredients available');
        return;
    }
    
    // Randomly select 4 unique ingredients
    const availableIngredients = [...ingredients];
    const selectedIngredients = [];
    
    for (let i = 0; i < 4 && availableIngredients.length > 0; i++) {
        const randomIndex = Math.floor(Math.random() * availableIngredients.length);
        const selectedIngredient = availableIngredients.splice(randomIndex, 1)[0];
        selectedIngredients.push(selectedIngredient);
    }
    
    // Add selected ingredients to recipe slots
    selectedIngredients.forEach((ingredient, index) => {
        if (index < 4) {
            window.app.setRecipeSlot(index, ingredient.id);
        }
    });
    
    // Visual feedback - briefly highlight the dice button
    const diceButtons = [
        document.getElementById('dice-button'),
        document.getElementById('dice-button-2')
    ];
    diceButtons.forEach(button => {
        if (button) {
            button.style.transform = 'rotate(180deg)';
            button.style.transition = 'transform 0.5s ease';
            setTimeout(() => {
                button.style.transform = '';
            }, 500);
        }
    });
}

function handleReset() {
    // Clear all recipe slots
    recipeSlots.fill(null);
    for (let i = 0; i < 4; i++) {
        updateRecipeSlotDisplay(i);
    }
    
    // Clear reference image
    clearReferenceImage();
    
    // No toast feedback
}

function updateFadeEffect(grid) {
    if (!grid) return;
    
    const isHorizontal = grid.classList.contains('layout2-inventory-scroll');
    
    if (isHorizontal) {
        // Horizontal scrolling
        const scrollLeft = grid.scrollLeft;
        const scrollWidth = grid.scrollWidth;
        const clientWidth = grid.clientWidth;
        
        // Check if scrolled to start
        if (scrollLeft <= 1) {
            grid.classList.add('scrolled-to-start');
        } else {
            grid.classList.remove('scrolled-to-start');
        }
        
        // Check if scrolled to end
        if (scrollLeft + clientWidth >= scrollWidth - 1) {
            grid.classList.add('scrolled-to-end');
        } else {
            grid.classList.remove('scrolled-to-end');
        }
    } else {
        // Vertical scrolling - always show fades for visual effect
        // Check horizontal overflow
        const scrollLeft = grid.scrollLeft;
        const scrollWidth = grid.scrollWidth;
        const clientWidth = grid.clientWidth;
        
        // Always show fades (for visual polish), but hide when scrolled to edges
        if (scrollLeft <= 1) {
            grid.classList.add('scrolled-to-start');
        } else {
            grid.classList.remove('scrolled-to-start');
        }
        
        if (scrollLeft + clientWidth >= scrollWidth - 1) {
            grid.classList.add('scrolled-to-end');
        } else {
            grid.classList.remove('scrolled-to-end');
        }
    }
}

async function showImageMetadata(imageUrl, prompt, createdAt, metadata = null) {
    const metadataModal = document.getElementById('image-metadata-modal');
    const metadataContent = document.getElementById('image-metadata-content');
    
    if (!metadataModal || !metadataContent) {
        console.error('Metadata modal elements not found');
        return;
    }
    
    // Use provided metadata, or try to fetch from API
    let fullMetadata = metadata;
    if (!fullMetadata) {
        try {
            const response = await fetch('/api/generated-images');
            const images = await response.json();
            const matchingImage = images.find(img => img.url === imageUrl);
            if (matchingImage && matchingImage.metadata) {
                fullMetadata = matchingImage.metadata;
            }
        } catch (error) {
            console.error('Failed to fetch metadata:', error);
        }
    }
    
    // Format creation date
    const dateObj = createdAt ? new Date(createdAt * 1000) : new Date();
    const formattedDate = dateObj.toLocaleString();
    
    // Build content
    let content = `
        <div class="metadata-section">
            <div class="metadata-label">Created:</div>
            <div class="metadata-value">${formattedDate}</div>
        </div>
        <div class="metadata-section">
            <div class="metadata-label">Prompt:</div>
            <div class="metadata-value metadata-prompt">${prompt || (fullMetadata?.prompt || 'No prompt available')}</div>
        </div>
    `;
    
    // Add recipe items if available
    if (fullMetadata && fullMetadata.recipe_items && fullMetadata.recipe_items.length > 0) {
        const itemsHtml = fullMetadata.recipe_items.map(item => {
            const ing = item.ingredient;
            if (ing) {
                return `<div style="padding: 4px 0; border-bottom: 1px solid var(--color-border);">
                    <strong>${ing.name}</strong> <span style="color: var(--color-text-secondary); font-size: 0.875rem;">(${ing.category})</span>
                </div>`;
            }
            return `<div style="padding: 4px 0; border-bottom: 1px solid var(--color-border);">
                <strong>${item.id}</strong>
            </div>`;
        }).join('');
        
        content += `
            <div class="metadata-section">
                <div class="metadata-label">Ingredients Used:</div>
                <div class="metadata-value">${itemsHtml}</div>
            </div>
        `;
    }
    
    // Add reference images if available
    if (fullMetadata && fullMetadata.reference_image_urls && fullMetadata.reference_image_urls.length > 0) {
        const refImagesHtml = fullMetadata.reference_image_urls.map(url => 
            `<div style="margin: 4px 0;"><a href="${url}" target="_blank" style="color: var(--color-primary);">${url}</a></div>`
        ).join('');
        
        content += `
            <div class="metadata-section">
                <div class="metadata-label">Reference Images:</div>
                <div class="metadata-value">${refImagesHtml}</div>
            </div>
        `;
    }
    
    // Add free text if available
    if (fullMetadata && fullMetadata.free_text_description) {
        content += `
            <div class="metadata-section">
                <div class="metadata-label">User Description:</div>
                <div class="metadata-value">${fullMetadata.free_text_description}</div>
            </div>
        `;
    }
    
    // Add dimensions if available
    if (fullMetadata && (fullMetadata.image_width || fullMetadata.image_height)) {
        content += `
            <div class="metadata-section">
                <div class="metadata-label">Dimensions:</div>
                <div class="metadata-value">${fullMetadata.image_width || '?'} × ${fullMetadata.image_height || '?'}</div>
            </div>
        `;
    }
    
    metadataContent.innerHTML = content;
    metadataModal.classList.add('active');
}

function deleteImage(imageUrl, filename, itemElement) {
    if (!filename) {
        // Try to extract filename from URL
        const urlParts = imageUrl.split('/');
        filename = urlParts[urlParts.length - 1];
    }
    
    if (!filename) {
        console.error('Cannot delete image: no filename provided');
        return;
    }
    
    // Make API call to mark as deleted (no confirmation needed)
    fetch('/api/delete-image', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ filename: filename })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Mark as deleted in both galleries
            const galleries = [
                document.getElementById('gallery-container'),
                document.getElementById('gallery-container-2')
            ].filter(g => g !== null);
            
            galleries.forEach(gallery => {
                const items = gallery.querySelectorAll(`[data-image-url="${imageUrl}"]`);
                items.forEach(item => {
                    item.dataset.deleted = 'true';
                    // Hide the item if we're not viewing deleted images
                    if (!gallery.dataset.showDeleted) {
                        item.style.display = 'none';
                    }
                });
                
                // Check if we need to show empty message (only if not viewing deleted)
                if (!gallery.dataset.showDeleted) {
                    const visibleItems = Array.from(gallery.children).filter(item => {
                        return item.style.display !== 'none' && !item.dataset.deleted;
                    });
                    if (visibleItems.length === 0 && !gallery.querySelector('.gallery-empty')) {
                        const emptyMsg = document.createElement('div');
                        emptyMsg.className = 'gallery-empty';
                        emptyMsg.textContent = 'No images yet. Create your first picture!';
                        gallery.appendChild(emptyMsg);
                    }
                }
            });
        } else {
            console.error('Failed to delete image: ' + (data.error || 'Unknown error'));
        }
    })
    .catch(error => {
        console.error('Error deleting image:', error);
    });
}


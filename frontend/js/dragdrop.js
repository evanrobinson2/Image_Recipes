// Drag and drop functionality

document.addEventListener('DOMContentLoaded', () => {
    setupDragAndDrop();
});

let isDragging = false;
// Make isDragging available globally
window.isDragging = false;

function setupDragAndDrop() {
    // Make ingredient tiles draggable
    document.addEventListener('dragstart', (e) => {
        if (e.target.classList.contains('ingredient-tile')) {
            isDragging = true;
            window.isDragging = true;
            e.target.classList.add('dragging');
            e.dataTransfer.effectAllowed = 'move';
            e.dataTransfer.setData('text/plain', e.target.dataset.ingredientId);
        }
    });
    
    document.addEventListener('dragend', (e) => {
        if (e.target.classList.contains('ingredient-tile')) {
            e.target.classList.remove('dragging');
            // Reset dragging flag after a short delay to prevent click after drag
            setTimeout(() => {
                isDragging = false;
                window.isDragging = false;
            }, 100);
        }
        
        // Clean up drag-over state from any slots when drag ends
        if (currentDragOverSlot) {
            currentDragOverSlot.classList.remove('drag-over');
            currentDragOverSlot = null;
        }
        
        // Also remove drag-over from all slots as a safety measure
        document.querySelectorAll('.recipe-slot.drag-over').forEach(slot => {
            slot.classList.remove('drag-over');
        });
    });
    
    // Track which slot we're currently over
    let currentDragOverSlot = null;
    
    // Recipe slot drop zones
    document.addEventListener('dragover', (e) => {
        // Use closest to find the recipe slot, even if we're over a child element
        const recipeSlot = e.target.closest('.recipe-slot');
        if (recipeSlot) {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
            
            // Only update if we've moved to a different slot
            if (currentDragOverSlot !== recipeSlot) {
                // Remove drag-over from previous slot
                if (currentDragOverSlot) {
                    currentDragOverSlot.classList.remove('drag-over');
                }
                // Add drag-over to current slot
                recipeSlot.classList.add('drag-over');
                currentDragOverSlot = recipeSlot;
            }
        }
    });
    
    document.addEventListener('dragleave', (e) => {
        // Use closest to find the recipe slot
        const recipeSlot = e.target.closest('.recipe-slot');
        
        // Check if we're actually leaving the slot (not just moving to a child element)
        // relatedTarget tells us what element we're moving to
        if (recipeSlot && e.relatedTarget) {
            // If the related target is still within the recipe slot, don't remove the class
            if (!recipeSlot.contains(e.relatedTarget)) {
                recipeSlot.classList.remove('drag-over');
                if (currentDragOverSlot === recipeSlot) {
                    currentDragOverSlot = null;
                }
            }
        } else if (recipeSlot && !e.relatedTarget) {
            // If there's no related target, we're leaving the document
            recipeSlot.classList.remove('drag-over');
            if (currentDragOverSlot === recipeSlot) {
                currentDragOverSlot = null;
            }
        }
    });
    
    document.addEventListener('drop', (e) => {
        // Use closest to find the recipe slot, even if we're over a child element
        const recipeSlot = e.target.closest('.recipe-slot');
        if (recipeSlot) {
            e.preventDefault();
            recipeSlot.classList.remove('drag-over');
            currentDragOverSlot = null;
            
            const ingredientId = e.dataTransfer.getData('text/plain');
            const slotIndex = parseInt(recipeSlot.dataset.slotIndex);
            
            if (ingredientId && window.app) {
                // Add wiggle animation
                recipeSlot.style.animation = 'wiggle 0.5s ease';
                setTimeout(() => {
                    recipeSlot.style.animation = '';
                }, 500);
                
                window.app.setRecipeSlot(slotIndex, ingredientId);
            }
        }
    });
}


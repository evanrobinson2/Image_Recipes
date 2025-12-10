// Visual icon mapping for ingredients - picture-first design
const ingredientIcons = {
    // Color Palette
    "color_rainbow_pastel": "🌈",
    "color_candy_neon": "💎",
    "color_soft_pink": "🌸",
    
    // Line Style
    "line_cartoon_thick": "✏️",
    "line_sketchy_crayon": "🖍️",
    "line_smooth_anime": "🖊️",
    
    // Mood Tone
    "mood_silly_chaotic": "🤪",
    "mood_cozy_safe": "🏠",
    "mood_magical_fairy": "🧚",
    
    // World Setting
    "world_cloud_city": "☁️",
    "world_pony_meadow": "🌿",
    "world_candy_kingdom": "🍭",
    
    // Camera Style
    "cam_topdown_soft": "📐",
    "cam_3q_isometric": "📦",
    
    // Detail Level
    "detail_low_simplified": "🔷",
    "detail_medium_story": "📖",
    
    // Safety
    "safety_kid_friendly": "🛡️",
    
    // Character Style
    "char_chibi_proport": "👶",
    
    // FX
    "fx_glitter_stars": "✨",
    "fx_soft_glow": "💫"
};

// Category colors for visual organization
const categoryColors = {
    "color_palette": "#FFB6C1",
    "line_style": "#FFD700",
    "mood_tone": "#DDA0DD",
    "world_setting": "#98FB98",
    "camera_style": "#87CEEB",
    "detail_level": "#F0E68C",
    "safety": "#FFA07A",
    "character_style": "#FF69B4",
    "fx": "#FF1493"
};

function getIngredientIcon(ingredientId) {
    return ingredientIcons[ingredientId] || "⭐";
}

function getCategoryColor(category) {
    return categoryColors[category] || "#FFB6C1";
}




"""Ingredient management and loading."""

import json
import os
from typing import List, Dict
from .models import Ingredient


def load_ingredients() -> List[Ingredient]:
    """Load ingredients from JSON file."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ingredients_path = os.path.join(base_dir, "src", "data", "ingredients.json")
    
    with open(ingredients_path, "r") as f:
        data = json.load(f)
    
    return [Ingredient(**item) for item in data]


def get_ingredient_by_id(ingredient_id: str) -> Ingredient:
    """Get a specific ingredient by ID."""
    ingredients = load_ingredients()
    for ing in ingredients:
        if ing.id == ingredient_id:
            return ing
    raise ValueError(f"Ingredient {ingredient_id} not found")


def get_ingredients_by_category(category: str) -> List[Ingredient]:
    """Get all ingredients in a specific category."""
    ingredients = load_ingredients()
    return [ing for ing in ingredients if ing.category == category]


def get_ingredients_dict() -> Dict[str, Ingredient]:
    """Get ingredients as a dictionary keyed by ID."""
    ingredients = load_ingredients()
    return {ing.id: ing for ing in ingredients}


def get_ingredient_image_url(ingredient_id: str, category: str, base_url: str = "") -> str:
    """Get the image URL for an ingredient based on its category and ID.
    
    Maps ingredients to available inventory images:
    - character_style -> friends/ (01-05)
    - color_palette -> outfits/ (06-10)
    - world_setting -> places/ (11-15)
    
    Uses a hash of the ingredient ID to consistently map to an image.
    """
    # Map categories to inventory folders and image ranges
    category_map = {
        "character_style": ("friends", ["01_star_puppy.png", "02_star_kitten.png", "03_star_bunny.png", "04_star_duckling.png", "05_star_teddy.png"]),
        "color_palette": ("outfits", ["06_rainbow_party_dress.png", "07_rainbow_hoodie.png", "08_rainbow_jeans_shirt.png", "09_rainbow_suit.png", "10_rainbow_wedding_dress.png"]),
        "world_setting": ("places", ["11_cotton_candy_shop.png", "12_cotton_playground_slide.png", "13_cotton_castle_gate.png", "14_cotton_picnic_blanket.png", "15_cotton_treehouse.png"])
    }
    
    if category not in category_map:
        return ""  # No image for this category
    
    folder, images = category_map[category]
    
    # Use hash of ingredient ID to consistently map to an image
    image_index = hash(ingredient_id) % len(images)
    filename = images[image_index]
    
    if base_url:
        return f"{base_url}/static/inventory/{folder}/{filename}"
    else:
        return f"/static/inventory/{folder}/{filename}"




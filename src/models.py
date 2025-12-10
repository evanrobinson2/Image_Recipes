"""Data models for the Style Crafter application."""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class RecipeItem:
    """Represents an ingredient placed in a recipe slot."""
    id: str
    slot_index: int


@dataclass
class CreateRequest:
    """Request model for image creation."""
    recipe_items: List[RecipeItem]
    free_text_description: Optional[str] = None
    reference_image_ids: Optional[List[str]] = None  # Support up to 16 reference images
    image_width: Optional[int] = None
    image_height: Optional[int] = None


@dataclass
class PromptResponse:
    """Response model for prompt generation."""
    image_prompt: str
    debug: Optional[dict] = None


@dataclass
class Ingredient:
    """Represents a style ingredient."""
    id: str
    name: str
    category: str
    style_injection: str


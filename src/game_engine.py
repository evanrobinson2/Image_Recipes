"""Game engine for processing recipe creation requests."""

import json
import logging
from typing import List, Optional, Generator
from .models import CreateRequest, Ingredient
from .ingredients import get_ingredients_dict
from .openai_client import OpenAIClient
from .utils.logging_config import get_logger

logger = get_logger(__name__)


class GameEngine:
    """Main game engine for processing image generation requests."""
    
    def __init__(self):
        logger.info("Initializing GameEngine")
        try:
            self.openai_client = OpenAIClient()
            self.ingredients_dict = get_ingredients_dict()
            self._current_request = None  # Store current request for metadata
            logger.info(f"GameEngine initialized with {len(self.ingredients_dict)} ingredients")
        except Exception as e:
            logger.error(f"Failed to initialize GameEngine: {e}", exc_info=True)
            raise
    
    def process_creation_request(
        self,
        request: CreateRequest
    ) -> Generator[dict, None, None]:
        # Store request for metadata saving
        self._current_request = request
        """Process a creation request and yield SSE events."""
        logger.info(
            f"Processing creation request | "
            f"Ingredients: {len(request.recipe_items)} | "
            f"Has text: {bool(request.free_text_description)} | "
            f"Reference images: {len(request.reference_image_ids) if request.reference_image_ids else 0}"
        )
        
        # Stage 1: Prompt Generation
        logger.debug("Starting prompt generation")
        yield {"status": "generating_prompt", "message": "Creating your style recipe..."}
        
        # Get ingredients from recipe items
        ingredients = []
        for item in request.recipe_items:
            if item.id in self.ingredients_dict:
                ingredients.append(self.ingredients_dict[item.id])
            else:
                logger.warning(f"Unknown ingredient ID: {item.id}")
        
        logger.debug(f"Resolved {len(ingredients)} ingredients from {len(request.recipe_items)} recipe items")
        
        # Get reference image paths if provided (up to 16 images)
        reference_image_paths = []
        if request.reference_image_ids:
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ref_dir = os.path.join(base_dir, "static", "reference")
            generated_dir = os.path.join(base_dir, "static", "generated")
            
            # Limit to 16 images as per API specification
            image_ids = request.reference_image_ids[:16]
            
            for image_id in image_ids:
                reference_image_path = None
                
                # Helper function to validate image file
                def is_valid_image_file(filepath):
                    """Check if file is a valid image file."""
                    if not os.path.exists(filepath):
                        return False
                    
                    # Check file extension
                    ext = os.path.splitext(filepath)[1].lower()
                    valid_extensions = ['.png', '.jpg', '.jpeg', '.webp', '.gif']
                    if ext not in valid_extensions:
                        logger.warning(f"Invalid image extension: {filepath} (ext: {ext})")
                        return False
                    
                    # Exclude partial images and metadata files
                    filename = os.path.basename(filepath)
                    if '_partial' in filename or filename.endswith('.txt') or filename.endswith('.json'):
                        logger.warning(f"Excluding partial/metadata file: {filepath}")
                        return False
                    
                    # Check file size (must be at least 5KB to be a valid image - 1x1 pixel images are ~70 bytes)
                    file_size = os.path.getsize(filepath)
                    if file_size < 5120:  # 5KB minimum
                        logger.warning(f"Image file too small (likely placeholder/corrupted): {filepath} ({file_size} bytes)")
                        return False
                    
                    return True
                
                # First check reference directory
                if os.path.exists(ref_dir):
                    for filename in os.listdir(ref_dir):
                        if filename.startswith(image_id):
                            candidate_path = os.path.join(ref_dir, filename)
                            if is_valid_image_file(candidate_path):
                                reference_image_path = candidate_path
                                logger.debug(f"Found reference image in reference dir: {reference_image_path}")
                                break
                
                # If not found, check generated directory (for using generated images as reference)
                if not reference_image_path and os.path.exists(generated_dir):
                    for filename in os.listdir(generated_dir):
                        # Check if filename starts with the image ID (UUID format)
                        # Also exclude partial images and metadata files
                        if (filename.startswith(image_id) and 
                            not filename.endswith('_partial.png') and
                            not filename.endswith('.txt') and
                            not filename.endswith('.json')):
                            candidate_path = os.path.join(generated_dir, filename)
                            if is_valid_image_file(candidate_path):
                                reference_image_path = candidate_path
                                logger.debug(f"Found reference image in generated dir: {reference_image_path}")
                                break
                
                if reference_image_path:
                    reference_image_paths.append(reference_image_path)
                else:
                    logger.warning(f"Reference image not found or invalid: {image_id}")
            
            if len(request.reference_image_ids) > 16:
                logger.warning(f"More than 16 reference images provided ({len(request.reference_image_ids)}), using first 16")
        
        # Generate prompt
        try:
            logger.info("Calling OpenAI API for prompt generation")
            # Pass all reference images to prompt generation so GPT can combine them intelligently
            prompt = self.openai_client.generate_prompt(
                ingredients=ingredients,
                free_text=request.free_text_description,
                reference_image_paths=reference_image_paths if reference_image_paths else None
            )
            logger.info(f"Prompt generated successfully (length: {len(prompt)} chars)")
            logger.debug(f"Generated prompt: {prompt[:200]}...")  # Log first 200 chars
            
            yield {
                "status": "prompt_generated",
                "message": "Style recipe ready!",
                "prompt": prompt
            }
        except Exception as e:
            logger.error(f"Failed to generate prompt: {e}", exc_info=True)
            yield {
                "status": "error",
                "message": f"Failed to generate prompt: {str(e)}"
            }
            return
        
        # Stage 2: Image Generation
        logger.debug("Starting image generation")
        yield {"status": "generating_image", "message": "Painting your picture..."}
        
        try:
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            output_dir = os.path.join(base_dir, "static", "generated")
            
            logger.info("Calling OpenAI API for image generation with streaming")
            # Get image dimensions from request (default to 1024x1024)
            image_width = request.image_width if request.image_width else 1024
            image_height = request.image_height if request.image_height else 1024
            
            # Validate and convert to supported sizes for GPT-image-1
            # Supported: 1024x1024, 1024x1536, 1536x1024, auto
            valid_sizes = {
                (1024, 1024): "1024x1024",
                (1024, 1536): "1024x1536",
                (1536, 1024): "1536x1024",
            }
            
            # Check if exact match
            if (image_width, image_height) in valid_sizes:
                image_size = valid_sizes[(image_width, image_height)]
            else:
                # Round to nearest valid size or default to 1024x1024
                logger.warning(f"Invalid image size {image_width}x{image_height}, converting to valid size")
                # Try to match closest valid size
                if image_width == image_height:
                    # Square - use 1024x1024
                    image_size = "1024x1024"
                elif image_width > image_height:
                    # Landscape - use 1536x1024
                    image_size = "1536x1024"
                else:
                    # Portrait - use 1024x1536
                    image_size = "1024x1536"
                logger.info(f"Converted {image_width}x{image_height} to {image_size}")
            
            image_generator = self.openai_client.generate_image(
                prompt=prompt,
                reference_image_paths=reference_image_paths if reference_image_paths else None,
                output_dir=output_dir,
                stream_partial_images=True,
                size=image_size
            )
            
            final_image_url = None
            partial_count = 0
            
            # Handle streaming partial images
            for image_result in image_generator:
                if isinstance(image_result, dict):
                    if image_result.get("type") == "partial":
                        # Yield partial image
                        partial_count += 1
                        logger.debug(f"Received partial image {partial_count}: {image_result.get('image_url')}")
                        yield {
                            "status": "partial_image",
                            "message": f"Painting... ({partial_count}/3)",
                            "image_url": image_result.get("image_url"),
                            "is_final": False
                        }
                    elif image_result.get("type") == "final":
                        # Final image received
                        final_image_url = image_result.get("image_url")
                        logger.info(f"Final image received: {final_image_url}")
                        break
                else:
                    # Fallback: if it's a string (non-streaming mode), use it as final URL
                    final_image_url = image_result
                    break
            
            # If we didn't get a final image from streaming, try to get it
            if not final_image_url:
                # Try one more time without streaming as fallback
                logger.warning("Streaming didn't return final image, trying non-streaming fallback")
                # Get image dimensions from request (default to 1024x1024)
                image_width = request.image_width if request.image_width else 1024
                image_height = request.image_height if request.image_height else 1024
                image_size = f"{image_width}x{image_height}"
                
                result_generator = self.openai_client.generate_image(
                    prompt=prompt,
                    reference_image_paths=reference_image_paths if reference_image_paths else None,
                    output_dir=output_dir,
                    stream_partial_images=False,
                    size=image_size
                )
                # Non-streaming mode yields a dict with final image
                for item in result_generator:
                    if isinstance(item, dict) and item.get("type") == "final":
                        final_image_url = item.get("image_url")
                        break
            
            if final_image_url:
                logger.info(f"Image generated successfully: {final_image_url}")
                
                # Save comprehensive metadata to JSON file alongside the image
                try:
                    import json
                    from datetime import datetime
                    # Extract image ID from URL (e.g., "/static/generated/{image_id}.png")
                    image_filename = final_image_url.split('/')[-1]  # Get "image_id.png"
                    image_id = image_filename.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.webp', '')
                    metadata_path = os.path.join(output_dir, f"{image_id}.json")
                    
                    # Build comprehensive metadata dictionary
                    metadata = {
                        "image_id": image_id,
                        "image_url": final_image_url,
                        "created_at": datetime.now().isoformat(),
                        "deleted": False,  # Soft delete flag (for future use)
                        "prompt": prompt,
                        "recipe_items": [
                            {
                                "id": item.id,
                                "slot_index": item.slot_index,
                                "ingredient": {
                                    "id": item.id,
                                    "name": self.ingredients_dict[item.id].name if item.id in self.ingredients_dict else None,
                                    "category": self.ingredients_dict[item.id].category if item.id in self.ingredients_dict else None,
                                    "style_injection": self.ingredients_dict[item.id].style_injection if item.id in self.ingredients_dict else None
                                } if item.id in self.ingredients_dict else None
                            }
                            for item in (self._current_request.recipe_items if self._current_request else [])
                        ],
                        "free_text_description": self._current_request.free_text_description if self._current_request else None,
                        "reference_image_ids": self._current_request.reference_image_ids if self._current_request and self._current_request.reference_image_ids else [],
                        "reference_image_urls": [],  # Will be populated below
                        "image_width": self._current_request.image_width if self._current_request else None,
                        "image_height": self._current_request.image_height if self._current_request else None
                    }
                    
                    # Add reference image URLs if available
                    if reference_image_paths:
                        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                        ref_dir = os.path.join(base_dir, "static", "reference")
                        generated_dir = os.path.join(base_dir, "static", "generated")
                        
                        for ref_path in reference_image_paths:
                            if ref_path.startswith(ref_dir):
                                # Reference image from reference directory
                                ref_filename = os.path.basename(ref_path)
                                metadata["reference_image_urls"].append(f"/static/reference/{ref_filename}")
                            elif ref_path.startswith(generated_dir):
                                # Reference image from generated directory
                                ref_filename = os.path.basename(ref_path)
                                metadata["reference_image_urls"].append(f"/static/generated/{ref_filename}")
                    
                    # Write metadata to JSON file
                    with open(metadata_path, 'w', encoding='utf-8') as f:
                        json.dump(metadata, f, indent=2, ensure_ascii=False)
                    logger.info(f"Saved metadata to {metadata_path}")
                except Exception as e:
                    logger.warning(f"Failed to save metadata file: {e}", exc_info=True)
                
                yield {
                    "status": "done",
                    "message": "Your picture is ready!",
                    "image_url": final_image_url,
                    "prompt_used": prompt
                }
            else:
                raise ValueError("No final image received from generation")
        except Exception as e:
            logger.error(f"Failed to generate image: {e}", exc_info=True)
            yield {
                "status": "error",
                "message": f"Failed to generate image: {str(e)}"
            }


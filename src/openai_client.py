"""OpenAI API client for prompt generation and image creation."""

import os
import uuid
import logging
import json
import base64
from typing import Optional
from openai import OpenAI
from .models import Ingredient
from .utils.logging_config import get_logger
from .utils.config import get_game_prompt

logger = get_logger(__name__)


class OpenAIClient:
    """Client for interacting with OpenAI APIs."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OPENAI_API_KEY environment variable not set")
            raise ValueError("OPENAI_API_KEY environment variable not set")
        logger.info("Initializing OpenAI client")
        self.client = OpenAI(api_key=api_key)
        logger.debug("OpenAI client initialized successfully")
    
    def generate_prompt(
        self,
        ingredients: list[Ingredient],
        free_text: Optional[str] = None,
        reference_image_path: Optional[str] = None,
        reference_image_paths: Optional[list[str]] = None
    ) -> str:
        """Generate an image prompt from ingredients and optional text."""
        # Normalize to use reference_image_paths (support both single and multiple)
        if reference_image_paths is None:
            reference_image_paths = [reference_image_path] if reference_image_path else []
        elif reference_image_path and reference_image_path not in reference_image_paths:
            # If both provided, combine them
            reference_image_paths = [reference_image_path] + reference_image_paths
        
        # Filter out None values and limit to reasonable number for prompt generation
        reference_image_paths = [path for path in reference_image_paths if path]
        if len(reference_image_paths) > 10:  # Limit for prompt generation (less than image gen's 16)
            logger.warning(f"More than 10 reference images for prompt generation ({len(reference_image_paths)}), using first 10")
            reference_image_paths = reference_image_paths[:10]
        
        logger.debug(
            f"Generating prompt | "
            f"Ingredients: {len(ingredients)} | "
            f"Has text: {bool(free_text)} | "
            f"Reference images: {len(reference_image_paths)}"
        )
        
        # Combine style injections
        style_parts = [ing.style_injection for ing in ingredients]
        combined_style = ", ".join(style_parts)
        logger.debug(f"Combined style length: {len(combined_style)} chars")
        
        # Build the user message
        user_message = f"Style ingredients: {combined_style}"
        if free_text:
            user_message += f"\n\nUser description: {free_text}"
        if reference_image_paths:
            if len(reference_image_paths) == 1:
                user_message += "\n\nUse the reference image to inform the character's appearance."
            else:
                user_message += f"\n\nUse the {len(reference_image_paths)} reference images to create a prompt that combines elements from all of them. For example, if one image shows a unicorn and another shows a kid, you might create a prompt like 'a kid riding a unicorn' or 'a kid-unicorn hybrid creature' - be creative in how you combine them!"
        
        # Load system prompt from config
        system_prompt = get_game_prompt()
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        # Add all reference images if provided (GPT-5.1 supports multiple images in vision)
        if reference_image_paths:
            try:
                import base64
                user_content = [{"type": "text", "text": user_message}]
                
                # Add all reference images to the message
                for ref_path in reference_image_paths:
                    if not os.path.exists(ref_path):
                        logger.warning(f"Reference image not found for prompt generation: {ref_path}")
                        continue
                    
                    try:
                        with open(ref_path, "rb") as img_file:
                            image_data = base64.b64encode(img_file.read()).decode('utf-8')
                            # Determine image MIME type from extension
                            ext = os.path.splitext(ref_path)[1].lower()
                            mime_type = {
                                '.png': 'image/png',
                                '.jpg': 'image/jpeg',
                                '.jpeg': 'image/jpeg',
                                '.webp': 'image/webp',
                                '.gif': 'image/gif'
                            }.get(ext, 'image/png')
                            
                            # Add image to user message
                            user_content.append({
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{image_data}"
                                }
                            })
                    except Exception as e:
                        logger.warning(f"Failed to encode reference image {ref_path} for prompt generation: {e}")
                        continue
                
                # Only update messages if we successfully added at least one image
                if len(user_content) > 1:  # More than just the text
                    messages[1] = {"role": "user", "content": user_content}
                    logger.debug(f"Added {len(user_content) - 1} reference image(s) to prompt generation message")
            except Exception as e:
                # If vision isn't supported or encoding fails, just use text
                logger.warning(f"Failed to add reference images to prompt generation: {e}")
                pass
        
        try:
            logger.info(f"API CALL: chat.completions.create | model=gpt-5.1 | num_messages={len(messages)} | temperature=0.7")
            response = self.client.chat.completions.create(
                model="gpt-5.1",  # Upgraded to GPT-5.1
                messages=messages,
                temperature=0.7,
                max_completion_tokens=300,
                reasoning_effort="none"  # Set to 'none' for faster responses, can be 'low', 'medium', or 'high'
            )
            
            prompt = response.choices[0].message.content.strip()
            logger.info(f"API RESPONSE: chat.completions.create | status=success | prompt_length={len(prompt)} chars")
            logger.debug(f"Generated prompt: {prompt[:200]}...")  # Log first 200 chars
            return prompt
        except Exception as e:
            logger.error(f"OpenAI API error during prompt generation: {e}", exc_info=True)
            raise
    
    def generate_image(
        self,
        prompt: str,
        reference_image_path: Optional[str] = None,
        reference_image_paths: Optional[list[str]] = None,
        output_dir: str = "static/generated",
        stream_partial_images: bool = True,
        size: str = "1024x1024"
    ):
        """Generate an image from a prompt using GPT-image-1, with optional reference images (up to 16).
        
        If stream_partial_images is True, yields partial images as they're generated.
        Otherwise, yields a dict with the final image.
        
        Args:
            reference_image_path: Single reference image (legacy support)
            reference_image_paths: List of reference image paths (up to 16)
        """
        # Normalize to use reference_image_paths
        if reference_image_paths is None:
            reference_image_paths = [reference_image_path] if reference_image_path else []
        elif reference_image_path and reference_image_path not in reference_image_paths:
            # If both provided, combine them
            reference_image_paths = [reference_image_path] + reference_image_paths
        
        # Limit to 16 images as per API specification
        if len(reference_image_paths) > 16:
            logger.warning(f"More than 16 reference images provided ({len(reference_image_paths)}), using first 16")
            reference_image_paths = reference_image_paths[:16]
        
        # Filter out None values
        reference_image_paths = [path for path in reference_image_paths if path]
        
        import os
        import base64
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate unique filename
        image_id = str(uuid.uuid4())
        output_path = os.path.join(output_dir, f"{image_id}.png")
        
        # GPT-image-1 supports reference images via the image parameter (up to 16 images)
        # The API accepts reference images as file objects or paths
        try:
            if reference_image_paths and len(reference_image_paths) > 0:
                # Filter to only existing paths
                existing_paths = [path for path in reference_image_paths if path and os.path.exists(path)]
                
                if not existing_paths:
                    logger.warning("No valid reference image paths found")
                    reference_image_paths = []
                else:
                    reference_image_paths = existing_paths
                    logger.info(f"Using {len(reference_image_paths)} reference image(s)")
                
                if reference_image_paths and len(reference_image_paths) > 0:
                    # GPT-image-1 with reference images (up to 16)
                    # Open all reference images as file objects
                    image_files = []
                    try:
                        for ref_path in reference_image_paths:
                            try:
                                img_file = open(ref_path, "rb")
                                image_files.append(img_file)
                            except Exception as e:
                                logger.warning(f"Failed to open reference image {ref_path}: {e}")
                        
                        if not image_files:
                            logger.warning("No valid reference image files could be opened")
                            reference_image_paths = []
                        else:
                            try:
                                # Prepare image parameter - use list for multiple images, single file for one image
                                # According to official docs: images.edit() accepts image as a list for multiple images
                                if len(image_files) == 1:
                                    image_param = image_files[0]
                                else:
                                    # Multiple images - pass as list (SDK handles this automatically)
                                    image_param = image_files
                                
                                # Use images.edit() for reference images (supports both single and multiple)
                                # This is the correct method according to official OpenAI documentation
                                if stream_partial_images:
                                    # Streaming mode with partial images
                                    logger.info(f"API CALL: images.edit | model=gpt-image-1 | size={size} | stream=True | partial_images=3 | num_images={len(image_files)}")
                                    try:
                                        stream = self.client.images.edit(
                                            model="gpt-image-1",
                                            image=image_param,  # Single file or list of files
                                            prompt=prompt,
                                            size=size,
                                            output_format="png",
                                            partial_images=3,  # Maximum partial images
                                            stream=True
                                        )
                                        logger.info(f"API RESPONSE: images.edit (streaming) | generator received")
                                        # Handle streaming response
                                        for event in stream:
                                            if hasattr(event, 'type'):
                                                if event.type == "image_generation.partial_image":
                                                    # Partial image received
                                                    if hasattr(event, 'b64_json') and event.b64_json:
                                                        partial_id = str(uuid.uuid4())
                                                        partial_path = os.path.join(output_dir, f"{partial_id}_partial.png")
                                                        partial_data = base64.b64decode(event.b64_json)
                                                        with open(partial_path, "wb") as f:
                                                            f.write(partial_data)
                                                        partial_url = f"/static/generated/{partial_id}_partial.png"
                                                        yield {"type": "partial", "image_url": partial_url, "is_final": False}
                                                elif event.type == "image_generation.completed":
                                                    # Final image received
                                                    if hasattr(event, 'b64_json') and event.b64_json:
                                                        image_data_bytes = base64.b64decode(event.b64_json)
                                                        with open(output_path, "wb") as f:
                                                            f.write(image_data_bytes)
                                                        # Prompt will be saved as part of metadata in game_engine
                                                        yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                                        return
                                                    elif hasattr(event, 'url') and event.url:
                                                        import requests
                                                        image_response = requests.get(event.url)
                                                        with open(output_path, "wb") as f:
                                                            f.write(image_response.content)
                                                        # Prompt will be saved as part of metadata in game_engine
                                                        yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                                        return
                                    except Exception as stream_error:
                                        # If streaming fails, fall back to non-streaming
                                        logger.warning(f"Streaming failed, trying non-streaming: {stream_error}")
                                        # Reset file pointers
                                        for img_file in image_files:
                                            img_file.seek(0)
                                        if len(image_files) == 1:
                                            image_param = image_files[0]
                                        else:
                                            image_param = image_files
                                        
                                        # Non-streaming fallback
                                        logger.info(f"API CALL: images.edit | model=gpt-image-1 | size={size} | stream=False | num_images={len(image_files)}")
                                        response = self.client.images.edit(
                                            model="gpt-image-1",
                                            image=image_param,
                                            prompt=prompt,
                                            size=size,
                                            output_format="png",
                                            n=1,
                                        )
                                        logger.info(f"API RESPONSE: images.edit | status=success | has_data={hasattr(response, 'data') and len(response.data) > 0 if hasattr(response, 'data') else False}")
                                        # Handle non-streaming response
                                        if hasattr(response, 'data') and len(response.data) > 0:
                                            if hasattr(response.data[0], 'url') and response.data[0].url:
                                                import requests
                                                image_response = requests.get(response.data[0].url)
                                                with open(output_path, "wb") as f:
                                                    f.write(image_response.content)
                                                # Prompt will be saved as part of metadata in game_engine
                                                yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                                return
                                            elif hasattr(response.data[0], 'b64_json'):
                                                image_data = base64.b64decode(response.data[0].b64_json)
                                                with open(output_path, "wb") as f:
                                                    f.write(image_data)
                                                # Prompt will be saved as part of metadata in game_engine
                                                yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                                return
                                else:
                                    # Non-streaming mode
                                    logger.info(f"API CALL: images.edit | model=gpt-image-1 | size={size} | stream=False | num_images={len(image_files)}")
                                    response = self.client.images.edit(
                                        model="gpt-image-1",
                                        image=image_param,
                                        prompt=prompt,
                                        size=size,
                                        output_format="png",
                                        n=1,
                                    )
                                    logger.info(f"API RESPONSE: images.edit | status=success | has_data={hasattr(response, 'data') and len(response.data) > 0 if hasattr(response, 'data') else False}")
                                    # Handle non-streaming response
                                    if hasattr(response, 'data') and len(response.data) > 0:
                                        if hasattr(response.data[0], 'url') and response.data[0].url:
                                            import requests
                                            image_response = requests.get(response.data[0].url)
                                            with open(output_path, "wb") as f:
                                                f.write(image_response.content)
                                            # Prompt will be saved as part of metadata in game_engine
                                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                            return
                                        elif hasattr(response.data[0], 'b64_json'):
                                            image_data = base64.b64decode(response.data[0].b64_json)
                                            with open(output_path, "wb") as f:
                                                f.write(image_data)
                                            # Prompt will be saved as part of metadata in game_engine
                                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                            return
                            except Exception as e:
                                logger.error(f"Error in images.edit(): {e}", exc_info=True)
                                raise
                            finally:
                                # Close all opened image files
                                for img_file in image_files:
                                    try:
                                        img_file.close()
                                    except Exception:
                                        pass
                    except Exception as e:
                        logger.error(f"Error opening reference image files: {e}", exc_info=True)
                        raise
            else:
                # Generate without reference image - use images.generate()
                # Try GPT-image-1 first, fallback to DALL-E 3 if needed
                try:
                    if stream_partial_images:
                        # Use streaming with maximum partial images (3)
                        try:
                            logger.info(f"API CALL: images.generate | model=gpt-image-1 | size={size} | stream=True | partial_images=3")
                            stream = self.client.images.generate(
                                model="gpt-image-1",
                                prompt=prompt,
                                size=size,
                                output_format="png",
                                n=1,
                                partial_images=3,  # Maximum partial images
                                stream=True
                            )
                            logger.info(f"API RESPONSE: Streaming generator received")
                            # Handle streaming response according to API docs
                            for event in stream:
                                if hasattr(event, 'type'):
                                    if event.type == "image_generation.partial_image":
                                        # Partial image received
                                        if hasattr(event, 'b64_json') and event.b64_json:
                                            partial_id = str(uuid.uuid4())
                                            partial_path = os.path.join(output_dir, f"{partial_id}_partial.png")
                                            partial_data = base64.b64decode(event.b64_json)
                                            with open(partial_path, "wb") as f:
                                                f.write(partial_data)
                                            partial_url = f"/static/generated/{partial_id}_partial.png"
                                            yield {"type": "partial", "image_url": partial_url, "is_final": False}
                                    elif event.type == "image_generation.completed":
                                        # Final image received
                                        if hasattr(event, 'b64_json') and event.b64_json:
                                            image_data_bytes = base64.b64decode(event.b64_json)
                                            with open(output_path, "wb") as f:
                                                f.write(image_data_bytes)
                                            # Prompt will be saved as part of metadata in game_engine
                                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                            return
                                        elif hasattr(event, 'url') and event.url:
                                            import requests
                                            image_response = requests.get(event.url)
                                            with open(output_path, "wb") as f:
                                                f.write(image_response.content)
                                            # Prompt will be saved as part of metadata in game_engine
                                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                            return
                                # Fallback: check for data attribute (older SDK versions)
                                elif hasattr(event, 'data') and event.data and len(event.data) > 0:
                                    image_data = event.data[0]
                                    if hasattr(image_data, 'b64_json') and image_data.b64_json:
                                        # Check if it's final (has revised_prompt) or partial
                                        if hasattr(image_data, 'revised_prompt'):
                                            # Final image
                                            image_data_bytes = base64.b64decode(image_data.b64_json)
                                            with open(output_path, "wb") as f:
                                                f.write(image_data_bytes)
                                            # Prompt will be saved as part of metadata in game_engine
                                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                            return
                                        else:
                                            # Partial image
                                            partial_id = str(uuid.uuid4())
                                            partial_path = os.path.join(output_dir, f"{partial_id}_partial.png")
                                            partial_data = base64.b64decode(image_data.b64_json)
                                            with open(partial_path, "wb") as f:
                                                f.write(partial_data)
                                            partial_url = f"/static/generated/{partial_id}_partial.png"
                                            yield {"type": "partial", "image_url": partial_url, "is_final": False}
                        except (TypeError, AttributeError) as stream_error:
                            # If streaming doesn't work, fall back to non-streaming
                            logger.warning(f"Streaming not supported, using non-streaming mode: {stream_error}")
                            logger.info(f"API CALL: images.generate | model=gpt-image-1 | size={size} | stream=False")
                            response = self.client.images.generate(
                                model="gpt-image-1",
                                prompt=prompt,
                                size=size,
                                output_format="png",
                                n=1,
                            )
                            logger.info(f"API RESPONSE: images.generate | status=success | has_data={hasattr(response, 'data') and len(response.data) > 0 if hasattr(response, 'data') else False}")
                            # Handle the response
                            if hasattr(response, 'data') and len(response.data) > 0:
                                if hasattr(response.data[0], 'url') and response.data[0].url:
                                    import requests
                                    image_response = requests.get(response.data[0].url)
                                    with open(output_path, "wb") as f:
                                        f.write(image_response.content)
                                    # Prompt will be saved as part of metadata in game_engine
                                    yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                    return
                                elif hasattr(response.data[0], 'b64_json'):
                                    image_data = base64.b64decode(response.data[0].b64_json)
                                    with open(output_path, "wb") as f:
                                        f.write(image_data)
                                    # Prompt will be saved as part of metadata in game_engine
                                    yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                                    return
                    else:
                        # Non-streaming mode
                        logger.info(f"API CALL: images.generate | model=gpt-image-1 | size={size} | stream=False")
                        response = self.client.images.generate(
                            model="gpt-image-1",
                            prompt=prompt,
                            size=size,
                            output_format="png",
                            n=1,
                        )
                        logger.info(f"API RESPONSE: images.generate | status=success | has_data={hasattr(response, 'data') and len(response.data) > 0 if hasattr(response, 'data') else False}")
                except Exception as e:
                    logger.warning(f"GPT-image-1 generation failed: {e}. Falling back to DALL-E 3.", exc_info=True)
                    logger.info(f"API CALL: images.generate | model=dall-e-3 | size=1024x1024 | quality=standard")
                    response = self.client.images.generate(
                        model="dall-e-3",
                        prompt=prompt,
                        size="1024x1024",
                        quality="standard",
                        n=1,
                    )
                    logger.info(f"API RESPONSE: images.generate (dall-e-3) | status=success | has_data={hasattr(response, 'data') and len(response.data) > 0 if hasattr(response, 'data') else False}")
                
                # Handle response - GPT-image-1 returns standard format (non-streaming)
                if not stream_partial_images:
                    if hasattr(response, 'data') and len(response.data) > 0:
                        # Standard response format (URL or base64)
                        if hasattr(response.data[0], 'url') and response.data[0].url:
                            # Download from URL
                            import requests
                            image_url = response.data[0].url
                            image_response = requests.get(image_url)
                            with open(output_path, "wb") as f:
                                f.write(image_response.content)
                            # Prompt will be saved as part of metadata in game_engine
                            # Yield final image (even in non-streaming mode, we yield for consistency)
                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                            return
                        elif hasattr(response.data[0], 'b64_json'):
                            # Base64 encoded image
                            image_data = base64.b64decode(response.data[0].b64_json)
                            with open(output_path, "wb") as f:
                                f.write(image_data)
                            # Prompt will be saved as part of metadata in game_engine
                            # Yield final image (even in non-streaming mode, we yield for consistency)
                            yield {"type": "final", "image_url": f"/static/generated/{image_id}.png", "is_final": True}
                            return
                        else:
                            raise ValueError("Unexpected response format from GPT-image-1")
                    else:
                        raise ValueError("No image data in response from GPT-image-1")
        
        except Exception as e:
            logger.error(f"Error generating image with GPT-image-1: {e}", exc_info=True)
            raise


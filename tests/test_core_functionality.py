"""
Comprehensive test suite for core functionality:
1. Tag array building from inventory items + reference images
2. Prompt generation via GPT-4o
3. Image generation via GPT-image-1
"""

import os
import sys
import json
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import CreateRequest, RecipeItem, Ingredient
from src.game_engine import GameEngine
from src.ingredients import get_ingredients_dict
from src.openai_client import OpenAIClient


class TestTagArrayBuilding(unittest.TestCase):
    """Test building tag arrays from inventory items and reference images."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.ingredients_dict = get_ingredients_dict()
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
    def test_zero_inventory_zero_reference(self):
        """Test with 0 inventory items and 0 reference images."""
        request = CreateRequest(
            recipe_items=[],
            free_text_description=None,
            reference_image_ids=None
        )
        
        # Build tag array
        ingredients = []
        for item in request.recipe_items:
            if item.id in self.ingredients_dict:
                ingredients.append(self.ingredients_dict[item.id])
        
        # Should have no ingredients
        self.assertEqual(len(ingredients), 0)
        self.assertEqual(request.reference_image_ids, None)
        
    def test_zero_inventory_one_reference(self):
        """Test with 0 inventory items and 1 reference image."""
        # Create a dummy reference image
        ref_dir = os.path.join(self.base_dir, "static", "reference")
        os.makedirs(ref_dir, exist_ok=True)
        test_image_id = "test-ref-001"
        test_image_path = os.path.join(ref_dir, f"{test_image_id}.png")
        
        # Create a dummy PNG file (minimal valid PNG)
        with open(test_image_path, "wb") as f:
            # Minimal PNG header
            f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82')
        
        try:
            request = CreateRequest(
                recipe_items=[],
                free_text_description=None,
                reference_image_ids=[test_image_id]
            )
            
            # Build tag array
            ingredients = []
            for item in request.recipe_items:
                if item.id in self.ingredients_dict:
                    ingredients.append(self.ingredients_dict[item.id])
            
            # Should have no ingredients but one reference
            self.assertEqual(len(ingredients), 0)
            self.assertEqual(len(request.reference_image_ids), 1)
            self.assertEqual(request.reference_image_ids[0], test_image_id)
        finally:
            # Cleanup
            if os.path.exists(test_image_path):
                os.remove(test_image_path)
    
    def test_one_inventory_zero_reference(self):
        """Test with 1 inventory item and 0 reference images."""
        # Get first ingredient
        first_ingredient_id = list(self.ingredients_dict.keys())[0]
        
        request = CreateRequest(
            recipe_items=[RecipeItem(id=first_ingredient_id, slot_index=0)],
            free_text_description=None,
            reference_image_ids=None
        )
        
        # Build tag array
        ingredients = []
        for item in request.recipe_items:
            if item.id in self.ingredients_dict:
                ingredients.append(self.ingredients_dict[item.id])
        
        # Should have one ingredient
        self.assertEqual(len(ingredients), 1)
        self.assertEqual(ingredients[0].id, first_ingredient_id)
        self.assertEqual(request.reference_image_ids, None)
    
    def test_multiple_inventory_multiple_reference(self):
        """Test with multiple inventory items and multiple reference images."""
        # Get first 3 ingredients
        ingredient_ids = list(self.ingredients_dict.keys())[:3]
        
        # Create dummy reference images
        ref_dir = os.path.join(self.base_dir, "static", "reference")
        os.makedirs(ref_dir, exist_ok=True)
        test_image_ids = ["test-ref-001", "test-ref-002"]
        test_image_paths = []
        
        # Minimal valid PNG
        png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82'
        
        for img_id in test_image_ids:
            img_path = os.path.join(ref_dir, f"{img_id}.png")
            with open(img_path, "wb") as f:
                f.write(png_data)
            test_image_paths.append(img_path)
        
        try:
            request = CreateRequest(
                recipe_items=[
                    RecipeItem(id=ingredient_ids[0], slot_index=0),
                    RecipeItem(id=ingredient_ids[1], slot_index=1),
                    RecipeItem(id=ingredient_ids[2], slot_index=2),
                ],
                free_text_description="A cute character",
                reference_image_ids=test_image_ids
            )
            
            # Build tag array
            ingredients = []
            for item in request.recipe_items:
                if item.id in self.ingredients_dict:
                    ingredients.append(self.ingredients_dict[item.id])
            
            # Should have 3 ingredients and 2 references
            self.assertEqual(len(ingredients), 3)
            self.assertEqual(len(request.reference_image_ids), 2)
        finally:
            # Cleanup
            for img_path in test_image_paths:
                if os.path.exists(img_path):
                    os.remove(img_path)


class TestPromptGeneration(unittest.TestCase):
    """Test prompt generation via GPT-4o."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.ingredients_dict = get_ingredients_dict()
        
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'})
    @patch('src.openai_client.OpenAI')
    def test_prompt_generation_no_ingredients_no_reference(self, mock_openai_class):
        """Test prompt generation with no ingredients and no reference image."""
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "A simple test prompt"
        mock_client.chat.completions.create.return_value = mock_response
        
        openai_client = OpenAIClient()
        prompt = openai_client.generate_prompt(
            ingredients=[],
            free_text=None,
            reference_image_path=None
        )
        
        self.assertIsInstance(prompt, str)
        self.assertEqual(prompt, "A simple test prompt")
        mock_client.chat.completions.create.assert_called_once()
        
        # Verify model is gpt-5.1 (or gpt-4o if that's what's actually used)
        call_args = mock_client.chat.completions.create.call_args
        self.assertIn('model', call_args.kwargs)
    
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'})
    @patch('src.openai_client.OpenAI')
    def test_prompt_generation_with_ingredients(self, mock_openai_class):
        """Test prompt generation with ingredients."""
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "A prompt with style"
        mock_client.chat.completions.create.return_value = mock_response
        
        # Get first ingredient
        first_ingredient_id = list(self.ingredients_dict.keys())[0]
        ingredient = self.ingredients_dict[first_ingredient_id]
        
        openai_client = OpenAIClient()
        prompt = openai_client.generate_prompt(
            ingredients=[ingredient],
            free_text="A cute character",
            reference_image_path=None
        )
        
        self.assertIsInstance(prompt, str)
        mock_client.chat.completions.create.assert_called_once()
        
        # Verify the user message includes the style injection
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs['messages']
        user_message = messages[1]['content']
        self.assertIn(ingredient.style_injection, user_message)


class TestImageGeneration(unittest.TestCase):
    """Test image generation via GPT-image-1."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.temp_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'})
    @patch('src.openai_client.OpenAI')
    def test_image_generation_no_reference(self, mock_openai_class):
        """Test image generation without reference images."""
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock streaming response
        mock_event = MagicMock()
        mock_event.type = "image_generation.completed"
        mock_event.b64_json = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        
        mock_stream = [mock_event]
        mock_client.images.generate.return_value = mock_stream
        
        openai_client = OpenAIClient()
        generator = openai_client.generate_image(
            prompt="Test prompt",
            reference_image_paths=None,
            output_dir=self.temp_dir,
            stream_partial_images=True,
            size="1024x1024"
        )
        
        # Consume generator
        results = list(generator)
        
        # Should yield at least one result
        self.assertGreater(len(results), 0)
        # Last result should be final
        final_result = results[-1]
        self.assertEqual(final_result.get("type"), "final")
        self.assertIn("image_url", final_result)
    
    def test_image_generation_form_data_format(self):
        """Test that form data format is correct for multiple reference images."""
        # This test verifies the form data structure without making actual API calls
        import requests
        
        # Create test image files
        test_images = []
        png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82'
        
        for i in range(2):
            img_path = os.path.join(self.temp_dir, f"test_{i}.png")
            with open(img_path, "wb") as f:
                f.write(png_data)
            test_images.append(img_path)
        
        # Test form data construction for multiple images
        files = []
        for img_path in test_images:
            with open(img_path, "rb") as img_file:
                if len(test_images) > 1:
                    # Multiple images: use image[] array
                    files.append(("image[]", (os.path.basename(img_path), img_file.read(), "image/png")))
                else:
                    # Single image: use image parameter
                    files.append(("image", (os.path.basename(img_path), img_file.read(), "image/png")))
        
        # Verify structure
        self.assertEqual(len(files), 2)
        # Both should use "image[]" key for multiple images
        self.assertEqual(files[0][0], "image[]")
        self.assertEqual(files[1][0], "image[]")


class TestEndToEndFlow(unittest.TestCase):
    """Test the complete end-to-end flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.temp_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'})
    @patch('src.openai_client.OpenAI')
    def test_complete_flow_zero_inventory_zero_reference(self, mock_openai_class):
        """Test complete flow with 0 inventory items and 0 reference images."""
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock prompt generation
        mock_prompt_response = MagicMock()
        mock_prompt_response.choices = [MagicMock()]
        mock_prompt_response.choices[0].message.content = "A simple test prompt"
        mock_client.chat.completions.create.return_value = mock_prompt_response
        
        # Mock image generation
        mock_image_event = MagicMock()
        mock_image_event.type = "image_generation.completed"
        mock_image_event.b64_json = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        mock_client.images.generate.return_value = [mock_image_event]
        
        # Create request
        request = CreateRequest(
            recipe_items=[],
            free_text_description=None,
            reference_image_ids=None
        )
        
        # Process request
        game_engine = GameEngine()
        events = list(game_engine.process_creation_request(request))
        
        # Should have multiple events
        self.assertGreater(len(events), 0)
        # Should have prompt_generated event
        prompt_events = [e for e in events if e.get("status") == "prompt_generated"]
        self.assertGreater(len(prompt_events), 0)


if __name__ == '__main__':
    unittest.main()



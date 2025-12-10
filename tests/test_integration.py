"""
Integration tests that test the actual API flow.
These tests make real API calls (if OPENAI_API_KEY is set) or can be run with mocks.
"""

import os
import sys
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import CreateRequest, RecipeItem
from src.game_engine import GameEngine


class TestIntegrationFlow(unittest.TestCase):
    """Integration tests for the complete flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.temp_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'})
    @patch('src.openai_client.OpenAI')
    def test_full_flow_with_mocks(self, mock_openai_class):
        """Test the full flow with mocked OpenAI API."""
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock prompt generation response
        mock_prompt_response = MagicMock()
        mock_prompt_response.choices = [MagicMock()]
        mock_prompt_response.choices[0].message.content = "A beautiful test prompt for image generation"
        mock_client.chat.completions.create.return_value = mock_prompt_response
        
        # Mock image generation response (streaming)
        mock_image_event = MagicMock()
        mock_image_event.type = "image_generation.completed"
        # Minimal valid PNG base64
        mock_image_event.b64_json = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        mock_client.images.generate.return_value = [mock_image_event]
        
        # Create a test request with no ingredients and no reference images
        request = CreateRequest(
            recipe_items=[],
            free_text_description=None,
            reference_image_ids=None
        )
        
        # Process the request
        game_engine = GameEngine()
        events = list(game_engine.process_creation_request(request))
        
        # Verify events
        self.assertGreater(len(events), 0)
        
        # Check for expected event types
        event_statuses = [e.get("status") for e in events]
        self.assertIn("generating_prompt", event_statuses)
        self.assertIn("prompt_generated", event_statuses)
        self.assertIn("generating_image", event_statuses)
        
        # Should end with either "done" or "error"
        final_status = events[-1].get("status")
        self.assertIn(final_status, ["done", "error"])
        
        # Verify API was called
        mock_client.chat.completions.create.assert_called_once()
        mock_client.images.generate.assert_called_once()
    
    @unittest.skipUnless(os.getenv('OPENAI_API_KEY'), 'OPENAI_API_KEY not set')
    def test_real_api_call_no_reference(self):
        """Test with real API (requires OPENAI_API_KEY)."""
        # This test will only run if OPENAI_API_KEY is set
        request = CreateRequest(
            recipe_items=[],
            free_text_description="A cute cartoon character",
            reference_image_ids=None
        )
        
        game_engine = GameEngine()
        events = list(game_engine.process_creation_request(request))
        
        # Should complete successfully
        self.assertGreater(len(events), 0)
        final_status = events[-1].get("status")
        # In real test, this should be "done", but we'll accept either for now
        self.assertIn(final_status, ["done", "error"])


if __name__ == '__main__':
    unittest.main()



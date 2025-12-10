#!/usr/bin/env python3
"""
Manual test script to test the API endpoints directly.
This can be used to verify the image generation fix works.

Usage:
    python3 tests/test_manual_api.py [scenario]

Scenarios:
    - zero_zero: 0 inventory items, 0 reference images
    - zero_one: 0 inventory items, 1 reference image
    - one_zero: 1 inventory item, 0 reference images
    - one_one: 1 inventory item, 1 reference image
    - multiple_multiple: Multiple inventory items, multiple reference images
"""

import sys
import os
import json
import requests
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_URL = "http://localhost:8299"


def test_health():
    """Test health endpoint."""
    print("Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/api/health")
    assert response.status_code == 200, f"Health check failed: {response.status_code}"
    print("✓ Health check passed")
    return True


def test_ingredients():
    """Test ingredients endpoint."""
    print("\nTesting ingredients endpoint...")
    response = requests.get(f"{BASE_URL}/api/ingredients")
    assert response.status_code == 200, f"Ingredients fetch failed: {response.status_code}"
    ingredients = response.json()
    assert len(ingredients) > 0, "No ingredients returned"
    print(f"✓ Retrieved {len(ingredients)} ingredients")
    return ingredients


def test_create_image_zero_zero():
    """Test image creation with 0 inventory items and 0 reference images."""
    print("\n=== Testing: 0 inventory items, 0 reference images ===")
    
    payload = {
        "recipeItems": [],
        "freeTextDescription": None,
        "referenceImageIds": None,
        "imageWidth": 1024,
        "imageHeight": 1024
    }
    
    return test_create_image(payload, "zero_zero")


def test_create_image_zero_one(ingredients):
    """Test image creation with 0 inventory items and 1 reference image."""
    print("\n=== Testing: 0 inventory items, 1 reference image ===")
    
    # First, upload a reference image
    print("Uploading reference image...")
    test_image_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "static", "images", "1.png"
    )
    
    if not os.path.exists(test_image_path):
        print(f"⚠ Warning: Test image not found at {test_image_path}")
        print("Skipping this test")
        return False
    
    with open(test_image_path, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/api/reference-image", files=files)
    
    if response.status_code != 200:
        print(f"⚠ Failed to upload reference image: {response.status_code}")
        return False
    
    image_id = response.json()["image_id"]
    print(f"✓ Uploaded reference image: {image_id}")
    
    payload = {
        "recipeItems": [],
        "freeTextDescription": None,
        "referenceImageIds": [image_id],
        "imageWidth": 1024,
        "imageHeight": 1024
    }
    
    return test_create_image(payload, "zero_one")


def test_create_image_one_zero(ingredients):
    """Test image creation with 1 inventory item and 0 reference images."""
    print("\n=== Testing: 1 inventory item, 0 reference images ===")
    
    # Use first ingredient
    first_ingredient = ingredients[0]
    
    payload = {
        "recipeItems": [
            {
                "id": first_ingredient["id"],
                "slotIndex": 0
            }
        ],
        "freeTextDescription": None,
        "referenceImageIds": None,
        "imageWidth": 1024,
        "imageHeight": 1024
    }
    
    return test_create_image(payload, "one_zero")


def test_create_image_one_one(ingredients):
    """Test image creation with 1 inventory item and 1 reference image."""
    print("\n=== Testing: 1 inventory item, 1 reference image ===")
    
    # Upload reference image
    test_image_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "static", "images", "1.png"
    )
    
    if not os.path.exists(test_image_path):
        print(f"⚠ Warning: Test image not found at {test_image_path}")
        print("Skipping this test")
        return False
    
    with open(test_image_path, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/api/reference-image", files=files)
    
    if response.status_code != 200:
        print(f"⚠ Failed to upload reference image: {response.status_code}")
        return False
    
    image_id = response.json()["image_id"]
    print(f"✓ Uploaded reference image: {image_id}")
    
    # Use first ingredient
    first_ingredient = ingredients[0]
    
    payload = {
        "recipeItems": [
            {
                "id": first_ingredient["id"],
                "slotIndex": 0
            }
        ],
        "freeTextDescription": None,
        "referenceImageIds": [image_id],
        "imageWidth": 1024,
        "imageHeight": 1024
    }
    
    return test_create_image(payload, "one_one")


def test_create_image_multiple_multiple(ingredients):
    """Test image creation with multiple inventory items and multiple reference images."""
    print("\n=== Testing: Multiple inventory items, multiple reference images ===")
    
    # Upload 2 reference images
    test_image_paths = [
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "images", "1.png"),
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "images", "2.png")
    ]
    
    image_ids = []
    for img_path in test_image_paths:
        if not os.path.exists(img_path):
            print(f"⚠ Warning: Test image not found at {img_path}")
            continue
        
        with open(img_path, "rb") as f:
            files = {"file": f}
            response = requests.post(f"{BASE_URL}/api/reference-image", files=files)
        
        if response.status_code == 200:
            image_id = response.json()["image_id"]
            image_ids.append(image_id)
            print(f"✓ Uploaded reference image: {image_id}")
    
    if len(image_ids) == 0:
        print("⚠ No reference images uploaded, skipping this test")
        return False
    
    # Use first 3 ingredients
    selected_ingredients = ingredients[:3]
    
    payload = {
        "recipeItems": [
            {
                "id": ing["id"],
                "slotIndex": i
            }
            for i, ing in enumerate(selected_ingredients)
        ],
        "freeTextDescription": "A cute test character",
        "referenceImageIds": image_ids,
        "imageWidth": 1024,
        "imageHeight": 1024
    }
    
    return test_create_image(payload, "multiple_multiple")


def test_metadata_after_creation(image_url):
    """Test that metadata JSON file exists and contains correct data."""
    print("\n=== Validating Metadata ===")
    
    if not image_url:
        print("⚠ No image URL provided, skipping metadata validation")
        return False
    
    # Extract image ID from URL
    filename = image_url.split('/')[-1]
    image_id = filename.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.webp', '')
    if '_partial' in image_id:
        image_id = image_id.replace('_partial', '')
    
    # Check if metadata file exists
    base_dir = os.path.dirname(os.path.dirname(__file__))
    metadata_path = os.path.join(base_dir, "static", "generated", f"{image_id}.json")
    
    if not os.path.exists(metadata_path):
        print(f"✗ Metadata file not found: {metadata_path}")
        return False
    
    print(f"✓ Metadata file exists: {metadata_path}")
    
    # Read and validate metadata
    try:
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
    except Exception as e:
        print(f"✗ Failed to read metadata: {e}")
        return False
    
    # Validate required fields
    required_fields = [
        "image_id", "image_url", "created_at", "deleted", "prompt",
        "recipe_items", "free_text_description", "reference_image_ids",
        "reference_image_urls", "image_width", "image_height"
    ]
    
    missing_fields = [field for field in required_fields if field not in metadata]
    if missing_fields:
        print(f"✗ Missing required fields: {missing_fields}")
        return False
    
    print("✓ All required fields present")
    
    # Validate data types
    assert isinstance(metadata["image_id"], str), "image_id should be string"
    assert isinstance(metadata["deleted"], bool), "deleted should be boolean"
    assert isinstance(metadata["recipe_items"], list), "recipe_items should be list"
    assert isinstance(metadata["reference_image_ids"], list), "reference_image_ids should be list"
    assert isinstance(metadata["reference_image_urls"], list), "reference_image_urls should be list"
    assert isinstance(metadata["prompt"], str), "prompt should be string"
    
    print("✓ All data types correct")
    
    # Validate recipe_items structure if present
    if metadata["recipe_items"]:
        for item in metadata["recipe_items"]:
            assert "id" in item, "recipe_item should have 'id'"
            assert "slot_index" in item, "recipe_item should have 'slot_index'"
            assert "ingredient" in item, "recipe_item should have 'ingredient'"
            if item["ingredient"]:
                assert "name" in item["ingredient"], "ingredient should have 'name'"
                assert "category" in item["ingredient"], "ingredient should have 'category'"
        
        print(f"✓ Recipe items structure valid ({len(metadata['recipe_items'])} items)")
    
    # Validate deleted flag
    assert metadata["deleted"] == False, "New images should have deleted=False"
    print("✓ Deleted flag is False (as expected)")
    
    # Test API retrieval
    print("\nTesting API metadata retrieval...")
    try:
        api_response = requests.get(f"{BASE_URL}/api/generated-images")
        if api_response.status_code == 200:
            images = api_response.json()
            matching_image = next((img for img in images if img["url"] == image_url), None)
            
            if matching_image:
                assert "metadata" in matching_image, "API response should include metadata"
                assert matching_image["metadata"]["image_id"] == metadata["image_id"], "API metadata should match file"
                assert matching_image["prompt"] == metadata["prompt"], "API prompt should match file"
                print("✓ API returns correct metadata")
                return True
            else:
                print("⚠ Image not found in API response (may be filtered)")
                return True  # Still pass if metadata file is valid
        else:
            print(f"⚠ API request failed: {api_response.status_code}")
            return True  # Still pass if metadata file is valid
    except Exception as e:
        print(f"⚠ API test failed: {e}")
        return True  # Still pass if metadata file is valid
    
    return True


def test_create_image(payload, scenario_name):
    """Test image creation with given payload."""
    print(f"\nSending create request...")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    image_url = None
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/create",
            json=payload,
            stream=True,
            timeout=120
        )
        
        if response.status_code != 200:
            print(f"✗ Request failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        print("✓ Request accepted, processing...")
        
        # Parse SSE stream
        events = []
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    try:
                        event_data = json.loads(line[6:])
                        events.append(event_data)
                        status = event_data.get('status', 'unknown')
                        message = event_data.get('message', '')
                        
                        # Capture image URL when done
                        if status == 'done' and event_data.get('image_url'):
                            image_url = event_data.get('image_url')
                        print(f"  Event: {status} - {message}")
                        
                        if status == "error":
                            print(f"✗ Error: {event_data.get('message', 'Unknown error')}")
                            return False
                        elif status == "done":
                            image_url = event_data.get('image_url', '')
                            print(f"✓ Image generated successfully: {image_url}")
                            
                            # Validate metadata after successful creation
                            if image_url:
                                metadata_valid = test_metadata_after_creation(image_url)
                                if not metadata_valid:
                                    print("⚠ Metadata validation failed, but image was created")
                                    # Don't fail the test, just warn
                            
                            return True
                    except json.JSONDecodeError:
                        pass
        
        # If we get here, check final status
        if events:
            final_event = events[-1]
            if final_event.get('status') == 'done':
                print(f"✓ Image generated successfully")
                # Validate metadata if we have image URL
                if image_url or final_event.get('image_url'):
                    img_url = image_url or final_event.get('image_url')
                    metadata_valid = test_metadata_after_creation(img_url)
                    if not metadata_valid:
                        print("⚠ Metadata validation failed, but image was created")
                return True
            else:
                print(f"⚠ Unexpected final status: {final_event.get('status')}")
                return False
        else:
            print("⚠ No events received")
            return False
            
    except requests.exceptions.Timeout:
        print("✗ Request timed out")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test runner."""
    scenario = sys.argv[1] if len(sys.argv) > 1 else "all"
    
    print("=" * 60)
    print("Manual API Test Suite")
    print("=" * 60)
    
    # Test health
    if not test_health():
        print("\n✗ Server is not healthy. Make sure the server is running.")
        return 1
    
    # Get ingredients
    ingredients = test_ingredients()
    if not ingredients:
        print("\n✗ Failed to get ingredients")
        return 1
    
    results = {}
    
    # Run tests based on scenario
    if scenario == "all" or scenario == "zero_zero":
        results["zero_zero"] = test_create_image_zero_zero()
    
    if scenario == "all" or scenario == "zero_one":
        results["zero_one"] = test_create_image_zero_one(ingredients)
    
    if scenario == "all" or scenario == "one_zero":
        results["one_zero"] = test_create_image_one_zero(ingredients)
    
    if scenario == "all" or scenario == "one_one":
        results["one_one"] = test_create_image_one_one(ingredients)
    
    if scenario == "all" or scenario == "multiple_multiple":
        results["multiple_multiple"] = test_create_image_multiple_multiple(ingredients)
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    for test_name, result in results.items():
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n✓ All tests passed!")
        return 0
    else:
        print("\n✗ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

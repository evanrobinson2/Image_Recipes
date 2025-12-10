# Testing System for Image Recipes

This directory contains a comprehensive testing system for the core functionality of the Image Recipes application.

## Test Structure

### Unit Tests (`test_core_functionality.py`)

Tests the core components in isolation:

1. **TestTagArrayBuilding**: Tests building tag arrays from inventory items and reference images
   - `test_zero_inventory_zero_reference`: 0 items, 0 references
   - `test_zero_inventory_one_reference`: 0 items, 1 reference
   - `test_one_inventory_zero_reference`: 1 item, 0 references
   - `test_multiple_inventory_multiple_reference`: Multiple items, multiple references

2. **TestPromptGeneration**: Tests prompt generation via GPT-4o
   - `test_prompt_generation_no_ingredients_no_reference`: No inputs
   - `test_prompt_generation_with_ingredients`: With ingredients

3. **TestImageGeneration**: Tests image generation via GPT-image-1
   - `test_image_generation_no_reference`: Without reference images
   - `test_image_generation_form_data_format`: Verifies form data format

4. **TestEndToEndFlow**: Tests complete flow with mocks
   - `test_complete_flow_zero_inventory_zero_reference`: Full flow test

### Integration Tests (`test_integration.py`)

Tests the complete flow with mocked or real API calls:

- `test_full_flow_with_mocks`: Complete flow with mocked OpenAI API
- `test_real_api_call_no_reference`: Real API test (requires OPENAI_API_KEY)

### Metadata Tests (`test_metadata.py`)

Tests for JSON metadata storage and retrieval:

1. **TestMetadataStorage**: Tests metadata structure and saving
   - `test_metadata_structure_completeness`: Validates all required fields
   - `test_metadata_json_save_and_load`: Tests JSON save/load cycle
   - `test_metadata_with_empty_fields`: Tests optional fields handling
   - `test_metadata_deleted_flag`: Tests deleted flag functionality
   - `test_metadata_recipe_items_with_ingredient_details`: Tests ingredient data in metadata

2. **TestMetadataRetrieval**: Tests reading metadata from files
   - `test_read_metadata_from_json`: Tests reading JSON metadata
   - `test_read_metadata_filters_deleted`: Tests deleted image filtering
   - `test_metadata_backward_compatibility_with_txt`: Tests legacy .txt file support

3. **TestMetadataAPI**: Tests API metadata responses
   - `test_api_response_includes_metadata`: Validates API response structure
   - `test_api_filters_deleted_images`: Tests API filtering

4. **TestMetadataIntegration**: Integration tests with mocked components
   - `test_metadata_saved_during_image_generation`: Tests metadata saving in flow

### Manual API Tests (`test_manual_api.py`)

Script to test the actual running server with various scenarios:

- `zero_zero`: 0 inventory items, 0 reference images
- `zero_one`: 0 inventory items, 1 reference image
- `one_zero`: 1 inventory item, 0 reference images
- `one_one`: 1 inventory item, 1 reference image
- `multiple_multiple`: Multiple inventory items, multiple reference images

**Note**: Manual API tests now include automatic metadata validation after image creation.

## Running Tests

### Run All Unit Tests

```bash
# Using pytest (recommended)
python3 -m pytest tests/ -v

# Using unittest
python3 tests/run_tests.py
```

### Run Specific Test File

```bash
python3 -m pytest tests/test_core_functionality.py -v
python3 -m pytest tests/test_integration.py -v
```

### Run Manual API Tests

```bash
# Test all scenarios (requires server to be running)
python3 tests/test_manual_api.py all

# Test specific scenario
python3 tests/test_manual_api.py zero_zero
python3 tests/test_manual_api.py multiple_multiple
```

## Core Functionality Tested

The testing system verifies the complete flow:

1. **Tag Array Building**
   - 0 or more inventory items → ingredient objects
   - 0 or more reference images → image paths
   - Combined into tag array structure

2. **Prompt Generation**
   - Tag array → GPT-4o API call
   - Generates image generation prompt
   - Handles various input combinations

3. **Image Generation**
   - Generated prompt + reference images → GPT-image-1 API call
   - Supports 0-16 reference images
   - Handles streaming with partial images
   - Saves generated image and prompt

## Fixed Issues

### Image Generation API Fix

**Problem**: 400 Bad Request when calling `/v1/images/edits` with multiple reference images.

**Root Cause**: Incorrect form data format. The `requests` library requires files to be passed as tuples with `(field_name, (filename, file_object, content_type))` format for proper multipart/form-data encoding.

**Solution**: Updated all file upload code to use the correct tuple format:
- Single image: `("image", (filename, file_object, content_type))`
- Multiple images: `("image[]", (filename, file_object, content_type))` for each image

**Files Modified**:
- `src/openai_client.py`: Fixed form data format in multiple locations (streaming and non-streaming modes)

## Test Coverage

The test suite covers:

- ✅ 0 inventory items + 0 reference images
- ✅ 0 inventory items + 1 reference image
- ✅ 1 inventory item + 0 reference images
- ✅ 1 inventory item + 1 reference image
- ✅ Multiple inventory items + multiple reference images
- ✅ Prompt generation with various inputs
- ✅ Image generation with and without references
- ✅ Form data format validation
- ✅ End-to-end flow with mocks
- ✅ Real API integration (optional, requires API key)
- ✅ **JSON metadata structure and completeness**
- ✅ **Metadata save/load cycle**
- ✅ **Metadata API response format**
- ✅ **Deleted flag functionality**
- ✅ **Backward compatibility with .txt files**
- ✅ **Metadata validation after image creation**

## Continuous Testing

To ensure new features don't break existing functionality:

1. Run tests before committing:
   ```bash
   python3 -m pytest tests/ -v
   ```

2. Run manual API tests after server changes:
   ```bash
   python3 tests/test_manual_api.py all
   ```

3. Add new tests when adding features:
   - Add unit tests for new components
   - Add integration tests for new flows
   - Update manual test script for new scenarios

## Dependencies

Tests require:
- `pytest` (optional, for better test output)
- `unittest` (built-in)
- `requests` (for manual API tests)
- Mocked OpenAI client (for unit tests)
- Real OpenAI API key (for integration tests, optional)

## Notes

- Unit tests use mocks and don't require API keys
- Integration tests can run with or without real API keys
- Manual API tests require the server to be running on `http://localhost:8299`
- All tests are designed to be runnable via AI assistant for textual inspection

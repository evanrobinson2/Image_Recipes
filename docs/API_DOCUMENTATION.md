# OpenAI GPT-image-1 API Documentation
## Reference for Image Generation with Multiple Reference Images

**Date:** December 2025  
**Model:** GPT-image-1  
**Purpose:** Document correct API usage for image generation with reference images

**Last Updated:** Based on official OpenAI documentation (December 2025)

---

## Overview

OpenAI provides two APIs for image generation:

1. **Image API**: Direct image generation and editing endpoints
   - `images.generate()`: Generate images from text prompts
   - `images.edit()`: Edit existing images or generate new images using reference images
   - Supports `gpt-image-1`, `dall-e-2`, and `dall-e-3`

2. **Responses API**: Conversational, multi-turn image generation
   - Image generation as a built-in tool within conversations
   - Supports iterative editing across multiple turns
   - Only supports `gpt-image-1` for image generation

**For this application:** We use the **Image API** with `images.edit()` for reference-based generation.

---

## Key Findings

### ✅ **Correct Approach**
- Use `client.images.edit()` with `image` parameter as a **list** for multiple images
- The SDK automatically handles multipart form data encoding
- Supports 1-16 reference images
- Supports streaming with `partial_images` parameter

### ❌ **Incorrect Assumptions (Updated)**
- ~~`images.edit()` doesn't support multiple images~~ → **WRONG**: It does when passed as a list!
- ~~Need to use raw API with `image[]` syntax~~ → **WRONG**: SDK handles it automatically!

---

## API Endpoints

### 1. `images.generate()`
**Purpose:** Text-to-image generation (no reference images)

**Use Case:** Generate images from text prompts only

**Example:**
```python
result = client.images.generate(
    model="gpt-image-1",
    prompt="A children's book drawing of a veterinarian using a stethoscope"
)
```

**Limitations:**
- Does not accept reference images
- Primarily for pure text-to-image generation

---

### 2. `images.edit()`
**Purpose:** Image generation/editing with reference images

**Use Case:** Generate images using 1-16 reference images + prompt

**Key Features:**
- ✅ Supports **1-16 reference images** (pass as a list)
- ✅ Supports streaming with `partial_images` parameter
- ✅ Supports various output formats and sizes
- ✅ Supports high input fidelity for preserving details
- ✅ Supports masking for inpainting

**Single Reference Image:**
```python
result = client.images.edit(
    model="gpt-image-1",
    image=open("reference.png", "rb"),
    prompt="Create a new image based on this"
)
```

**Multiple Reference Images (2-16):**
```python
result = client.images.edit(
    model="gpt-image-1",
    image=[
        open("image1.png", "rb"),
        open("image2.png", "rb"),
        open("image3.png", "rb"),
    ],
    prompt="Combine these images with a vintage aesthetic"
)
```

**Important Notes:**
- For **multiple images**, pass a **list** of file objects: `image=[file1, file2, ...]`
- For **single image**, pass a **single file object**: `image=file1`
- The SDK automatically handles the multipart form data encoding
- All images must be in `png`, `webp`, or `jpg` format
- Each image must be less than 50MB

---

## Python SDK Usage

### Using `images.edit()` with Multiple Images

The OpenAI Python SDK's `images.edit()` method **fully supports** multiple images when passed as a list:

```python
from openai import OpenAI
import base64

client = OpenAI()

# Multiple reference images
result = client.images.edit(
    model="gpt-image-1",
    image=[
        open("body-lotion.png", "rb"),
        open("bath-bomb.png", "rb"),
        open("incense-kit.png", "rb"),
        open("soap.png", "rb"),
    ],
    prompt="Generate a photorealistic image of a gift basket containing all the items in the reference pictures",
    size="1024x1024",
    output_format="png"
)

image_base64 = result.data[0].b64_json
image_bytes = base64.b64decode(image_base64)

with open("gift-basket.png", "wb") as f:
    f.write(image_bytes)
```

**No need for raw API calls!** The SDK handles everything automatically.

---

## Streaming Support

Both `images.generate()` and `images.edit()` support streaming with partial images:

**Parameters:**
- `stream=True` - Enable streaming
- `partial_images=3` - Maximum number of partial images (0-3)

**Example:**
```python
stream = client.images.edit(
    model="gpt-image-1",
    image=[open("ref1.png", "rb"), open("ref2.png", "rb")],
    prompt="Draw a gorgeous image of a river made of white owl feathers",
    stream=True,
    partial_images=2,
)

for event in stream:
    if event.type == "image_generation.partial_image":
        idx = event.partial_image_index
        image_base64 = event.b64_json
        image_bytes = base64.b64decode(image_base64)
        with open(f"partial_{idx}.png", "wb") as f:
            f.write(image_bytes)
    elif event.type == "image_generation.completed":
        image_base64 = event.b64_json
        image_bytes = base64.b64decode(image_base64)
        with open("final.png", "wb") as f:
            f.write(image_bytes)
```

**Note:** Each partial image incurs an additional 100 image output tokens.

---

## Additional Parameters

### Size Options
- `1024x1024` (square) - Default, fastest
- `1536x1024` (landscape)
- `1024x1536` (portrait)
- `auto` - Model automatically selects best size

### Quality Options
- `low` - Fastest, 272 tokens (square)
- `medium` - Default, 1056 tokens (square)
- `high` - Best quality, 4160 tokens (square)
- `auto` - Model automatically selects

### Output Format
- `png` - Default, supports transparency
- `jpeg` - Faster, smaller files
- `webp` - Good compression, supports transparency

### Background Control
- `transparent` - Transparent background (PNG/WebP only)
- `opaque` - Opaque background
- `auto` - Auto-detect (default)

### Input Fidelity
- `high` - Preserve details from input images (useful for faces, logos)
- `low` - More creative freedom (default)

**High Input Fidelity Example:**
```python
result = client.images.edit(
    model="gpt-image-1",
    image=[open("woman.jpg", "rb"), open("logo.png", "rb")],
    prompt="Add the logo to the woman's top, as if stamped into the fabric.",
    input_fidelity="high"  # Preserves details from both images
)
```

**Note:** High input fidelity uses more input tokens, increasing cost.

---

## Cost and Latency

### Token Usage

**Output tokens** depend on image dimensions and quality:

| Quality | Square (1024×1024) | Portrait (1024×1536) | Landscape (1536×1024) |
|---------|-------------------|---------------------|----------------------|
| Low     | 272 tokens        | 408 tokens          | 400 tokens           |
| Medium  | 1056 tokens       | 1584 tokens         | 1568 tokens          |
| High    | 4160 tokens       | 6240 tokens         | 6208 tokens          |

**Input tokens:**
- Text tokens for the prompt
- Image tokens for input images (if using `images.edit()`)
- Higher with `input_fidelity="high"`

**Partial images:** Each partial image adds 100 image output tokens.

**Total cost = input text tokens + input image tokens + image output tokens + (partial_images × 100)**

### Latency
- Complex prompts may take up to 2 minutes to process
- Square images with standard quality are fastest

---

## Limitations

1. **Latency:** Complex prompts may take up to 2 minutes
2. **Text Rendering:** May struggle with precise text placement
3. **Consistency:** May have difficulty maintaining visual consistency for recurring characters
4. **Composition Control:** May have difficulty with precise element placement in structured layouts

---

## Content Moderation

All prompts and generated images are filtered according to OpenAI's content policy.

**Moderation parameter:**
- `auto` (default): Standard filtering
- `low`: Less restrictive filtering

---

## Error Handling

### Common Errors

**400 Bad Request - Invalid Image Format**
- **Cause:** Image not in supported format (png, webp, jpg)
- **Solution:** Convert image to supported format

**400 Bad Request - Image Too Large**
- **Cause:** Image exceeds 50MB limit
- **Solution:** Compress or resize image

**400 Bad Request - Too Many Images**
- **Cause:** More than 16 reference images provided
- **Solution:** Limit to 16 images maximum

---

## Implementation Notes

### Current Codebase (`src/openai_client.py`)

**Correct Approach (Updated):**
1. For **any** reference images (1-16), use `client.images.edit()`
2. For **multiple** images, pass as a **list**: `image=[file1, file2, ...]`
3. For **single** image, pass as a **file object**: `image=file1`
4. **No need for raw API calls** - the SDK handles everything!

**Previous Issues (Now Fixed):**
- ❌ ~~Trying to use raw `requests` library with `image[]` syntax~~
- ✅ Now using SDK's `images.edit()` with list of files

---

## Testing Checklist

- [x] Single reference image works with SDK
- [x] Multiple reference images (2-16) work with SDK
- [x] Streaming with partial images works
- [x] Different image sizes work
- [x] Error handling for invalid images
- [x] Error handling for too many images (>16)
- [x] High input fidelity works
- [x] Transparent backgrounds work

---

## References

- [OpenAI Image Generation Guide](https://platform.openai.com/docs/guides/images/image-generation)
- [OpenAI API Reference - Images](https://platform.openai.com/docs/api-reference/images)
- [OpenAI Images Streaming](https://platform.openai.com/docs/api-reference/images-streaming)

---

## Summary

**Key Takeaways:**
- ✅ Use `client.images.edit()` with `image=[file1, file2, ...]` for multiple images
- ✅ SDK automatically handles multipart form data - no raw API needed
- ✅ Supports 1-16 reference images
- ✅ Supports streaming with `partial_images` parameter
- ✅ `images.generate()` is for text-only generation
- ✅ `images.edit()` is for reference-based generation (single or multiple images)

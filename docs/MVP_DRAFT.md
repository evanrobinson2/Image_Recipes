# Style Crafter MVP Specification

## 1. Concept Overview

A web app where a child mixes visual "ingredients" to craft a unique art style that generates an image. The app presents a tray of ingredient tiles and a drag-and-drop recipe grid. When the user clicks **Create**, the system:

1. Generates a unified **image prompt** from selected ingredients and optional text.
2. Generates the **final image** via an image model.
3. Streams status updates via SSE.

The interface is themed as a "5-year-old pink pony paradise." The system also supports uploading a reference image for character consistency.

The app must advertise itself on the local network via **Bonjour/mDNS** using the hostname:

```
abbiesworld.local
```

---

## 2. User Flow

1. User sees:

   * Ingredient tray (scrollable grid of tiles)
   * Recipe grid (3×3 slots)
   * Text box ("Tell me about your picture")
   * Reference image uploader
   * Create button
2. User drags items from tray → recipe grid.
3. User optionally adds text or reference image.
4. User clicks **Create**:

   * Stage 1: Prompt generation
   * Stage 2: Image generation
   * SSE provides progressive updates
5. Final image displays in a preview card.

---

## 3. Aesthetic & UI Design

### 3.1 Aesthetic Themes

* Pastel pink, lavender, sky blue, mint, soft yellow
* Rounded shapes, sticker-like UI elements
* Large playful fonts
* Rainbow + cloud motifs in low-opacity background
* Bouncy hover animations, gentle wiggle when dropping ingredients

### 3.2 UI Wireframe

```
 -------------------------------------------------------------
|  Header: "Style Kitchen" [pony logo]                        |
 -------------------------------------------------------------
| Left: Ingredient Tray            | Right: Current Recipe    |
|----------------------------------|--------------------------|
| [Search]                         | [3x3 Recipe Grid]        |
| [Tile: Rainbow Pastels]          | [Text Area]              |
| [Tile: Glitter Stars]            | [Reference Image Upload] |
| [Tile: Pony Meadow]              | [Create Button]          |
| ...                              | [Status Updates]         |
|                                  | [Final Image Preview]    |
 -------------------------------------------------------------
```

---

## 4. Ingredient Definitions

Below is the starter ingredient set. Each ingredient contributes a `style_injection` string.

### Ingredient Table

| id                    | name                   | category        | style_injection                                                        |
| --------------------- | ---------------------- | --------------- | ---------------------------------------------------------------------- |
| color_rainbow_pastel  | Rainbow Pastel Colors  | color_palette   | soft pastel rainbow colors with gentle gradients and no harsh contrast |
| color_candy_neon      | Candy Neon             | color_palette   | bright candy-colored neon accents with playful highlights              |
| color_soft_pink       | Pink Pony Dream        | color_palette   | dominant soft pink and lavender palette, very friendly and cozy        |
| line_cartoon_thick    | Thick Cartoon Outlines | line_style      | clean thick cartoon outlines, simple shapes, no tiny details           |
| line_sketchy_crayon   | Crayon Sketch          | line_style      | slightly sketchy crayon-like strokes, childlike and hand-drawn         |
| line_smooth_anime     | Smooth Anime Lines     | line_style      | smooth anime-style lineart with soft edges                             |
| mood_silly_chaotic    | Super Silly & Zany     | mood_tone       | super playful and zany mood, lots of funny small background details    |
| mood_cozy_safe        | Cozy & Safe            | mood_tone       | cozy, safe, gentle atmosphere, no scary elements                       |
| mood_magical_fairy    | Fairy Magic            | mood_tone       | sparkly fairy-tale feeling with magical twinkles and tiny glows        |
| world_cloud_city      | Floating Cloud City    | world_setting   | a cute floating city made of clouds and rainbows                       |
| world_pony_meadow     | Pony Meadow            | world_setting   | a grassy meadow with cute ponies, flowers, and butterflies             |
| world_candy_kingdom   | Candy Kingdom          | world_setting   | a candy kingdom with lollipop trees and gumdrop hills                  |
| cam_topdown_soft      | Soft Top-Down          | camera_style    | soft top-down view, like looking down into a toy diorama               |
| cam_3q_isometric      | Toy Isometric          | camera_style    | 3/4 isometric view, like a toy playset                                 |
| detail_low_simplified | Simple Shapes          | detail_level    | very simple shapes so a 5-year-old can understand everything easily    |
| detail_medium_story   | Storybook Details      | detail_level    | storybook-level detail with fun background surprises                   |
| safety_kid_friendly   | Kid Friendly           | safety          | absolutely no violence, no fear, fully safe for a 5-year-old           |
| char_chibi_proport    | Chibi Proportions      | character_style | chibi characters with big heads and tiny bodies                        |
| fx_glitter_stars      | Glitter & Stars        | fx              | sparkly glitter with floating hearts and stars                         |
| fx_soft_glow          | Soft Glow              | fx              | soft glowing light around the main character                           |

### JSON Format (stored at `src/ingredients.json`)

```json
[
  {
    "id": "color_rainbow_pastel",
    "name": "Rainbow Pastel Colors",
    "category": "color_palette",
    "style_injection": "soft pastel rainbow colors with gentle gradients and no harsh contrast"
  },
  ...
]
```

---

## 5. Data Model

### 5.1 Frontend → Backend

```json
{
  "recipeItems": [
    { "id": "color_rainbow_pastel", "slotIndex": 0 }
  ],
  "freeTextDescription": "Abby running with her pony.",
  "referenceImageId": "ref_001"
}
```

### 5.2 Prompt Generation Response

```json
{
  "image_prompt": "A cute chibi girl...",
  "debug": { "combined_style_text": "..." }
}
```

### 5.3 Final SSE Event

```json
{
  "status": "done",
  "image_url": "/static/generated/abc123.png",
  "prompt_used": "A cute chibi girl..."
}
```

---

## 6. Backend Architecture

### 6.1 Directory Structure

```
.
├── .env
├── .ai_workflow.md
├── start.sh
├── requirements.txt
├── src
│   ├── server.py
│   ├── mdns.py
│   ├── game_engine.py
│   ├── ingredients.py
│   ├── models.py
│   └── openai_client.py
└── static
    ├── css/
    ├── js/
    └── generated/
```

### 6.2 Endpoints

* `GET /api/health`
* `GET /api/ingredients`
* `POST /api/reference-image`
* `POST /api/create` (streams SSE)

### 6.3 AI Stage 1: Prompt Generation

Use a text model (e.g. `gpt-4.1`).

**System Prompt**:

> You are a kid-friendly style composer for a children’s video game. Combine ingredient style injections and user description into one clean image prompt. Must be kid-safe, cute, non-violent. Reference image (if present) should inform character description. Output only the final prompt.

### 6.4 AI Stage 2: Image Generation

Call `gpt-image-1` with:

* Generated prompt
* Optional reference image
* Save output to `static/generated/<uuid>.png`

---

## 7. Frontend Requirements

* Pure HTML/CSS/JS (or minimal framework)
* Ingredient tray: draggable tiles
* Recipe grid: droppable slots
* SSE connection for status
* Disable Create button during generation
* Display final image in preview card

---

## 8. Bonjour / mDNS Requirement

The server **must** advertise itself locally as:

```
abbiesworld.local
```

### Technical Details:

* Use Python `zeroconf` library
* Register service:

  * Service type: `_http._tcp.`
  * Name: `abbiesworld`
  * Hostname: `abbiesworld.local`
  * Port: `8000`

### Example `mdns.py` snippet

```python
from zeroconf import ServiceInfo, Zeroconf
import socket

def register_service(port=8000):
    hostname = "abbiesworld.local."
    service_name = "abbiesworld._http._tcp.local."
    ip = socket.inet_aton(socket.gethostbyname(socket.gethostname()))

    info = ServiceInfo(
        type_="_http._tcp.local.",
        name=service_name,
        addresses=[ip],
        port=port,
        properties={"path": "/"},
        server=hostname,
    )

    zeroconf = Zeroconf()
    zeroconf.register_service(info)
    return zeroconf
```

Server should unregister on shutdown.

---

## 9. `.ai_workflow.md` (Must Exist in Repo)

```
# AI Assistant Workflow Instructions

**IMPORTANT: Check this file before completing any task.**

## Server Management

1. **Always use `start.sh` to control server operations**
   - Never manually run Python scripts directly for server management
   - Use `./start.sh` to start/restart the server
   - The script handles port conflicts, dependencies, and proper initialization

2. **Automatic Server Restart**
   - When making changes to backend Python files (especially `src/server.py`, `src/game_engine.py`, or any system files), **automatically restart the server**
   - Steps:
     1. Kill existing processes: `lsof -ti:8000 | xargs kill -9 2>/dev/null`
     2. Restart using: `./start.sh`
     3. Verify server is running: `curl http://localhost:8000/api/health`
   - Don't wait for the user to ask - if the change requires a restart, do it automatically

## File Locations

- Server startup script: `./start.sh`
- Main server code: `src/server.py`
- Game engine: `src/game_engine.py`
- Frontend: `index.html`

## Testing Changes

- After restarting the server, verify it's healthy before marking the task complete
- If the server fails to start, investigate and fix the issue before completing
```

---

This is the full specification for the Style Crafter MVP. Cursor can now generate backend, frontend, and Bonjour broadcasting directly from this document.

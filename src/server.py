"""Main Flask server for Style Crafter."""

import os
import json
import logging
import time
import uuid
from flask import Flask, request, jsonify, send_from_directory, Response, g, copy_current_request_context
from flask_cors import CORS
from werkzeug.exceptions import NotFound
from .ingredients import load_ingredients
from .models import CreateRequest, RecipeItem
from .game_engine import GameEngine
from .mdns import register_service, unregister_service
from .utils.image_io import save_reference_image
from .utils.sse import send_sse_event
from .utils.logging_config import setup_logging, get_logger
from .utils.config import get_game_prompt, set_game_prompt

# Setup logging
log_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "app.log")
setup_logging(log_file=log_file)
logger = get_logger(__name__)

# Get base directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")
CORS(app)

# Initialize game engine
game_engine = GameEngine()
logger.info("Game engine initialized")

# Store mDNS service reference
zeroconf_service = None


@app.before_request
def before_request():
    """Log request details before processing."""
    g.request_id = str(uuid.uuid4())[:8]
    g.start_time = time.time()
    logger.info(
        f"[{g.request_id}] {request.method} {request.path} | "
        f"IP: {request.remote_addr} | "
        f"User-Agent: {request.headers.get('User-Agent', 'Unknown')[:50]}"
    )


@app.after_request
def after_request(response):
    """Log response details after processing."""
    request_id = getattr(g, 'request_id', 'unknown')
    if hasattr(g, 'start_time') and isinstance(g.start_time, (int, float)):
        duration = (time.time() - g.start_time) * 1000
        logger.info(
            f"[{request_id}] {request.method} {request.path} | "
            f"Status: {response.status_code} | "
            f"Duration: {duration:.2f}ms"
        )
    else:
        logger.debug(
            f"[{request_id}] {request.method} {request.path} | "
            f"Status: {response.status_code}"
        )
    return response


@app.errorhandler(NotFound)
def handle_not_found(e):
    """Handle 404 Not Found errors."""
    request_id = getattr(g, 'request_id', 'unknown')
    path = getattr(request, 'path', 'unknown')
    logger.debug(f"[{request_id}] 404 Not Found: {path}")
    return jsonify({"error": "Not found", "request_id": request_id}), 404


@app.errorhandler(Exception)
def handle_exception(e):
    """Log unhandled exceptions."""
    request_id = getattr(g, 'request_id', 'unknown')
    path = getattr(request, 'path', 'unknown')
    logger.error(
        f"[{request_id}] Unhandled exception: {type(e).__name__} | "
        f"Path: {path} | "
        f"Error: {str(e)}",
        exc_info=True
    )
    return jsonify({"error": "Internal server error", "request_id": request_id}), 500


@app.route("/")
def index():
    """Serve the main HTML page or test page if accessed directly."""
    # Check if this is a browser request (has Accept: text/html)
    if request.headers.get("Accept", "").startswith("text/html"):
        # Return a simple test page to verify server is working
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Abbie's World Server</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    max-width: 800px;
                    margin: 50px auto;
                    padding: 20px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                }}
                .container {{
                    background: rgba(255, 255, 255, 0.1);
                    padding: 30px;
                    border-radius: 10px;
                    backdrop-filter: blur(10px);
                }}
                h1 {{ color: #fff; }}
                .status {{ 
                    background: rgba(76, 175, 80, 0.3);
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .endpoint {{
                    background: rgba(0, 0, 0, 0.2);
                    padding: 10px;
                    margin: 10px 0;
                    border-radius: 5px;
                    font-family: monospace;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎨 Abbie's World Server</h1>
                <div class="status">
                    <h2>✅ Server is Running!</h2>
                    <p><strong>Status:</strong> Healthy</p>
                    <p><strong>Service:</strong> style-crafter</p>
                    <p><strong>Port:</strong> {request.environ.get('SERVER_PORT', '80')}</p>
                    <p><strong>Host:</strong> {request.host}</p>
                </div>
                
                <h2>Available Endpoints:</h2>
                <div class="endpoint">GET /api/health</div>
                <div class="endpoint">GET /api/ingredients</div>
                <div class="endpoint">GET /api/generated-images</div>
                <div class="endpoint">POST /api/create</div>
                <div class="endpoint">GET /static/inventory/{'{category}'}/{'{filename}'}</div>
                <div class="endpoint">GET /static/background.png</div>
                
                <p style="margin-top: 30px; font-size: 0.9em; opacity: 0.8;">
                    This server is accessible via mDNS as: <strong>abbiesworld.local</strong> (port 80)
                </p>
            </div>
        </body>
        </html>
        """, 200, {"Content-Type": "text/html; charset=utf-8"}
    else:
        # API clients - serve the HTML frontend
        logger.debug(f"[{g.request_id}] Serving index.html")
        return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/static/css/<path:filename>")
def serve_css(filename):
    """Serve CSS files."""
    return send_from_directory(os.path.join(FRONTEND_DIR, "css"), filename)


@app.route("/static/js/<path:filename>")
def serve_js(filename):
    """Serve JavaScript files."""
    return send_from_directory(os.path.join(FRONTEND_DIR, "js"), filename)


@app.route("/static/generated/<path:filename>")
def serve_generated_image(filename):
    """Serve generated images."""
    return send_from_directory(os.path.join(STATIC_DIR, "generated"), filename)


@app.route("/static/inventory/<category>/<path:filename>")
def serve_inventory_image(category, filename):
    """Serve ingredient inventory images (friends, outfits, places)."""
    # Validate category to prevent directory traversal
    if category not in ["friends", "outfits", "places"]:
        logger.warning(f"[{g.request_id}] Invalid inventory category: {category}")
        return jsonify({"error": "Invalid category"}), 400
    
    inventory_dir = os.path.join(STATIC_DIR, category)
    return send_from_directory(inventory_dir, filename)


@app.route("/static/background.png")
def serve_background():
    """Serve background image."""
    # Try static/images/background.png first, then fallback to static/background.png
    background_paths = [
        os.path.join(STATIC_DIR, "images", "background.png"),
        os.path.join(STATIC_DIR, "background.png")
    ]
    
    for path in background_paths:
        if os.path.exists(path):
            return send_from_directory(os.path.dirname(path), os.path.basename(path))
    
    logger.warning(f"[{g.request_id}] Background image not found")
    return jsonify({"error": "Background image not found"}), 404


@app.route("/api/health")
def health():
    """Health check endpoint."""
    logger.debug(f"[{g.request_id}] Health check")
    return jsonify({"status": "healthy", "service": "style-crafter"})


@app.route("/api/ingredients")
def get_ingredients():
    """Get all available ingredients."""
    try:
        from .ingredients import get_ingredient_image_url
        ingredients = load_ingredients()
        
        # Get base URL for image URLs
        base_url = request.host_url.rstrip('/')
        if request.scheme == 'http' and 'localhost' not in base_url:
            # For mDNS or IP access, use the request URL
            base_url = f"{request.scheme}://{request.host}"
        
        logger.info(f"[{g.request_id}] Returning {len(ingredients)} ingredients")
        return jsonify([{
            "id": ing.id,
            "name": ing.name,
            "category": ing.category,
            "style_injection": ing.style_injection,
            "image_url": get_ingredient_image_url(ing.id, ing.category, base_url)
        } for ing in ingredients])
    except Exception as e:
        logger.error(f"[{g.request_id}] Error loading ingredients: {e}", exc_info=True)
        return jsonify({"error": "Failed to load ingredients"}), 500


@app.route("/api/game-prompt", methods=["GET", "PUT"])
def game_prompt():
    """Get or update the game prompt (system prompt used for GPT)."""
    try:
        if request.method == "GET":
            logger.debug(f"[{g.request_id}] Fetching game prompt")
            prompt = get_game_prompt()
            return jsonify({"prompt": prompt})
        elif request.method == "PUT":
            data = request.get_json()
            if not data or "prompt" not in data:
                return jsonify({"error": "Prompt is required"}), 400
            
            new_prompt = data["prompt"].strip()
            if not new_prompt:
                return jsonify({"error": "Prompt cannot be empty"}), 400
            
            logger.info(f"[{g.request_id}] Updating game prompt")
            if set_game_prompt(new_prompt):
                return jsonify({"prompt": new_prompt, "message": "Prompt updated successfully"})
            else:
                return jsonify({"error": "Failed to save prompt"}), 500
    except Exception as e:
        logger.error(f"[{g.request_id}] Error with game prompt: {e}", exc_info=True)
        return jsonify({"error": "Failed to process request"}), 500


@app.route("/api/generated-images")
def get_generated_images():
    """Get list of all generated images (excluding deleted by default)."""
    try:
        # Check for query parameter to include deleted images
        include_deleted = request.args.get('include_deleted', 'false').lower() == 'true'
        generated_dir = os.path.join(STATIC_DIR, "generated")
        images = []
        
        if os.path.exists(generated_dir):
            for filename in os.listdir(generated_dir):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                    image_url = f"/static/generated/{filename}"
                    # Get file modification time as creation date
                    file_path = os.path.join(generated_dir, filename)
                    mtime = os.path.getmtime(file_path)
                    
                    # Try to read metadata from .json file
                    metadata = None
                    prompt = None
                    recipe_items = []
                    reference_image_ids = []
                    reference_image_urls = []
                    free_text_description = None
                    image_width = None
                    image_height = None
                    
                    image_id = os.path.splitext(filename)[0]
                    # Handle partial images (remove _partial suffix)
                    if '_partial' in image_id:
                        image_id = image_id.replace('_partial', '')
                    
                    metadata_path = os.path.join(generated_dir, f"{image_id}.json")
                    if os.path.exists(metadata_path):
                        try:
                            with open(metadata_path, 'r', encoding='utf-8') as f:
                                metadata = json.load(f)
                            prompt = metadata.get("prompt")
                            recipe_items = metadata.get("recipe_items", [])
                            reference_image_ids = metadata.get("reference_image_ids", [])
                            reference_image_urls = metadata.get("reference_image_urls", [])
                            free_text_description = metadata.get("free_text_description")
                            image_width = metadata.get("image_width")
                            image_height = metadata.get("image_height")
                            deleted = metadata.get("deleted", False)  # Default to False for backward compatibility
                            
                            # Skip deleted images unless explicitly requested
                            if deleted and not include_deleted:
                                continue
                            
                            logger.debug(f"[{g.request_id}] Read metadata from {metadata_path}")
                        except Exception as e:
                            logger.warning(f"[{g.request_id}] Failed to read metadata file {metadata_path}: {e}")
                    else:
                        # Fallback: try to read from old .txt file for backward compatibility
                        prompt_file_path = os.path.join(generated_dir, f"{image_id}.txt")
                        if os.path.exists(prompt_file_path):
                            try:
                                with open(prompt_file_path, 'r', encoding='utf-8') as f:
                                    prompt = f.read().strip()
                                logger.debug(f"[{g.request_id}] Read prompt from legacy .txt file {prompt_file_path}")
                            except Exception as e:
                                logger.debug(f"[{g.request_id}] Failed to read legacy prompt file {prompt_file_path}: {e}")
                        else:
                            logger.debug(f"[{g.request_id}] Metadata file not found: {metadata_path}")
                    
                    images.append({
                        "url": image_url,
                        "filename": filename,
                        "created_at": mtime,
                        "prompt": prompt,
                        "recipe_items": recipe_items,
                        "reference_image_ids": reference_image_ids,
                        "reference_image_urls": reference_image_urls,
                        "free_text_description": free_text_description,
                        "image_width": image_width,
                        "image_height": image_height,
                        "deleted": metadata.get("deleted", False) if metadata else False,
                        "metadata": metadata  # Include full metadata object
                    })
        
        # Sort by creation time (newest first)
        images.sort(key=lambda x: x["created_at"], reverse=True)
        
        logger.info(f"[{g.request_id}] Returning {len(images)} generated images")
        return jsonify(images)
    except Exception as e:
        logger.error(f"[{g.request_id}] Error loading generated images: {e}", exc_info=True)
        return jsonify({"error": "Failed to load generated images"}), 500


@app.route("/api/reference-image", methods=["POST"])
def upload_reference_image():
    """Upload a reference image."""
    if "file" not in request.files:
        logger.warning(f"[{g.request_id}] Reference image upload attempted without file")
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files["file"]
    if file.filename == "":
        logger.warning(f"[{g.request_id}] Reference image upload with empty filename")
        return jsonify({"error": "No file selected"}), 400
    
    try:
        logger.info(f"[{g.request_id}] Uploading reference image: {file.filename} ({file.content_length} bytes)")
        image_id = save_reference_image(file)
        logger.info(f"[{g.request_id}] Reference image saved with ID: {image_id}")
        return jsonify({"image_id": image_id}), 200
    except Exception as e:
        logger.error(f"[{g.request_id}] Error uploading reference image: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/logs", methods=["GET"])
def get_logs():
    """Get server logs, optionally filtered by image ID or recent entries."""
    try:
        image_id = request.args.get("image_id")
        lines = int(request.args.get("lines", 100))  # Default to last 100 lines
        
        log_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "app.log")
        
        if not os.path.exists(log_file):
            logger.warning(f"[{g.request_id}] Log file not found: {log_file}")
            return jsonify({"logs": [], "message": "Log file not found"}), 200
        
        logs = []
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
            
            # Filter by image_id if provided (search for image ID in log lines)
            if image_id:
                # Search for image ID in log lines (could be in various formats)
                filtered_lines = []
                for line in all_lines:
                    if image_id in line:
                        filtered_lines.append(line.strip())
                logs = filtered_lines[-lines:] if len(filtered_lines) > lines else filtered_lines
            else:
                # Return last N lines
                logs = [line.strip() for line in all_lines[-lines:]]
            
            logger.info(f"[{g.request_id}] Returning {len(logs)} log entries")
            return jsonify({"logs": logs, "total": len(logs)}), 200
        except Exception as e:
            logger.error(f"[{g.request_id}] Error reading log file: {e}", exc_info=True)
            return jsonify({"error": "Failed to read log file", "logs": []}), 500
    except Exception as e:
        logger.error(f"[{g.request_id}] Error getting logs: {e}", exc_info=True)
        return jsonify({"error": "Failed to get logs"}), 500


@app.route("/api/delete-image", methods=["POST"])
def delete_image():
    """Mark a generated image as deleted (soft delete)."""
    try:
        data = request.get_json()
        filename = data.get("filename")
        
        if not filename:
            logger.warning(f"[{g.request_id}] Delete image request without filename")
            return jsonify({"error": "No filename provided"}), 400
        
        generated_dir = os.path.join(STATIC_DIR, "generated")
        file_path = os.path.join(generated_dir, filename)
        
        # Security check: ensure file is in generated directory
        if not os.path.abspath(file_path).startswith(os.path.abspath(generated_dir)):
            logger.warning(f"[{g.request_id}] Attempted to delete file outside generated directory: {filename}")
            return jsonify({"error": "Invalid file path"}), 400
        
        # Get image ID for metadata
        image_id = os.path.splitext(filename)[0]
        # Handle partial images
        if '_partial' in image_id:
            image_id = image_id.replace('_partial', '')
        
        # Mark as deleted in metadata file
        metadata_path = os.path.join(generated_dir, f"{image_id}.json")
        if os.path.exists(metadata_path):
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                metadata["deleted"] = True
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2)
                logger.info(f"[{g.request_id}] Marked image as deleted: {filename}")
            except Exception as e:
                logger.warning(f"[{g.request_id}] Failed to update metadata file {metadata_path}: {e}")
                # If metadata file doesn't exist or can't be read, create a new one
                metadata = {"deleted": True}
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2)
                logger.info(f"[{g.request_id}] Created metadata file with deleted flag: {filename}")
        else:
            # Create metadata file with deleted flag if it doesn't exist
            metadata = {"deleted": True}
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            logger.info(f"[{g.request_id}] Created metadata file with deleted flag: {filename}")
        
        return jsonify({"success": True}), 200
    except Exception as e:
        logger.error(f"[{g.request_id}] Error marking image as deleted: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/create", methods=["POST"])
def create_image():
    """Create an image from a recipe (SSE stream)."""
    try:
        data = request.get_json()
        
        # Log request details
        recipe_items_count = len(data.get("recipeItems", []))
        has_text = bool(data.get("freeTextDescription"))
        reference_image_ids = data.get("referenceImageIds", [])
        if not reference_image_ids and data.get("referenceImageId"):
            # Support legacy single referenceImageId
            reference_image_ids = [data.get("referenceImageId")]
        has_reference = bool(reference_image_ids)
        
        logger.info(
            f"[{g.request_id}] Image creation request | "
            f"Ingredients: {recipe_items_count} | "
            f"Has text: {has_text} | "
            f"Reference images: {len(reference_image_ids) if reference_image_ids else 0}"
        )
        
        # Parse recipe items
        recipe_items = [
            RecipeItem(id=item["id"], slot_index=item["slotIndex"])
            for item in data.get("recipeItems", [])
        ]
        
        # Get image dimensions (default to 1024x1024 if not provided)
        image_width = data.get("imageWidth")
        image_height = data.get("imageHeight")
        
        # Create request object
        create_request = CreateRequest(
            recipe_items=recipe_items,
            free_text_description=data.get("freeTextDescription"),
            reference_image_ids=reference_image_ids if reference_image_ids else None,
            image_width=image_width if image_width else None,
            image_height=image_height if image_height else None
        )
        
        # Capture request_id before generator (to avoid application context issues)
        request_id = g.request_id
        
        # Process request and stream SSE events
        @copy_current_request_context
        def generate():
            try:
                for event in game_engine.process_creation_request(create_request):
                    logger.debug(f"[{request_id}] SSE event: {event.get('status')}")
                    yield send_sse_event(event)
                logger.info(f"[{request_id}] Image creation completed successfully")
            except Exception as e:
                logger.error(f"[{request_id}] Error in SSE stream: {e}", exc_info=True)
                yield send_sse_event({"status": "error", "message": str(e)})
        
        return Response(
            generate(),
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        logger.error(f"[{g.request_id}] Error in create_image: {e}", exc_info=True)
        return jsonify({"error": str(e), "request_id": g.request_id}), 500


def main():
    """Main entry point for the server."""
    global zeroconf_service
    
    # PORT must be set in environment (.env file)
    port_str = os.getenv("PORT")
    if not port_str:
        raise ValueError("PORT environment variable is required. Set it in .env file.")
    port = int(port_str)
    log_level = os.getenv("LOG_LEVEL", "INFO")
    
    logger.info("=" * 60)
    logger.info("Starting Style Crafter Server")
    logger.info(f"Port: {port}")
    logger.info(f"Log Level: {log_level}")
    logger.info(f"Log File: {log_file}")
    logger.info("=" * 60)
    
    # Register mDNS service
    try:
        zeroconf_service = register_service(port)
        if zeroconf_service:
            logger.info(f"mDNS service registered: abbiesworld.local:{port}")
        else:
            logger.warning("mDNS service registration failed")
    except Exception as e:
        logger.error(f"Failed to register mDNS service: {e}", exc_info=True)
    
    try:
        logger.info(f"Server starting on http://0.0.0.0:{port}")
        app.run(host="0.0.0.0", port=port, debug=False)  # Set to False for production
    except KeyboardInterrupt:
        logger.info("Received shutdown signal (KeyboardInterrupt)")
    except Exception as e:
        logger.critical(f"Server crashed: {e}", exc_info=True)
        raise
    finally:
        logger.info("Shutting down server...")
        if zeroconf_service:
            unregister_service(zeroconf_service)
        logger.info("Server shutdown complete")


if __name__ == "__main__":
    main()


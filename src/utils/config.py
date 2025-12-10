"""Configuration management for the application."""

import os
import json
import logging
from typing import Optional
from .logging_config import get_logger

logger = get_logger(__name__)

# Default game prompt
DEFAULT_GAME_PROMPT = (
    "You are a kid-friendly style composer for a children's video game. "
    "Combine ingredient style injections and user description into one clean image prompt. "
    "Must be kid-safe, cute, non-violent. Reference image (if present) should inform character description. "
    "Output only the final prompt, no explanations or additional text."
)


def get_config_path() -> str:
    """Get the path to the config file."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "data", "config.json")


def load_config() -> dict:
    """Load configuration from file, creating default if it doesn't exist."""
    config_path = get_config_path()
    
    if not os.path.exists(config_path):
        logger.info(f"Config file not found at {config_path}, creating with defaults")
        config = {
            "game_prompt": DEFAULT_GAME_PROMPT
        }
        save_config(config)
        return config
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Ensure game_prompt exists
        if "game_prompt" not in config:
            config["game_prompt"] = DEFAULT_GAME_PROMPT
            save_config(config)
        
        return config
    except Exception as e:
        logger.error(f"Failed to load config: {e}", exc_info=True)
        # Return default config on error
        return {
            "game_prompt": DEFAULT_GAME_PROMPT
        }


def save_config(config: dict) -> bool:
    """Save configuration to file."""
    config_path = get_config_path()
    
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Config saved to {config_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to save config: {e}", exc_info=True)
        return False


def get_game_prompt() -> str:
    """Get the game prompt from config."""
    config = load_config()
    return config.get("game_prompt", DEFAULT_GAME_PROMPT)


def set_game_prompt(prompt: str) -> bool:
    """Set the game prompt in config."""
    config = load_config()
    config["game_prompt"] = prompt
    return save_config(config)



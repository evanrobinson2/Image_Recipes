"""Server-Sent Events utility functions."""

from flask import Response
import json


def create_sse_response():
    """Create an SSE response object."""
    def generate():
        yield "data: {}\n\n".format(json.dumps({"status": "connected"}))
    
    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


def send_sse_event(data: dict) -> str:
    """Format data as an SSE event."""
    return f"data: {json.dumps(data)}\n\n"




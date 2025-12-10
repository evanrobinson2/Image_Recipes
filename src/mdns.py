"""Bonjour/mDNS service registration."""

import socket
from zeroconf import ServiceInfo, Zeroconf
import logging

logger = logging.getLogger(__name__)


def get_local_ip():
    """Get the local network IP address (not localhost)."""
    try:
        # Connect to a remote address to determine the local interface
        # This doesn't actually send data, just determines the route
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # Google DNS
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        # Fallback: try to get IP from hostname
        try:
            return socket.gethostbyname(socket.gethostname())
        except socket.gaierror:
            return "127.0.0.1"


def register_service(port: int = 8000) -> Zeroconf:
    """Register the service with mDNS/Bonjour."""
    try:
        hostname = "abbiesworld.local."
        service_name = "abbiesworld._http._tcp.local."
        
        # Get local IP address (LAN IP, not localhost)
        local_ip = get_local_ip()
        ip = socket.inet_aton(local_ip)
        logger.info(f"Using LAN IP address: {local_ip}")
        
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
        logger.info(f"Registered mDNS service: {hostname} on port {port}")
        return zeroconf
    except Exception as e:
        logger.error(f"Failed to register mDNS service: {e}")
        return None


def unregister_service(zeroconf: Zeroconf):
    """Unregister the mDNS service."""
    if zeroconf:
        try:
            zeroconf.unregister_all_services()
            zeroconf.close()
            logger.info("Unregistered mDNS service")
        except Exception as e:
            logger.error(f"Failed to unregister mDNS service: {e}")


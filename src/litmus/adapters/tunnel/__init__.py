"""
Tunnels: a public address for the gateway, so a cloud sandbox can reach it.
"""

from litmus.adapters.tunnel.cloudflared import CloudflaredTunnel
from litmus.adapters.tunnel.fixed import FixedAddress

__all__ = ["FixedAddress", "CloudflaredTunnel"]

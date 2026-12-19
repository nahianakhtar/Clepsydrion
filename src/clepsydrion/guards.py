"""
IEEE-754 Finite/Non-Boolean Input Guards and Zero-Network Audit Hook Firewall.
Enforces Paperskills Gate-0 Plane-3 isolation inside the mathematical solver kernel.
"""

from __future__ import annotations

import math
import sys
from typing import Any

_HOOK_INSTALLED: bool = False
_KERNEL_SEALED: bool = True
_LOOPBACK_SERVER_ALLOWED: bool = False

_BLOCKED_PREFIXES: tuple[str, ...] = (
    "urllib.",
    "http.client.",
    "ftplib.",
    "smtplib.",
    "poplib.",
    "imaplib.",
    "telnetlib.",
)


def set_loopback_server_mode(allowed: bool) -> None:
    """Permit strictly loopback (127.0.0.1 / ::1) socket bind/accept for local HTTP transport."""
    global _LOOPBACK_SERVER_ALLOWED
    if isinstance(allowed, bool):
        _LOOPBACK_SERVER_ALLOWED = allowed
    else:
        raise TypeError("allowed must be a boolean")


def set_kernel_network_seal(sealed: bool) -> None:
    """Enable or disable the zero-network audit enforcement flag."""
    global _KERNEL_SEALED
    if isinstance(sealed, bool):
        _KERNEL_SEALED = sealed
    else:
        raise TypeError("sealed must be a boolean")


def _audit_hook(event: str, args: tuple[Any, ...]) -> None:
    if not _KERNEL_SEALED:
        return
    if event.startswith(_BLOCKED_PREFIXES):
        raise PermissionError(f"Clepsydrion zero-network kernel blocked outbound event: {event}")
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        raise PermissionError(f"Clepsydrion zero-network kernel blocked socket network call: {event}")
    if event == "socket.bind":
        if not _LOOPBACK_SERVER_ALLOWED:
            raise PermissionError("Clepsydrion zero-network kernel blocked socket.bind")
        if len(args) >= 2 and isinstance(args[1], tuple) and len(args[1]) >= 1:
            host = str(args[1][0])
            if host not in ("127.0.0.1", "localhost", "::1"):
                raise PermissionError(f"Non-loopback bind host forbidden: {host}")


def install_zero_network_audithook() -> None:
    """Install the idempotent CPython sys.addaudithook zero-network firewall."""
    global _HOOK_INSTALLED
    if not _HOOK_INSTALLED:
        sys.addaudithook(_audit_hook)
        _HOOK_INSTALLED = True


def require_finite_float(val: float | int, name: str = "value") -> float:
    """Validate that val is a real finite IEEE-754 float/int and strictly reject booleans."""
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise TypeError(f"{name} must be a non-boolean int or float, got {type(val).__name__}")
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite IEEE-754, got {val!r}")
    return fval


def require_finite_complex(val: complex | float | int, name: str = "s") -> complex:
    """Validate that val is a finite complex/float/int and strictly reject booleans."""
    if isinstance(val, bool) or not isinstance(val, (int, float, complex)):
        raise TypeError(f"{name} must be a non-boolean numeric value, got {type(val).__name__}")
    cval = complex(val)
    if not (math.isfinite(cval.real) and math.isfinite(cval.imag)):
        raise ValueError(f"{name} must have finite real and imaginary parts, got {val!r}")
    return cval


def require_positive_int(val: int, name: str = "count", minimum: int = 1) -> int:
    """Validate that val is an integer >= minimum and strictly reject booleans."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{name} must be a non-boolean integer, got {type(val).__name__}")
    if val < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {val}")
    return val

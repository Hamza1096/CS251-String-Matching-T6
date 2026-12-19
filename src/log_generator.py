"""
Seeded synthetic server-log generator for the case study.

Author: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

The log is synthetic, so it has no licence or privacy restrictions, and the same
seed always produces the same text. While writing each line the generator records
which search patterns that line contains. This ground truth comes from how the
line was built, not from running a search, so it validates the matchers
independently.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

DEFAULT_SEED = 42
DEFAULT_LINES = 5000

ATTACKER_IP = "203.0.113.45"   # reserved documentation range (RFC 5737)
OFFICE_IP = "10.0.0.5"
LOOKALIKE_IP = "10.0.0.50"     # contains OFFICE_IP as a substring

CASE_STUDY_PATTERNS = (
    "Failed password",
    "Failed password for root",
    ATTACKER_IP,
    OFFICE_IP,
    "ERROR",
    "ERROR DiskMonitor",
    "kernel panic",            # never generated: the unsuccessful search
)

_USERS = ("admin", "root", "alice", "bilal", "deploy")
_BACKGROUND_IPS = ("192.168.1.10", "192.168.1.22", "172.16.4.7", LOOKALIKE_IP)


@dataclass
class GeneratedLog:
    """Log text plus the planted line numbers (1-based) for every case-study pattern."""

    text: str
    planted_lines: dict[str, list[int]]
    exact_office_ip_lines: list[int]


def generate_log(lines: int = DEFAULT_LINES, seed: int = DEFAULT_SEED) -> GeneratedLog:
    """
    Build a deterministic log of `lines` lines, each ending in a newline.

    A brute-force burst from ATTACKER_IP occupies lines in the 40%-45% range.
    Each pattern occurs at most once per line.
    """
    if lines < 1:
        raise ValueError("lines must be >= 1.")

    rng = random.Random(seed)
    timestamp = datetime(2026, 10, 12)
    planted: dict[str, list[int]] = {pattern: [] for pattern in CASE_STUDY_PATTERNS}
    exact_office: list[int] = []
    output: list[str] = []
    burst = range(int(lines * 0.40), int(lines * 0.45))

    for number in range(1, lines + 1):
        timestamp += timedelta(seconds=rng.randint(1, 30))
        roll = rng.random()
        contains: list[str] = []
        ip = rng.choice(_BACKGROUND_IPS + (OFFICE_IP,))
        user = rng.choice(_USERS)

        if number - 1 in burst and roll < 0.7:
            ip, user = ATTACKER_IP, rng.choice(("root", "root", "admin"))
            event = "failed"
        elif roll < 0.06:
            event = "failed"
        elif roll < 0.09:
            event = "disk"
        elif roll < 0.11:
            event = "database"
        elif roll < 0.60:
            event = "login"
        else:
            event = "request"

        if event == "failed":
            body = f"WARN AuthService Failed password for {user} from {ip}"
            contains.append("Failed password")
            if user == "root":
                contains.append("Failed password for root")
        elif event == "disk":
            body = "ERROR DiskMonitor I/O timeout on /dev/sda1"
            contains += ["ERROR", "ERROR DiskMonitor"]
        elif event == "database":
            body = "ERROR Database connection pool exhausted"
            contains.append("ERROR")
        elif event == "login":
            body = f"INFO AuthService User login succeeded user={user} ip={ip}"
        else:
            body = f"INFO WebServer GET /api/status 200 ip={ip}"

        # Only lines that print an address can contain an IP pattern.
        if event in ("failed", "login", "request"):
            if ip == ATTACKER_IP:
                contains.append(ATTACKER_IP)
            if ip in (OFFICE_IP, LOOKALIKE_IP):
                contains.append(OFFICE_IP)
            if ip == OFFICE_IP:
                exact_office.append(number)

        for pattern in contains:
            planted[pattern].append(number)
        output.append(f"{timestamp:%Y-%m-%d %H:%M:%S} {body}\n")

    return GeneratedLog("".join(output), planted, exact_office)

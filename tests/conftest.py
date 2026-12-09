import dataclasses
import datetime as dt
from pathlib import Path

import pytest

from vendorwatch.model import ROOT, load_all

D = dt.date.fromisoformat
END = D("2027-10-31")


@pytest.fixture(scope="session")
def world():
    policy, owners, vendors, snaps = load_all(ROOT)
    return policy, owners, vendors, snaps


@pytest.fixture
def pair(world):
    """A vendor and two identical captures to change one thing at a time."""
    policy, owners, vendors, snaps = world

    def make(vid="V-01", **changes):
        base = snaps[vid][0]
        new = dataclasses.replace(base, captured=base.captured + dt.timedelta(days=7), **changes)
        return vendors[vid], base, new
    return make


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path

"""USB sticks and memory cards for Kriti OS. There's no desktop to open them, so the
prompt does: a new one is opened by itself and its folder shown.

udisks does the mounting, and only for the person at the keyboard. It refuses disks
built into the computer, such as one with Windows on it, without a password.
"""

import getpass
import json
import os
import re
import shutil
import subprocess

HOME = f"/media/{getpass.getuser()}"       # where udisks puts them
_NOT_FILES = {None, "", "swap", "crypto_LUKS", "LVM2_member", "BitLocker", "linux_raid_member"}
_EFI = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"     # a Mac adds such a partition to every stick

_names = None    # block devices at the last look
_looks = 0       # looks still to come after a change: a new stick needs a moment
_tried = set()   # partitions that were opened once. After /eject they stay closed.


def _tree():
    out = subprocess.run(["lsblk", "-J", "-o", "NAME,TRAN,RM,HOTPLUG,TYPE,FSTYPE,LABEL,MOUNTPOINTS,PARTTYPE"],
                         capture_output=True, text=True, timeout=10).stdout
    return json.loads(out)["blockdevices"]


def _sequence(disk):
    """A number that is new each time something is plugged in, as names are reused."""
    try:
        with open(f"/sys/class/block/{disk}/diskseq") as f:
            return f.read().strip()
    except OSError:
        return ""


def closed_partitions(tree):
    """[(disk, partition, label)] that can be opened, on things that can be unplugged."""
    found = []
    for disk in tree:
        if disk["type"] != "disk" or not (disk["tran"] == "usb" or disk["rm"] or disk["hotplug"]):
            continue
        parts = disk.get("children") or [disk]
        if any(where in ("/", "/efi") for p in parts for where in p["mountpoints"]):
            continue    # the stick this system runs from
        found += [(disk["name"], p["name"], p["label"] or p["name"]) for p in parts
                  if not any(p["mountpoints"]) and p["fstype"] not in _NOT_FILES
                  and p["parttype"] != _EFI and not p.get("children")]
    return found


def open_new():
    """Open what was plugged in since the last call. Returns lines to show."""
    global _names, _looks
    names = set(os.listdir("/sys/class/block"))
    if names != _names:
        _names, _looks = names, 3
    if not _looks or not shutil.which("udisksctl"):
        return []
    _looks -= 1
    lines = []
    for disk, part, label in closed_partitions(_tree()):
        key = (part, _sequence(disk))
        if key in _tried:
            continue
        _tried.add(key)
        done = subprocess.run(["udisksctl", "mount", "--no-user-interaction", "-b", f"/dev/{part}"],
                              capture_output=True, text=True, timeout=60)
        where = re.search(r" at (/.+?)\.?$", done.stdout.strip())
        if done.returncode == 0 and where:
            lines.append(f"  {label} is plugged in. Its files are in {where.group(1)}\n"
                         "  Type /eject before you take it out.")
        elif "NotAuthorized" not in done.stderr:
            lines.append(f"  {label} is plugged in, but couldn't be opened: "
                         + (done.stderr.strip().splitlines() or ["no reason given"])[-1][-200:])
    return lines


def opened(mounts="/proc/mounts"):
    """[(folder, free space in GB)] of everything that's open now."""
    found = []
    with open(mounts) as f:
        for line in f:
            where = re.sub(r"\\(\d{3})", lambda m: chr(int(m.group(1), 8)), line.split()[1])
            if where.startswith(HOME + "/"):
                try:
                    free = f"{shutil.disk_usage(where).free / 1e9:.1f} GB free"
                except OSError:
                    free = "not readable"
                found.append((where, free))
    return found


def step_out():
    """Leave a stick's folder: it can't be closed while someone is in it."""
    try:
        inside = os.getcwd().startswith(HOME + "/")
    except OSError:      # it was taken out
        inside = True
    if inside:
        os.chdir(os.path.expanduser("~"))

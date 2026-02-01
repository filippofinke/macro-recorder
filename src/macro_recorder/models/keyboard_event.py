from dataclasses import dataclass, asdict
from macro_recorder.models.event import Event, EventType
from pynput import keyboard

def parse_key(raw_key):
    resolved_key = None

    # 1. Handle Special Keys (e.g., "Key.cmd")
    if isinstance(raw_key, str) and raw_key.startswith("Key."):
        key_name = raw_key.split(".")[1]
        resolved_key = getattr(keyboard.Key, key_name, None)

    # 2. Handle Virtual Key Codes (e.g., "<65>")
    elif isinstance(raw_key, str) and raw_key.startswith("<") and raw_key.endswith(">"):
        try:
            vk = int(raw_key[1:-1])
            resolved_key = keyboard.KeyCode.from_vk(vk)
        except ValueError:
            pass

    # 3. Fallback to raw string (stripping extra quotes if they exist)
    if resolved_key is None:
        resolved_key = raw_key.replace("'", "") if isinstance(raw_key, str) else raw_key

    return resolved_key

@dataclass
class KeyboardEvent(Event):
    key: str
    pressed: bool

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}

    @classmethod
    def from_dict(cls, data: dict) -> "KeyboardEvent":
        return cls(
            event_type=EventType(data["event_type"]),
            timestamp=data["timestamp"],
            key=parse_key(data["key"]),
            pressed=data["pressed"]
        )
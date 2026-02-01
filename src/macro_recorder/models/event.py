from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any, Union # Added Union for type hinting return

class EventType(str, Enum):
    MOVE = "move"
    CLICK = "click"
    SCROLL = "scroll"
    KEYPRESS = "keypress"

@dataclass
class Event:
    event_type: EventType
    timestamp: float

    def to_dict(self) -> dict:
        # We must convert the enum to its value (.value) manually
        data = asdict(self)
        data["event_type"] = self.event_type.value
        return {k: v for k, v in data.items() if v is not None}

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Event":
        """Factory method to route to the correct subclass."""
        # Safety check: ensure the key exists
        if "event_type" not in data:
            raise KeyError("Data dictionary missing 'event_type'")

        e_type = EventType(data["event_type"])

        # Local imports prevent circular dependency at the top of the file
        if e_type in {EventType.MOVE, EventType.CLICK, EventType.SCROLL}:
            from macro_recorder.models.mouse_event import MouseEvent
            return MouseEvent.from_dict(data)
        elif e_type == EventType.KEYPRESS:
            from macro_recorder.models.keyboard_event import KeyboardEvent
            return KeyboardEvent.from_dict(data)

        raise ValueError(f"Unknown event type: {e_type}")
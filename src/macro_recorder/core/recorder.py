import time
import threading
from typing import Optional
from pynput import mouse, keyboard
from pynput.mouse import Button

from macro_recorder.models.event import Event, EventType
from macro_recorder.models.mouse_event import MouseEvent
from macro_recorder.models.keyboard_event import KeyboardEvent
from macro_recorder.models.recording import Recording
from macro_recorder.models.recording_metadata import RecordingMetadata
from macro_recorder.observers.recording_observer import RecordingObserver
from macro_recorder.utils.key_combos_manager import KeyComboManager
from macro_recorder.config import KEYCOMBOS

# @TODO Fix it so that keys with unmatched pressed and released are not saved.

class MacroRecorder:
    def __init__(self, name: str):
        self.name = name
        self.events: list[Event] = []
        self.is_recording = False
        self.is_paused = False
        self.start_time: float = 0
        self.pause_start: float = 0
        self.total_pause_time: float = 0
#        self._cmd_pressed = False
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None
        self._observers: list[RecordingObserver] = []
        self._stop_event = threading.Event()
        self.key_combos = KeyComboManager()
        self.did_just_pause = False

    def add_observer(self, observer: RecordingObserver) -> None:
        self._observers.append(observer)

    def _notify_event(self, event: Event) -> None:
        for observer in self._observers:
            observer.on_event(event)

    def _notify_start(self) -> None:
        for observer in self._observers:
            observer.on_start()

    def _notify_stop(self, metadata: RecordingMetadata) -> None:
        for observer in self._observers:
            observer.on_stop(metadata)

    def _notify_pause(self) -> None:
        for observer in self._observers:
            observer.on_pause()

    def _notify_resume(self) -> None:
        for observer in self._observers:
            observer.on_resume()

    def _get_timestamp(self) -> float:
        if self.is_paused:
            return self.pause_start - self.start_time - self.total_pause_time
        return time.time() - self.start_time - self.total_pause_time

    def _on_move(self, x: int, y: int) -> None:
        if self.is_recording and not self.is_paused:
            event = MouseEvent(
                event_type=EventType.MOVE,
                x=x,
                y=y,
                timestamp=self._get_timestamp()
            )
            self.events.append(event)
            self._notify_event(event)

    def _on_click(self, x: int, y: int, button: Button, pressed: bool) -> None:
        if self.is_recording and not self.is_paused:
            event = MouseEvent(
                event_type=EventType.CLICK,
                x=x,
                y=y,
                timestamp=self._get_timestamp(),
                button=button.name,
                pressed=pressed
            )
            self.events.append(event)
            self._notify_event(event)

    def _on_scroll(self, x: int, y: int, dx: int, dy: int) -> None:
        if self.is_recording and not self.is_paused:
            event = MouseEvent(
                event_type=EventType.SCROLL,
                x=x,
                y=y,
                timestamp=self._get_timestamp(),
                dx=dx,
                dy=dy
            )
            self.events.append(event)
            self._notify_event(event)

    def _on_key_press(self, key) -> Optional[bool]:
        self.key_combos.update_state(key, True)

#         if key in (keyboard.Key.cmd, keyboard.Key.cmd_r):
#             self._cmd_pressed = True
#             return None
#         if hasattr(key, 'char') and key.char == 'r' and self._cmd_pressed:
#             self.stop()
#             return False

        if self.key_combos.is_combination_pressed(KEYCOMBOS.STOP):
            self.stop()
            return False

#       if key == self.PAUSE_KEY and self._cmd_pressed:
#       only pause on key_down, unpause will be on key_up
        if not self.is_paused and self.key_combos.is_combination_pressed(KEYCOMBOS.PAUSE):
            self.did_just_pause = True
            self._toggle_pause()

        if self.is_recording and not self.is_paused:
            event = KeyboardEvent(
                event_type=EventType.KEYPRESS,
                timestamp=self._get_timestamp(),
                key=str(key).replace("'", ""),
                pressed=True
            )
            self.events.append(event)
            self._notify_event(event)

        return None

    def _on_key_release(self, key) -> None:
        if self.is_paused and not self.did_just_pause and self.key_combos.is_combination_pressed(KEYCOMBOS.PAUSE):
            self._toggle_pause()

        self.did_just_pause = False
        self.key_combos.update_state(key, False)
#         if key in (keyboard.Key.cmd, keyboard.Key.cmd_r):
#             self._cmd_pressed = False

        if self.is_recording and not self.is_paused:
            event = KeyboardEvent(
                event_type=EventType.KEYPRESS,
                timestamp=self._get_timestamp(),
                key=str(key).replace("'", ""),
                pressed=False
            )
            self.events.append(event)
            self._notify_event(event)

    def _toggle_pause(self) -> None:
        if not self.is_recording:
            return

        if self.is_paused:
            self.total_pause_time += time.time() - self.pause_start
            self.is_paused = False
            self._notify_resume()
        else:
            self.pause_start = time.time()
            self.is_paused = True
            self._notify_pause()

    def start(self, start_paused:bool = False) -> None:
        self.events = []
        self.start_time = time.time()
        self.total_pause_time = 0
        self.is_recording = True
        self.is_paused = False
        self._stop_event.clear()

        self._notify_start()

        if start_paused:
            self._toggle_pause()

        self._mouse_listener = mouse.Listener(
            on_move=self._on_move,
            on_click=self._on_click,
            on_scroll=self._on_scroll
        )
        self._mouse_listener.start()

        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )
        self._keyboard_listener.start()
        self._keyboard_listener.join()

        if self._mouse_listener:
            self._mouse_listener.stop()

    def stop(self) -> Recording:
        self.is_recording = False
        self._stop_event.set()

        # --- Filter unmatched keyboard events ---
        filtered_events = []
        # Tracks which keys are currently "down" (mapping key_name -> index in filtered_events)
        open_presses = {}

        for event in self.events:
            if isinstance(event, KeyboardEvent):
                if event.pressed:
                    # Mark this key as "pressed" and store its index
                    open_presses[event.key] = len(filtered_events)
                    filtered_events.append(event)
                else:
                    # It's a release. Only keep it if we saw the press.
                    if event.key in open_presses:
                        del open_presses[event.key]
                        filtered_events.append(event)
                    else:
                        # Skip release events that have no matching press
                        continue
            else:
                # Keep all non-keyboard events (Mouse moves, clicks, etc.)
                filtered_events.append(event)

        # Remove any "pressed" events that were never released
        # We delete in reverse order to maintain index integrity
        indices_to_remove = sorted(open_presses.values(), reverse=True)
        for idx in indices_to_remove:
            filtered_events.pop(idx)

        self.events = filtered_events

        duration = self._get_timestamp()

        click_count = sum(1 for e in self.events if e.event_type == EventType.CLICK and e.pressed)
        scroll_count = sum(1 for e in self.events if e.event_type == EventType.SCROLL)
        move_count = sum(1 for e in self.events if e.event_type == EventType.MOVE)
        keypress_count = sum(1 for e in self.events if e.event_type == EventType.KEYPRESS)

        metadata = RecordingMetadata(
            name=self.name,
            duration=duration,
            event_count=len(self.events),
            click_count=click_count,
            scroll_count=scroll_count,
            move_count=move_count,
            keypress_count=keypress_count
        )

        self._notify_stop(metadata)

        return Recording(metadata=metadata, events=self.events.copy())

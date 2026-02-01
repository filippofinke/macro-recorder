from pynput import keyboard

class KeyComboFormatter:
    MODIFIER_ORDER = ["Control", "Option", "Shift", "Command"]
    SYMBOLS = {
        "Control": "⌃",
        "Option": "⌥",
        "Shift": "⇧",
        "Command": "⌘",
        "Esc": "⎋",
        "Space": "␣"
    }

    @staticmethod
    def to_string(combination, condensed_only=False):
        modifier_parts = []
        char_parts = []

        for k in combination:
            if isinstance(k, keyboard.Key):
                name = k.name.split('_')[0].lower()
                mapping = {"cmd": "Command", "alt": "Option", "ctrl": "Control"}
                label = mapping.get(name, name.capitalize())
                modifier_parts.append(label)
            else:
                char = k.char.upper() if hasattr(k, 'char') and k.char else str(k)
                char_parts.append(char)

        modifier_parts.sort(key=lambda x: KeyComboFormatter.MODIFIER_ORDER.index(x)
                            if x in KeyComboFormatter.MODIFIER_ORDER else 99)

        sym_str = "".join([KeyComboFormatter.SYMBOLS.get(mod, "") for mod in modifier_parts])
        sym_str += "".join(char_parts)

        if condensed_only:
            return sym_str

        readable_str = " + ".join(modifier_parts + char_parts)
        return f"{readable_str} ({sym_str})"

class KeyComboManager:
    def __init__(self):
        # The set stays inside the instance so it's not global
        self.currently_pressed = set()
        self._MODIFIER_ORDER = ["Control", "Option", "Shift", "Command"]
        self._SYMBOLS = {
            "Control": "⌃",
            "Option": "⌥",
            "Shift": "⇧",
            "Command": "⌘"
        }

    def clear(self):
        self.currently_pressed = set()

    def adaptive_normalize(self, target_set):
        """
        Normalizes keys in the pressed_set ONLY if the
        corresponding generic key exists in the target_set.
        """
        pressed_set=self.currently_pressed
        normalized_set = set()

        for k in pressed_set:
            # Check if we should normalize Command
            if k in [keyboard.Key.cmd_l, keyboard.Key.cmd_r] and keyboard.Key.cmd in target_set:
                normalized_set.add(keyboard.Key.cmd)
            # Check if we should normalize Shift
            elif k in [keyboard.Key.shift_l, keyboard.Key.shift_r] and keyboard.Key.shift in target_set:
                normalized_set.add(keyboard.Key.shift)
            # Check if we should normalize Alt/Option
            elif k in [keyboard.Key.alt_l, keyboard.Key.alt_r] and keyboard.Key.alt in target_set:
                normalized_set.add(keyboard.Key.alt)
            else:
                # Keep the key exactly as it is (strict mode)
                normalized_set.add(k)

        return normalized_set

    def get_active_keys(self):
        return KeyComboFormatter.to_string(self.currently_pressed)

    def is_combination_pressed(self, target_combination):
        """Checks if the currently pressed keys match the target exactly."""
        normalized_current = self.adaptive_normalize(target_combination)
        # normalized_current = {self.normalize_key(k, target_combination) for k in self.currently_pressed}
        return normalized_current == target_combination

    def update_state(self, key, is_pressed):
        """Updates the internal set of pressed keys."""
        if is_pressed:
            is_modifier = isinstance(key, keyboard.Key) and any(
                mod.lower() in key.name.lower()
                for mod in ["cmd", "alt", "ctrl", "shift"]
            )
            # To remove ghosts keys sometimes present in the currently_pressed set
            if is_modifier:
                self.currently_pressed = {
                    k for k in self.currently_pressed
                    if isinstance(k, keyboard.Key) and any(
                        mod.lower() in k.name.lower()
                        for mod in ["cmd", "alt", "ctrl", "shift"]
                    )
                }

            self.currently_pressed.add(key)
        else:
            self.currently_pressed.discard(key) # discard doesn't error if key isn't present
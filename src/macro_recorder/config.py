from pynput import keyboard

class KEYCOMBOS:
    PAUSE = {keyboard.Key.shift, keyboard.Key.esc}
    STOP = {keyboard.Key.cmd, keyboard.Key.shift, keyboard.Key.esc}
    EXIT = {keyboard.Key.esc}
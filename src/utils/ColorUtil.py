import os

class Color:

    @staticmethod
    def to_color(id_) -> str:
        return f"\x1b[{str(id_)}m"

    RESET           = to_color(0)

    RED             = to_color(31)
    GREEN           = to_color(32)
    YELLOW          = to_color(33)
    BLUE            = to_color(34)
    MAGENTA         = to_color(35)
    CYAN            = to_color(36)
    WHITE           = to_color(37)

    LIGHT_BLACK     = to_color(90)
    LIGHT_RED       = to_color(91)
    LIGHT_GREEN     = to_color(92)
    LIGHT_YELLOW    = to_color(93)
    LIGHT_BLUE      = to_color(94)
    LIGHT_MAGENTA   = to_color(95)
    LIGHT_CYAN      = to_color(96)
    LIGHT_WHITE     = to_color(97)
os.system('color')
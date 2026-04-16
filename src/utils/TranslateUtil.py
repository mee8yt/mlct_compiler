import json
import sys
from src.utils.ColorUtil import Color as color

class Translator:
    LANG = "ru"
    content: dict = {}

    @classmethod
    def loadContent(cls, content, lang="ru"):
        cls.LANG = lang
        cls.content = json.loads(content)

    @classmethod
    def get(cls, key: str, *args):
        if cls.content.__contains__(key):
            source: dict = cls.content[key]
            if source.__contains__(cls.LANG):
                text: str = source[cls.LANG]
                if len(args) != 0:
                    for i in range(0, len(args)):
                        arg = args[i]
                        text = text.replace("{" + str(i) + "}", str(arg))

                return text
            else:
                return color.RED + f"(Key '{key}' not supports for lang '{cls.LANG}')"
        else:
            return color.RED + f"('{key}' not found)"

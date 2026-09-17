from src.compiler import Parser
from src.compiler.Exceptions import SoManyArgsError, ArgAlreadyNamed, FactoryIntoFactory
from src.compiler.ValueTypes import ValueTypes
from src.compiler.LexerTokens import LexerTokens
from src.compiler.ValueTypes import ValueTypes as Types
from src.utils.ErrorUtil import Error
from src.utils.ErrorTypes import ErrorTypes as e
from src.utils.TranslateUtil import Translator as t
from Config import lang

import re

# noinspection PyTypeChecker
class Value:
    # type это примитив или фабрик
    # kind это число текст предмет и прочие
    def __init__(self, _type, kind=None, **kwargs):
        self.instance = Value

        self.type = _type
        self.kind = kind
        self.params = kwargs
        self.value = None

        if _type == ValueTypes.PRIMITIVE:
            self.saved = None
            self.parse_primitive()
        elif _type == ValueTypes.FABRIC:
            self.parse_fabric()

    @staticmethod
    def getFromCustom(item, section):
        try:
            return next((shell for custom, shell in lang.custom[section].items() if custom == item))
        except StopIteration:
            Error(e.ERROR, e.VALUE_ERROR, e.INVALID_SHELL, item, section,
                  comment=t.get("error.value_error.unknown_shell.comment", section))

    def parse_primitive(self):
        token = self.params["token"]
        shell = self.params["shell"] if len(self.params["shell"]) != 0 else None
        # Текст
        if token.type == LexerTokens.STRING:
            if (shell is None) or (shell in lang.custom["TEXT_SHELLS"]):
                self.kind, self.value = self.stringValue(shell, token.value)
            else:
                self.instance.getFromCustom(shell, "TEXT_SHELLS")

        # Число
        elif token.type == LexerTokens.NUMBER:
            self.kind, self.value = self.numberValue(token.value)

        elif token.type == LexerTokens.PLAIN_VARIABLE:

            if shell is not None:
                shell: str = self.instance.getFromCustom(shell, "VARIABLE_SHELLS")

            # Переменная
            if shell is None or shell == "SAVED_VARIABLE":
                self.kind, self.value, self.saved = self.variableValue(shell, token.value)

            elif shell in ["ARRAY", "SAVED_ARRAY"]:
                self.kind, self.value = self.arrayValue(shell, token.value)

    @staticmethod
    def stringValue(shell, string):
        _type = Types.TEXT
        if shell is None:
            string = "&r" + string
            string = string.replace("&", "§")

        else:
            shell = Value.getFromCustom(shell, "TEXT_SHELLS")
            if shell == "TEXT_COMPONENT":
                _type = Types.TEXT_COMPONENT
                string = "&r" + string
                string = string.replace("&", "§")
            elif shell == "COLORLESS":
                pass  # Типа просто текст возвращаем
            elif shell == "FORMATTING":
                def escape_keep(m):
                    key = f"__ESCAPED_{len(placeholders)}__"
                    placeholders[key] = "{" + m.group(1) + "}"
                    return key
                placeholders = {}
                # чистим экранированные
                string = re.sub(r"\\\{([^{}]+)\\\}", escape_keep, string)
                def replace_braces(m):
                    inside = m.group(1).strip()
                    if re.search(r"%[^%]+%", inside):
                        return f"%var({inside})%"
                    if re.fullmatch(r"[A-Za-z_]\w*", inside):
                        return f"%var({inside})%"
                    expr = re.sub(r"\b([A-Za-z_]\w*)\b", r"%var(\1)%", inside)
                    return f"%math({expr})%"
                string = re.sub(r"\{([^{}]+)}", replace_braces, string)
                #возвращаем экранированные
                for key, val in placeholders.items():
                    string = string.replace(key, val)
        return _type, string

    @staticmethod
    def variableValue(shell: str, variable):
        saved = False
        if shell == "SAVED_VARIABLE":
            saved = True
        return Types.VARIABLE, variable, saved

    @staticmethod
    def arrayValue(shell, array):
        if shell == "SAVED_ARRAY":
            array += " ⎘"
        return Types.ARRAY, array

    @staticmethod
    def numberValue(number):
        return Types.NUMBER, number

    def parse_fabric(self):
        kind = self.kind
        args = self.params["args"]

        try:
            kind = self.instance.getFromCustom(kind, "VALUE_FABRICS")
            self.kind = kind
        except KeyError:
            Error(e.ERROR, e.PARSE_ERROR, e.NAME_DEFINE_ERROR, None, comment=t.get("error.parser_error.unknown_factory", kind))

        fabric = fabrics.get(kind)
        fabric_handler = fabric.get("handler")
        fabric_args = fabric.get("args")
        fabric_requirements = fabric.get("required")
        
        try:
            named_args = Parser.Parser.toNameArgs(args.copy(), list(fabric_args.keys()))              #безымянные аргументы получат имя
            unpacked_args = Parser.Parser.unpackArgs(named_args.copy(), True)        #токены превратятся в Value
        except KeyError as ex:
            Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, ex.args[0],
              comment=t.get("error.parser_error.argument.unknown2", ex.args[0], kind))
    
        except SoManyArgsError:
            Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
              comment=t.get("error.parser_error.argument.so_many_args2", kind))
            
        except ArgAlreadyNamed as ex:
            Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
          comment=t.get("error.parser_error.argument.already_named2", ex.args[0], kind))
        
        except FactoryIntoFactory as ex:
            Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None, comment=t.get("error.parser_error.factory_into_factory", ex.args[0], kind, ex.args[1]))
        
        args_entry = {}
        for default_arg_name, default_arg_val in fabric_args.items():
            arg = Parser.Parser.get_named_argument_from_node(unpacked_args, default_arg_name)
            if (not arg is None) and (arg.value[0].type != ValueTypes.NULL):
                arg = arg.value
                if not isinstance(default_arg_val, list) and len(arg) > 1:
                    Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None, comment=t.get("error.parser_error.factory.got_more_than", default_arg_name, kind, len(arg)))
                elif isinstance(default_arg_val, list):
                    arg_val_type = default_arg_val[0]
                else:
                    arg_val_type = default_arg_val
                chunk: Value
                for chunk in arg:
                    if not arg_val_type is any:
                        if not chunk.kind == arg_val_type:
                            Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
                                  comment=t.get("error.parser_error.factory.another_value_type", default_arg_name, kind,
                                        arg_val_type, chunk.kind))
                args_entry[default_arg_name] = arg
            else:
                if not default_arg_name in fabric_requirements:
                    args_entry[default_arg_name] = None
                else:
                    Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
                          comment=t.get("error.parser_error.factory.required_argument_expected", default_arg_name, kind))


        self.value = fabric_handler(args_entry.copy())


    @staticmethod
    def itemValue(value: dict) -> dict:

        _id:list[Value] = value.get("id")
        if not _id is None:
            _id:str = _id[0].value
            value["id"] = _id if not _id.startswith("§r") else _id.replace("§r", "", 1)
        else:
            value["id"] = "air"

        count:list[Value] = value.get("count")
        if not count is None:
            count:int = int(count[0].value)
            if count < 0:
                count: int = 1
            elif count > 64:
                count: int = 64
            value["count"] = count
        else:
            value["count"] = 1

        damage: list[Value] = value.get("damage")
        if not damage is None:
            damage: int = int(damage[0].value)
            if damage < 0:
                damage: int = 0
            value["damage"] = damage

        name:list[Value] = value.get("name")
        if not name is None:
            name:str = name[0].value
            value["name"] = name

        lore:list = value.get("lore")
        if not lore is None:
            i:Value
            value["lore"] = [i.value for i in lore]
        return value

    @staticmethod
    def locationValue(value: dict) -> dict:
        for k,v in value.items():
            if v is None:
                value[k] = 0.0
            else:
                v = float(v[0].value)
                if k == "yaw":
                    if v < 0:
                        v = 0
                    elif v > 360:
                        v = v % 360
                elif k == "pitch":
                    if v < -90:
                        v = -90
                    elif v > 90:
                        v = 90
                value[k] = float(v)

        return value

    @staticmethod
    def vectorValue(value:dict) -> dict:
        for k,v in value.items():
            if v is None:
                value[k] = 0.0
            else:
                v = float(v[0].value)
                value[k] = v
        return value

    @staticmethod
    def gameValue(value:dict) -> dict:
        name: str = value["value"][0].value
        if name.startswith("§r"):
            name = name.replace("§r", "", 1)
        selection: str = value.get("selection")
        if selection is None:
            selection = "CURRENT"
        else:
            selection = selection[0].value.replace("§r", "", 1)
            selection = Value.getFromCustom(selection, "GAME_VALUE_SELECTIONS")
        value["value"] = Value.getFromCustom(name, "GAME_VALUES")
        value["selection"] = selection
        return value
    
    @staticmethod
    def particleValue(value: dict) -> dict:
        name:str = value["particle"][0].value
        if name.startswith("§r"):
            name = name.replace("§r", "", 1)
        value["particle"] = Value.getFromCustom(name, "PARTICLES")
        return value
    
    @staticmethod
    def potionValue(value: dict) -> dict:
        name: str = value["potion"][0].value
        if name.startswith("§r"):
            name = name.replace("§r", "", 1)
        value["potion"] = Value.getFromCustom(name, "POTION_EFFECTS")
        
        duration:list[Value] = value.get("duration")
        if not duration is None:
            value["duration"] = duration[0].value
        else:
            value["duration"] = 1200
        
        level: list[Value] = value.get("level")
        if not level is None:
            value["level"] = int(level[0].value)
        else:
            value["level"] = 0
        
        return value

    def __str__(self):
        return "Value({0}:{1} = '{2}')".format(self.type, self.kind, self.value)

    def __repr__(self):
        return self.__str__()

fabrics = \
{
    "ITEM": {
        "handler": Value.itemValue,
        "args": {
            "id": ValueTypes.TEXT,
            "name": ValueTypes.TEXT,
            "lore": [any],
            "count": ValueTypes.NUMBER,
            "damage": ValueTypes.NUMBER
        },
        "required": []
    },
    "LOCATION": {
        "handler": Value.locationValue,
        "args": {
            "x": ValueTypes.NUMBER,
            "y": ValueTypes.NUMBER,
            "z": ValueTypes.NUMBER,
            "yaw": ValueTypes.NUMBER,
            "pitch": ValueTypes.NUMBER
        },
        "required": ["x", "y", "z"]
    },
    "VECTOR": {
        "handler": Value.vectorValue,
        "args": {
            "x": ValueTypes.NUMBER,
            "y": ValueTypes.NUMBER,
            "z": ValueTypes.NUMBER
        },
        "required": ["x", "y", "z"]
    },
    "GAME_VALUE": {
        "handler": Value.gameValue,
        "args": {
            "value": any,
            "selection": ValueTypes.TEXT
        },
        "required": ["value"]
    },
    "PARTICLE": {
        "handler": Value.particleValue,
        "args": {
            "particle": ValueTypes.TEXT,
        },
        "required": ["particle"]
    },
    "POTION": {
        "handler": Value.potionValue,
        "args": {
            "potion": ValueTypes.TEXT,
            "duration": ValueTypes.NUMBER,
            "level": ValueTypes.NUMBER
        },
        "required": ["potion"]
    }
}

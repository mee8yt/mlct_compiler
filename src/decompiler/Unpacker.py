import json
import re
import sys

from Config import lang
from src.decompiler.Token import Token
from src.decompiler.Lexer import Lexer as Tokens


class Unpacker:
    """Класс распаковывает скомпилированный вариант кода, переводя его в токены"""
    
    def __init__(self, content):
        self.content = json.loads(content)
        self.tokens = []
        
        self.line = 1
        self.block = 0
    
    def tokenize(self):
        isActivatorPlaced = False
        content_len = len(self.content)
        while content_len > self.line:
            self.line += 1
            line = self.content[self.line - 1]
            level = 0
            for block in line:
                self.block += 1
                if self.block > 1:
                    self.addToken(Tokens.NEW_LINE)
                handler = lang.handlers[block["handler"]] if block["type"] == "block" else {"type": "GLOBAL_COMMENT"}
                if handler["type"] != "GLOBAL_COMMENT":
                    if block["level"] < level:
                        while block["level"] < level:
                            level -= 1
                            self.addToken(Tokens.CLOSE_CONDITION_LEVEL)
                            self.addToken(Tokens.INDENT)
                            self.addToken(Tokens.CLOSE_BRACKET)
                            self.addToken(Tokens.NEW_LINE)
                self.addToken(Tokens.INDENT)
                # Обработка активаторов
                if handler["type"] == "activator" and not isActivatorPlaced:
                    isActivatorPlaced = True
                    self.addToken(Tokens.CODE, handler["customName"])
                    self.addToken(Tokens.OPEN_PARENT)
                    activator_variant = lang.variants[block["variant"]]["customName"] if block["handler"] not in [
                        "FUNCTION", "LOOP"] else block["variant"]
                    variant_token = Tokens.CODE if re.fullmatch("[a-zA-Z0-9_]+",
                                                                block["variant"]) else Tokens.PLAIN_VARIABLE
                    self.addToken(variant_token, activator_variant)
                    if block["handler"] == "LOOP":
                        delay = block["delay"]
                        self.addToken(Tokens.COMMA)
                        self.addToken(Tokens.SPACE)
                        self.addToken(Tokens.NUMBER, str(delay))
                    elif block["handler"] == "WORLD_EVENT" and block["variant"] == "RECEIVE_DATA":
                        channel = block["channel"]
                        self.addToken(Tokens.COMMA)
                        self.addToken(Tokens.SPACE)
                        self.addToken(Tokens.PLAIN_VARIABLE, str(channel))
                    self.addToken(Tokens.CLOSE_PARENT)
                    self.addToken(Tokens.SPACE)
                    self.addToken(Tokens.OPEN_BRACKET)
                    self.addToken(Tokens.OPEN_LINE)
                # Обработка действий и условий
                handler: dict
                if handler["type"] in ["action", "condition"] and isActivatorPlaced:
                    if block.get("handler") == "ELSE" and block.get("nest"):
                        self.addToken(Tokens.CODE, "elif")
                        self.addToken(Tokens.SPACE)
                        nest_handler = lang.handlers[block.get("nest_handler")]["customName"]
                        nest_variant = lang.variants[block.get("nest_variant")]["customName"]
                        self.addToken(Tokens.CODE, nest_handler)
                        self.addToken(Tokens.DOT)
                        self.addToken(Tokens.CODE, nest_variant)
                    else:
                        self.addToken(Tokens.CODE, handler["customName"])
                    if block.get("variant") is not None:
                        self.addToken(Tokens.DOT)
                        is_nest = block.get("nest", False)
                        # определение пути
                        # select.object.handler.variant
                        if is_nest:
                            variant = lang.variants[block["variant"]]["customName"]
                            nest_handler = lang.handlers[block.get("nest_handler")]["customName"]
                            nest_variant = lang.variants[block.get("nest_variant")]["customName"]
                            self.addToken(Tokens.CODE, variant)
                            self.addToken(Tokens.DOT)
                            self.addToken(Tokens.CODE, nest_handler)
                            self.addToken(Tokens.DOT)
                            self.addToken(Tokens.CODE, nest_variant)
                        # handler.variant
                        else:
                            variant = lang.variants[block["variant"]]["customName"]
                            self.addToken(Tokens.CODE, variant)
                    # <all> <default>
                    blockSelector = block.get("selector")
                    if blockSelector is not None:
                        blockSelector = self.getFromCustom(blockSelector, "BRACE_PARAMS")
                        self.addToken(Tokens.OPEN_BRACE)
                        self.addToken(Tokens.CODE, blockSelector)
                        self.addToken(Tokens.CLOSE_BRACE)
                    # <not>
                    blockConditionReverse = block.get("condition_reverse")
                    if blockConditionReverse is not None:
                        blockConditionReverse = self.getFromCustom("CONDITION_REVERSE", "BRACE_PARAMS")
                        self.addToken(Tokens.OPEN_BRACE)
                        self.addToken(Tokens.CODE, blockConditionReverse)
                        self.addToken(Tokens.CLOSE_BRACE)
                    # (args=values)
                    args = block.get("args")
                    if args is not None:
                        self.addToken(Tokens.OPEN_PARENT)
                        for key, val in args.items():
                            self.addToken(Tokens.CODE, key)
                            self.addToken(Tokens.SET)
                            isSwitch = isinstance(val, int)
                            if not isSwitch:
                                if len(val) >= 2:
                                    self.addToken(Tokens.OPEN_LIST)
                                for arg in val:
                                    if arg.get("subtype") in ["STRING", "TEXT_COMPONENT", "NUMBER", "VARIABLE", "ARRAY"]:
                                        arg = self.convertValue(arg)
                                        if arg.get("shell") is not None:
                                            self.addToken(token=arg.get("shell"))
                                        self.addToken(token=arg.get("value"))
                                    elif arg.get("subtype") in ["ITEM", "LOCATION", "VECTOR", "GAME_VALUE",
                                                                  "PARTICLE", "POTION"]:
                                        self.convertFactory(arg)
                                    self.addToken(Tokens.COMMA)
                                    self.addToken(Tokens.SPACE)
                                del self.tokens[-2:]  # удаляем 2 последних токена, это запятая и пробел
                                if len(val) >= 2:
                                    self.addToken(Tokens.CLOSE_LIST)
                            else:
                                self.addToken(Tokens.NUMBER, val)
                            self.addToken(Tokens.COMMA)
                            self.addToken(Tokens.SPACE)
                        del self.tokens[-2:]  # удаляем 2 последних токена, это запятая и пробел
                        self.addToken(Tokens.CLOSE_PARENT)
                    # ; или {
                    if handler["type"] == "action":
                        self.addToken(Tokens.SEMICOLON)
                    elif handler["type"] == "condition":
                        self.addToken(Tokens.SPACE)
                        self.addToken(Tokens.OPEN_BRACKET)
                        self.addToken(Tokens.OPEN_CONDITION_LEVEL)
                        level += 1
                # Обработка глобальных комментариев
                if handler["type"] == "GLOBAL_COMMENT" and block["type"] == "comment" and isActivatorPlaced:
                    comment = self.getFromCustom("GLOBAL_COMMENT", "CODE_NAMES")
                    self.addToken(Tokens.CODE, comment)
                    self.addToken(Tokens.OPEN_PARENT)
                    if block["args"] is not None:
                        for arg in block["args"]:
                            if isinstance(arg, int):
                                self.addToken(Tokens.NUMBER, arg)
                            else:
                                self.addToken(Tokens.STRING, arg)
                            self.addToken(Tokens.COMMA)
                            self.addToken(Tokens.SPACE)
                        del self.tokens[-2:]
                        self.addToken(Tokens.CLOSE_PARENT)
                        self.addToken(Tokens.SEMICOLON)
            # Закрытие линии кода
            while level >= 1:
                level -= 1
                self.addToken(Tokens.NEW_LINE)
                self.addToken(Tokens.CLOSE_CONDITION_LEVEL)
                self.addToken(Tokens.INDENT)
                self.addToken(Tokens.CLOSE_BRACKET)
                self.addToken(Tokens.NEW_LINE)
            isActivatorPlaced = False
            self.addToken(Tokens.NEW_LINE)
            self.addToken(Tokens.CLOSE_BRACKET)
            self.addToken(Tokens.CLOSE_LINE)
            self.addToken(Tokens.NEW_LINE)
        
        return self.tokens
    
    def getVariant(self, handler):
        pass
    
    def addToken(self, _type=None, value=None, token=None) -> Token:
        """
        Функция создаёт запись токена и возвращает его
        Если значение не указано, то оно заимствуется из типа токена
        Если тип не указан - берётся token

        :param _type: Тип токена
        :param value: Значение
        :param token: Токен
        """
        if _type is not None:
            if value is None:
                value = _type
            result = Token(_type, value)
        elif isinstance(token, Token):
            result = token
        self.tokens.append(result)
        return result
    
    def getFromCustom(self, name, section):
        """Возвращает ключ по значению name из section в custom"""
        self.null()
        try:
            return next((key for key, val in lang.custom[section].items() if val == name))
        except StopIteration:
            sys.exit("unknown name " + name + " at section " + section)
    
    def convertValue(self, arg: dict) -> dict | int | None:
        self.null()
        if arg["type"] == "switch":
            return arg["value"]
        elif arg["type"] == "value":
            shell = None
            match arg["subtype"]:
                case "NUMBER":
                    token = Tokens.NUMBER
                    value = arg["value"]
                case "STRING":
                    token = Tokens.STRING
                    if arg["value"].startswith("§r"):
                        value = arg["value"][2:].replace("§", "&")
                    else:
                        shell = self.getFromCustom("COLORLESS", "TEXT_SHELLS")
                        value = arg["value"]
                case "TEXT_COMPONENT":
                    token = Tokens.STRING
                    shell = self.getFromCustom("TEXT_COMPONENT", "TEXT_SHELLS")
                    value = arg["value"][2:].replace("§", "&")
                case "VARIABLE":
                    token = Tokens.PLAIN_VARIABLE
                    value = arg["value"]
                    if arg.get("saved"):
                        shell = self.getFromCustom("SAVED_VARIABLE", "VARIABLE_SHELLS")
                case "ARRAY":
                    shell = self.getFromCustom("ARRAY", "VARIABLE_SHELLS")
                    if arg["value"].endswith(" ⎘"):
                        shell = self.getFromCustom("SAVED_ARRAY", "VARIABLE_SHELLS")
                    token = Tokens.PLAIN_VARIABLE
                    value = arg["value"].replace(" ⎘", "")
                case _:
                    sys.exit("Unknown arg type " + arg["subtype"])
            
            value = Token(token, value)
            if shell is not None:
                shell = Token(Tokens.CODE, shell)
            res = {
                "value": value,
                "shell": shell
            }
            return res
        return
    
    def convertFactory(self, value: dict):
        def placePrimitive(_v):
            if isinstance(_v, int) or isinstance(_v, float):
                self.addToken(Tokens.NUMBER, str(_v))
            elif isinstance(_v, str):
                if not _v.startswith("§r"):
                    self.addToken(Tokens.CODE, self.getFromCustom("COLORLESS", "TEXT_SHELLS"))
                self.addToken(Tokens.STRING, _v)
        
        kind_orig = value["subtype"]
        kind = self.getFromCustom(kind_orig, "VALUE_FABRICS")
        self.addToken(Tokens.CODE, kind)
        self.addToken(Tokens.OPEN_PARENT)
        for k, v in value.get("value").items():
            if not v is None:
                self.addToken(Tokens.CODE, k)
                self.addToken(Tokens.SET)
                
                if (kind_orig == "POTION") and (k == "potion"):
                    name = self.getFromCustom(v, "POTION_EFFECTS")
                    placePrimitive(name)
                elif (kind_orig == "GAME_VALUE") and (k == "value"):
                    name = self.getFromCustom(v, "GAME_VALUES")
                    placePrimitive(name)
                elif (kind_orig == "PARTICLE") and (k == "particle"):
                    name = self.getFromCustom(v, "PARTICLES")
                    placePrimitive(name)
                # обычные аргументы
                else:
                    if isinstance(v, list):
                        if len(v) > 1:
                            self.addToken(Tokens.OPEN_LIST)
                            for embed in v:
                                placePrimitive(embed)
                                self.addToken(Tokens.COMMA)
                                self.addToken(Tokens.SPACE)
                            del self.tokens[-2:]
                            self.addToken(Tokens.CLOSE_LIST)
                        else:
                            v = v[0]
                    if not isinstance(v, list):
                        placePrimitive(v)
                self.addToken(Tokens.COMMA)
                self.addToken(Tokens.SPACE)
        
        del self.tokens[-2:]
        self.addToken(Tokens.CLOSE_PARENT)
    
    def null(self):
        self.line += 0

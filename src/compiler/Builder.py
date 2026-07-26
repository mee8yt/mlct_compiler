from typing import Any

from src.compiler.Node import Node
from src.compiler.Unit import Unit
from src.compiler.Token import Token
from src.compiler.Value import Value
from src.compiler.NodeTokens import NodeTokens
from src.compiler.ValueTypes import ValueTypes
from src.utils.ErrorUtil import Error
from src.utils.ErrorTypes import ErrorTypes as e
from src.utils.TranslateUtil import Translator as t
from Config import lang

class Builder:
    def __init__(self, nodes: list[Node], filename: str):
        self.nodes = nodes
        self.filename = filename
        self.index = 0
        self.len = len(self.nodes)
        # [print(node) for node in nodes]
        self.reduced = []
        self.result = []

        if len(nodes) == 0:
            Error(e.ERROR, e.BUILD_ERROR, e.FILE_EMPTY, filename)


    def build(self):
        event = False
        level = 0

        node = self.get()
        while node.type != NodeTokens.EOF:
            if node.type == NodeTokens.ACTIVATOR and not event:
                event = True
                if isinstance(node.other, dict) and len(node.other) != 0:
                    if list(node.other.keys())[0] == "channel":
                        self.addUnit(Unit(node.type, node.variant, node.value, None, None, level, **node.other))
                    elif list(node.other.keys())[0] == "delay":
                        self.addUnit(Unit(node.type, node.variant, node.value, None, None, level, **node.other))
                else:
                    self.addUnit(Unit(node.type, node.variant, node.value, None, None, level))
                self.next()
                if self.getAccess(NodeTokens.OPEN_LINE):
                    level = 0
                else:
                    Error(e.ERROR, e.BUILD_ERROR, e.STATEMENT_ERROR, node.variant, comment=t.get("error.builder_error.statement_error.activator_level"), crashContent=self.reduced)

            elif event:
                if self.getAccess(NodeTokens.ACTION):
                    action = Unit(node.type, node.variant, node.value, None, None, level, **node.other)
                    _next = self.next()
                    if _next.type == NodeTokens.BRACE_VALUE:
                        brace = []
                        while self.getAccess(NodeTokens.BRACE_VALUE):
                            brace.append(_next.value)
                            _next = self.next()
                        action.brace = brace.copy()
                    if _next.type == NodeTokens.ARGUMENT:
                        args = {}
                        while self.getAccess(NodeTokens.ARGUMENT):
                            argName = _next.variant
                            argValue = _next.value
                            args[argName] = argValue
                            _next = self.next()
                        self.getAccess(NodeTokens.CLOSE_ACTION)
                        action.args = args
                    self.addUnit(action)
                elif self.getAccess(NodeTokens.GLOBAL_COMMENT):
                    unit = Unit(node.type, "GLOBAL_COMMENT", node.variant, args={"values": node.value})
                    self.addUnit(unit)
                elif self.getAccess(NodeTokens.OPEN_CONDITION_LEVEL):
                    level += 1
                elif self.getAccess(NodeTokens.CLOSE_CONDITION_LEVEL):
                    level -= 1
                elif self.getAccess(NodeTokens.CLOSE_LINE):
                    event = False
                else:
                    Error(e.ERROR, e.BUILD_ERROR, e.STATEMENT_ERROR, node, comment=t.get("error.builder_error.statement_error.cant_use_as_block"), crashContent=self.reduced)

            node = self.next()

    def generate(self):
        # [print(i) for i in self.reduced]
        self.index = 0
        self.len = len(self.reduced)
        actionStack = []
        while self.index < self.len:
            unit = self.reduced[self.index]
            if unit.type == "ACTIVATOR":
                if len(actionStack) != 0:
                    self.result.append(actionStack)
                    actionStack = []
            block = {
                "handler": unit.handler,
                "variant": unit.variant,
                "level": unit.level,
            }
            if unit.variant == "":
                block.pop("variant")
            if unit.brace is not None:
                for param in unit.brace:
                    if param == "CONDITION_REVERSE":
                        block["condition_reverse"] = True
                    else:
                        block["selector"] = param
            if unit.other is not None:
                for param in unit.other.items():
                    key = param[0]
                    val = param[1]
                    block[key] = val

            if unit.args is not None and unit.type != "GLOBAL_COMMENT":
                argValue: Any
                args = {}
                argsDefault = self.getVariantArgs(unit.variant) if not unit.other.setdefault("nest", False) else self.getVariantArgs(unit.other["nest_variant"])
                for key, arg in unit.args.items():
                    argAction = argsDefault[key]
                    if argAction["type"] == "value":
                        maxArgs = argAction.get("max", 1)
                        if not(0 <= len(arg) <= maxArgs):
                            Error(e.ERROR, e.BUILD_ERROR, e.ARGUMENT_ERROR, key, comment=t.get("error.build_error.argument_error.so_many_values", key, unit.handler, unit.variant, len(arg), maxArgs), crashContent=self.reduced+self.result)
                        else:
                            argValue: list = []
                            for val in arg:
                                if isinstance(val, Value):
                                    if val.type != ValueTypes.NULL:
                                        value = {"type": "value", "subtype": val.kind, "value": val.value}
                                        if val.kind == ValueTypes.VARIABLE and val.saved:
                                            value["saved"] = True
                                    else:
                                        value = None
                                else:
                                    value = None
                                argValue.append(value)
                        if argValue.__contains__(None): argValue.remove(None)
                        if len(argValue) != 0:
                            args[key] = argValue
                    elif argAction["type"] == "switch":
                        if arg[0].value == ValueTypes.NUMBER:
                            try:
                                argValue: int = int(arg[0].value)
                            except ValueError:
                                Error(e.ERROR, e.BUILD_ERROR, e.VALUE_ERROR, arg, comment=t.get("error.build_error.argument_error.must_be_num", arg[0].value, key), crashContent=self.reduced+self.result)
                            if len(arg) > 1:
                                Error(e.WARNING, e.BUILD_ERROR, e.ARGUMENT_ERROR, arg,
                                      comment=t.get("error.build_error.argument_error.so_many_values", key, unit.handler, unit.variant, len(arg), 1), crashContent=self.reduced+self.result)
                        elif arg[0].kind in [ValueTypes.TEXT, ValueTypes.VARIABLE]:
                            argValue: None = None
                            arg[0].value = arg[0].value.lower().replace("§r", "")
                            argSwitchStatuses: list = argAction.get("states")
                            try:
                                for i, v in enumerate(argSwitchStatuses):
                                    if isinstance(v, str):
                                        if v == arg[0].value:
                                            argValue: int = i
                                            break
                                    elif isinstance(v, list):
                                        if arg[0].value in v:
                                            argValue: int = i
                                            break
                                if argValue is None:
                                    raise ValueError
                            except ValueError:
                                Error(e.ERROR, e.BUILD_ERROR, e.VALUE_ERROR, arg,
                                      comment=t.get("error.build_error.argument_error.unknown_switch_state", key, arg[0].value,),
                                      crashContent=self.reduced + self.result)
                            args[key] = {
                                "type": "switch",
                                "value": argValue
                            }
                    else:
                        Error(e.ERROR, e.BUILD_ERROR, e.BUILD_ERROR, None, crashContent=self.reduced+self.result)
                if len(args) != 0:
                    block["args"] = args

            if unit.args is not None and unit.type == "GLOBAL_COMMENT":
                block = {
                    "type": "comment",
                    "title": unit.variant,
                    "args": unit.args["values"]
                }
            actionStack.append(block)



            self.index += 1

        self.result.append(actionStack)
        return self.result

    def get(self, relative_index=0):
        index = relative_index + self.index
        if self.len <= index:
            EOF = NodeTokens.EOF
            return Token(EOF, EOF)
        return self.nodes[index]

    def next(self):
        self.index += 1
        return self.get()

    def addUnit(self, unit: Unit):
        self.reduced.append(unit)

    def getAccess(self, *types):
        elem = self.get()
        for _type in types:
            if elem.type == _type:
                return True
        return False

    def null(self):
        self.index += 0

    def getVariantArgs(self, variant):
        self.index += 0
        variant = lang.variants[variant]
        if "args" in variant:
            args = variant["args"]
        elif "parent" in variant:
            parent = lang.variants[variant["parent"]]
            args = parent["args"]
        else:
            return {}

        return args

    def unpackArgs(self, args):
        self.null()
        pack = {}
        for arg, val in args.items():
            pack[arg] = arg
            if "aliases" in val:
                for alias in val["aliases"]:
                    pack[alias] = arg
        return pack
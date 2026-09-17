from typing import Any

from Config import *
from src.compiler.Exceptions import *
from src.compiler.Lexer import Lexer
from src.compiler.LexerTokens import LexerTokens as TokensL
from src.compiler.Node import Node
from src.compiler.NodeTokens import NodeTokens as Tokens
from src.compiler.Token import Token
from src.compiler.Value import Value
from src.compiler.ValueTypes import ValueTypes
from src.utils.ErrorTypes import ErrorTypes as e
from src.utils.ErrorUtil import Error
from src.utils.TranslateUtil import Translator as t

from copy import deepcopy as copy

class Parser:
	constants: dict = {}

	def __init__(self, tokens, mainModule):
		self.instance = Parser
		self.tokens = tokens
		self.importedModules = [mainModule]

		self.index = 0
		self.len = len(tokens)
		Parser.constants = self.loadEnv()

		self.nodes = []
		# self.loaded_inline_functions = {
		#     "test": [Node(Tokens.ACTION)]
		# }

	def parse(self):
		level = 0
		isActivatorPlaced = False
		isInlineFunctionStatement = False
		isReturnableValue = False
		isElifProcessing = False
		returnableValue: Node
		token = self.next()
		while token.type != Tokens.EOF:
			# Загрузка активатора
			isCodeExpression = token.value in [*lang.custom["CODE_NAMES"].keys()]
			if (isActivatorPlaced is False) and (not isCodeExpression) and (token.type == TokensL.CODE):
				isActivatorPlaced = True
				ActivatorHandlerCustomName = self.get().value
				handler = self.getHandlerByCustomName(ActivatorHandlerCustomName)
				handlerOrigName = handler[0]
				handlerData = handler[1]
				if handlerData['type'] == "activator":
					self.eat(TokensL.CODE)
					self.eat(TokensL.OPEN_PARENT)
					self.eat(TokensL.CODE, TokensL.PLAIN_VARIABLE)
					self.index -= 1
					if handlerOrigName in ["LOOP", "FUNCTION"]:
						activatorVariantName = self.get().value
						activatorVariant = activatorVariantName
						node = Node(Tokens.ACTIVATOR, handlerOrigName, activatorVariant)
						if self.get(2).type == TokensL.NUMBER and handlerOrigName == "LOOP":
							self.eat(TokensL.PLAIN_VARIABLE, TokensL.CODE)
							handler_loopDelay = self.next().value
							node = Node(Tokens.ACTIVATOR, handlerOrigName, activatorVariant, delay=handler_loopDelay)
					else:
						activatorVariantName = self.get().value
						activatorVariant = self.getVariantByCustomName(handlerOrigName, activatorVariantName)
						activatorVariant = activatorVariant[0]
						node = Node(Tokens.ACTIVATOR, handlerOrigName, activatorVariant)
						if (self.get(2).type in [TokensL.PLAIN_VARIABLE, TokensL.STRING, TokensL.CODE] and handlerOrigName == "WORLD_EVENT" and activatorVariant == "RECEIVE_DATA"):
							self.eat(TokensL.PLAIN_VARIABLE, TokensL.CODE)
							handler_gameEventChannel = self.next().value
							node = Node(Tokens.ACTIVATOR, handlerOrigName, activatorVariant, channel=handler_gameEventChannel)
					self.next()
					self.eat(TokensL.CLOSE_PARENT)
					self.eat(TokensL.OPEN_BRACKET)
					self.nodes.append(node)
					self.nodes.append(Node(Tokens.OPEN_LINE, Tokens.OPEN_LINE))
					self.index -= 1
				else:
					Error(e.ERROR, e.PARSE_ERROR, e.POSITION_ERROR, self.get().value,
						  comment=t.get("error.parser_error.block_is_not_activator", self.get().value),
						  crashContent=self.nodes)

			# Загрузка действия/условия
			elif token.type == TokensL.CODE and (not isCodeExpression or self.get(1).type == TokensL.DOT):
				paths = self.checkPath()
				path, pathLang, pathObjects, otherData = paths
				# "введённый путь" path
				# "языковой путь" pathLang
				# "предметы путя" pathObjects
				# "доп. данные блока" otherData
				handler = pathObjects[0]
				try:
					assert handler["type"] in ["action", "condition"]
				except AssertionError:
					Error(e.ERROR, e.PARSE_ERROR, e.POSITION_ERROR, handler["customName"], comment=t.get("error.parser_error.block_not_action_condition", handler["customName"]), crashContent=self.nodes)
				handlerName = pathLang[0]
				nested = False
				nest_handler = None
				nest_variant = None
				if len(path) == 2:
					variantName = pathLang[1]
					variant: dict = pathObjects[1]
				elif len(path) > 2:
					variantName = pathLang[1]
					variant: dict = pathObjects[1]
					nested = True
				else:                           # В основном актуально для "ELSE"
					variantName = None
					variant: None = None
				if not isElifProcessing:
					node = Node(Tokens.ACTION, handlerName, variantName, **otherData)
				else:
					node = Node(Tokens.ACTION, "ELSE", None, nest_handler=handlerName, nest_variant=variantName, nest=True)
					# здесь nested не нужен, тк управление уже не у блока ELSE, а у птенца
				self.nodes.append(node)
				_next = self.get()
				if _next.type == TokensL.OPEN_BRACE:                             # Загрузка аргументов из <...>
					braceArgs = self.loadBraceArgs()
					for arg in braceArgs:
						try:
							arg = lang.custom["BRACE_PARAMS"][arg]
						except KeyError:
							Error(e.ERROR, e.PARSE_ERROR, e.POSITION_ERROR, variant["customName"], comment=t.get("error.parser_error.unknown_block_params", arg),crashContent=self.nodes)
						else:
							try:
								assert arg in lang.custom["BRACE_SUPPORTS"][handlerName]
							except (KeyError, AssertionError):
								Error(e.WARNING, e.PARSE_ERROR, e.POSITION_ERROR, variant["customName"],
								      comment=t.get("error.parser_error.unknown_block_params", arg),
								      crashContent=self.nodes)
							else:
								self.nodes.append(Node(Tokens.BRACE_VALUE, value=arg))
					_next: Token = self.get()
				# Разбор аргументов из (...)
				if _next.type == TokensL.OPEN_PARENT and self.get(1).type != TokensL.CLOSE_PARENT:
					variant_args = self.getVariantArgs(variant) if not nested else self.getVariantArgs(pathObjects[3])
					if len(variant_args) != 0:
						argsAll = self.getArgsAliases(variant_args)
						argsNames = list({key: None for key, val in variant_args.items()}.keys())
					self.next()
					args = self.parseArgs(Token(TokensL.CLOSE_PARENT, None))
					if isReturnableValue:
						if variant.__contains__("return"):
							argsNames.remove(variant.get("return"))
						else:
							#TODO
							Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None)
					try:
						args = self.instance.toNameArgs(args, argsNames, argsAll)
					except KeyError as ex:
						Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, ex.args[0], comment=t.get("error.parser_error.argument.unknown", ex.args[0], handler["customName"], variant["customName"]), crashContent=self.nodes)
					except SoManyArgsError:
						Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
							  comment=t.get("error.parser_error.argument.so_many_args", handler["customName"],
											variant["customName"]), crashContent=self.nodes)
					except ArgAlreadyNamed as ex:
						Error(e.ERROR, e.PARSE_ERROR, e.ARGUMENT_ERROR, None,
							  comment=t.get("error.parser_error.argument.already_named", ex.args[0], ex.args[1], handler["customName"],
											variant["customName"]), crashContent=self.nodes)
					args = self.unpackArgs(args)
					if isReturnableValue:
						isReturnableValue = False
						args.append(returnableValue)
					# [print(i) for i in args]
					[self.nodes.append(i) for i in args]
					self.next()
					self.eat(TokensL.SEMICOLON, TokensL.OPEN_BRACKET)
					self.index -= 1
				else:
					if self.get().type == TokensL.OPEN_PARENT and self.get(1).type == TokensL.CLOSE_PARENT:
						self.eat(TokensL.OPEN_PARENT)
						self.eat(TokensL.CLOSE_PARENT)
				self.nodes.append(Node(Tokens.CLOSE_ACTION))
				if handler["type"] == "condition":
					self.nodes.append(Node(Tokens.OPEN_CONDITION_LEVEL))
					self.eat(TokensL.OPEN_BRACKET)
					self.index -= 1
					level += 1
				elif handler["type"] == "action":
					self.eat(TokensL.SEMICOLON)
					self.index -= 1
				if isElifProcessing:
					if handler["type"] == "condition":
						isElifProcessing = False
					else:
						Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, f"{handler["customName"]}.{variant["customName"]}", handler["customName"])

			# Загрузка вне-блочных выражений
			elif token.type == TokensL.CODE and isCodeExpression:
				expression = lang.custom["CODE_NAMES"][token.value]
				self.eat(TokensL.CODE)

				match expression:
					# Загрузка var `abc` = Any;
					case "CREATE_VARIABLE":
						if isActivatorPlaced:
							shell = None
							if self.get().type == TokensL.CODE and self.get(1).type == TokensL.PLAIN_VARIABLE:
								shell = self.get().value
								self.eat(TokensL.CODE)
								var = self.get()
								self.eat(TokensL.PLAIN_VARIABLE)
							elif self.get().type == TokensL.CODE and self.get(1).type == TokensL.SET:
								var = Token(TokensL.PLAIN_VARIABLE, self.get(0).value)
								self.eat(TokensL.CODE)
							else:
								var = self.get(0)
								self.eat(TokensL.PLAIN_VARIABLE)
							var = Value(ValueTypes.PRIMITIVE, shell=shell, token=var)
							varNode = Node(Tokens.ARGUMENT, variant="variable", value=[var])
							self.eat(TokensL.SET)
							if self.get().type == TokensL.CODE and self.get(1).type == TokensL.DOT:
								isReturnableValue = True
								returnableValue = varNode
							else:
								# парсим аргумент так, чтобы получить только 1 элемент
								arg = self.unpackArgs(self.parseArgs(Token(TokensL.SEMICOLON))[:1])[0]
								arg.value = arg.value[:1]
								# "item" or "values": if val.type == ITEM => "item"; else => "values" # крч либо установить равно либо предмет
								match arg.value[0].kind:
									case ValueTypes.ITEM:
										self.nodes.append(Node(Tokens.ACTION, "VARIABLE_ACTION", "SET_ITEM_TO_VARIABLE"))
										arg.variant = "item"
									case _:
										self.nodes.append(Node(Tokens.ACTION, "VARIABLE_ACTION", "SET_VARIABLE"))
										arg.variant = "values"
								self.nodes.append(varNode)
								self.nodes.append(arg)
								self.nodes.append(Node(Tokens.CLOSE_ACTION))
								self.eat(TokensL.SEMICOLON)
							self.index -= 1
						else:
							Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, token.value, comment=t.get("error.parser_error.bad_expression_position.inside"), crashContent=self.nodes)

					case "CREATE_CONSTANT":
						if not isActivatorPlaced:
							const: list = []
							name = self.get().value
							self.eat(TokensL.CODE, TokensL.PLAIN_VARIABLE)
							self.eat(TokensL.SET)
							if not Parser.constants.__contains__(name):
								if self.get().type == TokensL.OPEN_LIST:
									token = self.next()
									while token.type != TokensL.CLOSE_LIST:
										if token.type == TokensL.COMMA:
											self.eat(TokensL.COMMA)
										const.append(self.parseValueStatement())
										token = self.next()
								else:
									parsed = self.parseValueStatement()
									if parsed.type == Tokens.ENUM:
										const = parsed.value
									else:
										const = [parsed]
								self.next()
								self.eat(TokensL.SEMICOLON)
								self.index -= 1
								Parser.constants[name] = Node(Tokens.ENUM, value=const)
							else:
								Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, self.get(-3).value, comment=t.get("error.parser_error.constant_already_exists", name), crashContent=self.nodes)
						else:
							Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, token.value,
								  comment=t.get("error.parser_error.bad_expression_position.outside"), crashContent=self.nodes)

					case "IMPORT_MODULE":
						if not isActivatorPlaced:
							moduleToken = self.get()
							self.eat(TokensL.CODE, TokensL.PLAIN_VARIABLE, TokensL.STRING)
							toEnd = False
							if self.get().type == TokensL.CODE:
								if lang.custom["CODE_NAMES"].__contains__(self.get().value):
									if lang.custom["CODE_NAMES"][self.get().value] == "LOAD_MODULE_TO_END":
										toEnd = True
										self.eat(TokensL.CODE)
							if moduleToken.type == TokensL.CODE:
								moduleName = moduleToken.value + ".mlct"
							else:
								moduleName = moduleToken.value
							self.eat(TokensL.SEMICOLON)
							self.index -= 1
							self.importModule(moduleName, toEnd)
						else:
							Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, token.value,
								  comment = t.get("error.parser_error.bad_expression_position.outside"), crashContent = self.nodes)

					case "GLOBAL_COMMENT":
						if not isActivatorPlaced:
							self.eat(TokensL.OPEN_PARENT)
							try:
								assert self.get().type == TokensL.STRING
							except AssertionError:
								Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, self.get().value,
									  comment=t.get("error.parser_error.expression.bad_comment"),
									  crashContent=self.nodes)
							commentName = self.get().value.replace("&", "§")
							values = []
							token = self.next()
							while token.type != TokensL.CLOSE_PARENT:
								self.eat(TokensL.NUMBER, TokensL.STRING, TokensL.COMMA)
								self.index -= 1
								if token.type == TokensL.NUMBER:
									values.append(int(token.value))
								elif token.type == TokensL.STRING:
									values.append(Value(ValueTypes.PRIMITIVE, token=token, shell=None).value)
								token = self.next()
							node = Node(Tokens.GLOBAL_COMMENT, commentName, values)
							self.nodes.append(node)
							self.eat(TokensL.CLOSE_PARENT)
							self.eat(TokensL.SEMICOLON)
							self.index -= 1
						else:
							Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, self.get(-1).value,
								  comment=t.get("error.parser_error.bad_expression_position.outside"),
								  crashContent=self.nodes)
					case "ELSE_IF":
						if isActivatorPlaced:
							isElifProcessing = True
							self.index -= 1
						else:
							Error(e.ERROR, e.PARSE_ERROR, e.EXPRESSION_ERROR, self.get(-1).value,
								  comment=t.get("error.parser_error.bad_expression_position.inside"),
								  crashContent=self.nodes)
					case "PASS":
						if isActivatorPlaced:
							self.eat(TokensL.SEMICOLON)
							self.index -= 1
						else:
							Error(e.WARNING, e.PARSE_ERROR, e.EXPRESSION_ERROR, self.get(-1).value,
								  comment=t.get("error.parser_error.bad_expression_position.inside"))



			# Закрытие скобки "}"
			elif token.type == TokensL.CLOSE_BRACKET and isActivatorPlaced:
				level -= 1
				if level >= 0:
					self.nodes.append(Node(Tokens.CLOSE_CONDITION_LEVEL))
					if isElifProcessing:
						isElifProcessing = False

				else:
					level = 0
					isActivatorPlaced = False
					if not isInlineFunctionStatement:
						self.nodes.append(Node(Tokens.CLOSE_LINE))

			token = self.next()

		if level != 0 or isActivatorPlaced:
			Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, self.get().value, comment=t.get("error.parser_error.levels_not_closed", ActivatorHandlerCustomName, activatorVariantName), crashContent=self.nodes)
		return self.nodes

	def get(self, relative_index=0):
		index = self.index + relative_index
		if index >= self.len:
			EOF = Tokens.EOF
			return Token(EOF, EOF)
		return self.tokens[index]

	def next(self) -> Token:
		self.index += 1
		return self.get()

	def eat(self, *types):
		value = self.get()
		for _type in types:
			if value.type == _type:
				return self.next()
		return Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, value.value,
					 comment=t.get("error.parser_error.expected_another_token",
								   str([i for i in types]).replace("[", "").replace("]", ""),
								   value.type, value.value),
					 crashContent=self.nodes)
	def loadBraceArgs(self):
		actionParams = []
		token = self.next()
		while token.type in [TokensL.OPEN_BRACE, TokensL.CLOSE_BRACE, TokensL.CODE] and \
			token.type not in [TokensL.OPEN_PARENT, TokensL.SEMICOLON, TokensL.EOF, TokensL.CLOSE_BRACKET]:
			if token.type == TokensL.CODE:
				actionParams.append(token.value)
			token = self.next()
		return actionParams

	def checkPath(self):
		token = self.get()
		pathSplit: list = []
		while token.type in [TokensL.CODE, TokensL.DOT]:
			if token.type == TokensL.CODE:
				pathSplit.append(token.value)
			token = self.next()
		path: list[str] = pathSplit

		# Обычный путь из двух элементов
		def processPath(path_process):
			result_original = []
			result_tokenized = []
			result_data = []

			result_original.append(path_process[0])
			thisHandler = self.getHandlerByCustomName(path_process[0])
			result_data.append(thisHandler[1])
			result_tokenized.append(thisHandler[0])
			if len(path_process) == 2 and thisHandler[1]:
				result_original.append(path_process[1])
				thisVariant = self.getVariantByCustomName(thisHandler[0], path_process[1])
				result_data.append(thisVariant[1])
				result_tokenized.append(thisVariant[0])

			return path_process, result_tokenized, result_data, {}

		handlerCustomName = path[0]
		handler = self.getHandlerByCustomName(handlerCustomName)
		handlerName = handler[0]
		if "SELECT_OBJECT" == handlerName:       # Обработка пути выборки
			if len(path) == 4:
				selectionVariant = self.getVariantByCustomName("SELECT_OBJECT", path[1])
				nestedHandler = self.getHandlerByCustomName(path[2])
				nestedVariant = self.getVariantByCustomName(nestedHandler[0], path[3])

				# selectionObject = lang.custom["SELECT_OBJECT_PATH_VARIANTS"][path[1]]  # Получаем второй элемент из языка (player -> PLAYER ...)
				# selectionConditionHandler = self.getHandlerByCustomName(path[2])
				# selectionConditionHandlerName = selectionConditionHandler[0]        # Получаем ориг имя хендлера условия (ifPlayer -> IF_PLAYER)
				# conditionVariantName = self.getVariantByCustomName(selectionConditionHandlerName, path[3])[0]  # Получаем вариант условия (nameEquals -> playerNameEquals)
				# selectionVariantName =  selectionConditionHandlerName + "_" + conditionVariantName      # Получаем развёрнутый путь из ключей (select.player.ifPlayer.nameEquals -> IF_PLAYER_PLAYER_NAME)
				# selectionVariant = lang.variants[selectionVariantName]         # Получаем кастом нейм развёрнутого ключа (IF_PLAYER_PLAYER_NAME_EQUALS -> playerNameEquals)
				selectionObject = {
					"nest": True,
					"nest_handler": nestedHandler[0],
					"nest_variant": nestedVariant[0],
				}
				pathObjects = [
					handler[1],
					selectionVariant[1],
					nestedHandler[1],
					nestedVariant[1],
				]
				if not nestedHandler[0] in lang.custom["SELECT_OBJECT_SUPPORTS_HANDLERS"][selectionVariant[0]]:
					Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, f"{pathSplit[0]}.{pathSplit[1]}.{pathSplit[2]}", pathObjects)
				return pathSplit, ["SELECT_OBJECT", selectionVariant[0]], pathObjects, selectionObject
			else:
				return processPath(path)
		else:
			return processPath(path)


	def getVariantArgs(self, variant):
		if "args" in variant:
			args = variant["args"]
		elif "parent" in variant:
			parent = lang.variants[variant["parent"]]
			parentHandler = parent["handler"]
			parentName = parent["customName"]
			parent = self.getVariantByCustomName(parentHandler, parentName)
			args = parent[1]["args"]
		else:
			return {}

		return args

	def getArgsAliases(self, args):
		self.null()
		pack = {}
		for arg, val in args.items():
			pack[arg] = arg
			if "aliases" in val:
				for alias in val["aliases"]:
					pack[alias] = arg
		return pack

	def getHandlerByCustomName(self, customName, throw_exception=False) -> list:
		self.null()
		try:
			return list(next(([key, value] for key, value in lang.handlers.items() if value["customName"] == customName)))
		except StopIteration as ex:
			if not throw_exception:
				Error(e.ERROR, e.PARSE_ERROR, e.NAME_DEFINE_ERROR, customName,
					  comment=t.get("error.parser_error.handler_not_found", customName), crashContent=self.nodes)
			else:
				raise ex

	def getVariantByCustomName(self, handler: str = None, name: str = None) -> list:
		self.null()
		try:
			if lang.custom["COMPATIBILITY"]["changed_variant_custom_name"].__contains__(handler) and \
					lang.custom["COMPATIBILITY"]["changed_variant_custom_name"][handler].__contains__(name):
				newname = lang.custom["COMPATIBILITY"]["changed_variant_custom_name"][handler][name]
				ret = list(next(([key, value] for key, value in lang.variants.items() if key == newname and handler == value["handler"])))
				Error(e.WARNING, e.PARSE_ERROR, e.NAME_DEPRECATED, None, name, ret[1]["customName"])
				return ret
			return list(next(([key,value] for key, value in lang.variants.items() if value["customName"] == name and handler == value["handler"])))
		except StopIteration:
			Error(e.ERROR, e.PARSE_ERROR, e.NAME_DEFINE_ERROR, name, comment=t.get("error.parser_error.variant_not_found", handler, name), crashContent=self.nodes)


	def loadEnv(self):
		"""ENV - константы среды разработки.

		Находятся в src\\\\assets\\\\Environment.json"""
		self.null()
		result: dict[str, Node] = {}

		def __parse_primitive__(_value):
			tokenType = getattr(TokensL, _value["token"])
			tokenValue = _value["value"]
			token = Token(tokenType, tokenValue)
			shell = _value["shell"]
			shell = Token(TokensL.CODE, shell)
			return Node(Tokens.PRIMITIVE_VALUE, value=token, shell=shell)

		def __parse_fabric__(_value):
			fabric_kind = _value["kind"]
			fabric_args: dict = _value["args"]
			nodes = []
			for k,v in fabric_args.items():
				arg = []
				if not isinstance(v, list):
					v = [v]
				else:
					v = [*v]
				for embed in v:
					arg.append(__parse_primitive__(embed))
				nodes.append(Node(Tokens.ARGUMENT, variant=k, value=arg))
			return Node(Tokens.FABRIC_VALUE, variant=fabric_kind, value=nodes)

		env = lang.env
		for key, val in env.items():
			if not isinstance(val, list):      # Если в env.txt передан не список, то образовать из этого список
				objects = [val]
			else:
				objects = [*val]
			doneObjects = []
			for obj in objects:
				value: Node
				if obj["type"] == "PRIMITIVE":
					value = __parse_primitive__(obj)
				elif obj["type"] == "FABRIC":
					value = __parse_fabric__(obj)
				doneObjects.append(value)
			result[key] = Node(Tokens.ENUM, value=doneObjects)
		return result

	def importModule(self, moduleName, toEnd):
		if self.importedModules.__contains__(moduleName):
			# position = self.importedModules.index(moduleName)
			# if position == 0:
			#     comment = t.get()
			# else:
			comment = t.get("error.parser_error.import.module_already_imported")
			Error(e.WARNING, e.PARSE_ERROR, e.MODULE_ERROR, moduleName, comment=comment)
		else:
			self.importedModules.append(moduleName)
			modulePath = path_current + "\\" + moduleName
			try:
				file = open(modulePath, "r", encoding="UTF-8")
			except FileNotFoundError:
				Error(e.ERROR, e.FILE_ERROR, e.FILE_ERROR, moduleName, comment=f"\"{modulePath}\"", crashContent=self.nodes)
			else:
				content = file.read()
			lexer = Lexer(content, moduleName)
			moduleTokens = lexer.tokenize()
			moduleTokens.pop(0)
			moduleTokens.pop(-1)
			if toEnd:
				self.tokens.pop(-1)
				self.tokens += moduleTokens
			else:
				self.next()
				self.tokens[self.index : self.index] = moduleTokens
				self.index -= 1
			self.len = len(self.tokens)

	def parseArgs(self, end_token: Token) -> list[Node]:
		result: list[Node] = []
		stack: list = []
		element_placed = False
		argName: None = None
		list_opened = False
		stack_is_ready = False
		token = self.get(0)
		while token.type not in [TokensL.EOF, end_token.type]:
			if token.type in [TokensL.CODE, TokensL.SET, TokensL.PLAIN_VARIABLE, TokensL.STRING,
				  TokensL.OPEN_LIST, TokensL.CLOSE_LIST, TokensL.COMMA, TokensL.NUMBER]:

				if token.type == TokensL.COMMA and not list_opened:
					argName = None

				elif token.type == TokensL.OPEN_LIST and list_opened is False:
					list_opened = True
					stack.clear()

				elif token.type == TokensL.OPEN_LIST and list_opened:
					Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, token.value,
						  comment=t.get("error.parser_error.cannot_open_list_again"), crashContent=self.nodes)

				elif token.type == TokensL.CLOSE_LIST and list_opened:
					list_opened = False
					stack_is_ready = True

				elif token.type == TokensL.CODE:
					nullPointer = lang.custom["CODE_NAMES"].get(token.value) == "NULL_POINTER"
					if (self.get(1).type == TokensL.SET or (
							self.get(1).type == TokensL.NUMBER and self.get(2).type
							== TokensL.SET)) and list_opened is False:
						if not list_opened:
							argName = token.value
							if self.get(2).type == TokensL.SET:
								argName += self.get(1).value
							if self.get(2).type == TokensL.COMMA:
								Error(e.WARNING, e.PARSE_ERROR, e.SYNTAX_ERROR, ",", comment=t.get("error.parser_error.argument_not_assigned", argName))
							
						else:
							pass
					elif self.get(1).type in [TokensL.STRING, TokensL.PLAIN_VARIABLE, TokensL.OPEN_PARENT]:
						element_placed = True
						element = self.parseValueStatement()
						stack.append(element)
					elif Parser.constants.__contains__(token.value):
						const: list[Node] = Parser.constants.get(token.value).value
						stack.extend(const.copy())
						if not list_opened:
							element_placed = True
					elif nullPointer:
						element = Node(None)
						stack.append(element)
						stack_is_ready = True
					else:
						Error(e.ERROR, e.PARSE_ERROR, e.NAME_DEFINE_ERROR, self.get().value,
						      comment=t.get("error.parser_error.constant_not_found", self.get().value))

				elif token.type in [TokensL.STRING, TokensL.NUMBER, TokensL.PLAIN_VARIABLE]:
					element_placed = True
					stack.append(self.parseValueStatement())

				# типа если в стек чёто положили
				if element_placed:
					# типа элементом стека не надо закрывать стек
					if not list_opened:
						element_placed = False
						stack_is_ready = True

				# если значение было единичное, или закрылся список
				if stack_is_ready:
					result.append(Node(Tokens.ARGUMENT, variant=argName, value=stack.copy()))
					stack.clear()
					stack_is_ready = False

				token = self.next()
			else:
						Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, token.value,
							  comment=t.get("error.parser_error.invalid_token_in_args"), crashContent=self.nodes)
		if list_opened:  # Если после проверки аргументов список значений не закрыт
			Error(e.ERROR, e.PARSE_ERROR, e.SYNTAX_ERROR, self.get(-1).value,
				  comment=t.get("error.parser_error.list_not_closed"), crashContent=self.nodes)
		return result

	def parseValueStatement(self):
		shell = None
		token = self.get()
		if token.type == TokensL.CODE:
			if self.get(1).type in [TokensL.STRING, TokensL.PLAIN_VARIABLE]:
				shell = token
				token = self.next()
			elif self.get(1).type == TokensL.OPEN_PARENT:
				self.eat(TokensL.CODE)
				self.eat(TokensL.OPEN_PARENT)
				fabric_name = token.value
				fabric_args = self.parseArgs(Token(TokensL.CLOSE_PARENT, None))
				return Node(Tokens.FABRIC_VALUE, fabric_name, fabric_args)
			else:
				return Parser.constants.get(self.get().value).value

		if token.type in [TokensL.STRING, TokensL.PLAIN_VARIABLE, TokensL.NUMBER]:
			return Node(Tokens.PRIMITIVE_VALUE, value=token, shell=shell)

	@staticmethod
	def toNameArgs(nodes: list[Node], names: list[str], aliases=None):
		if aliases is None:
			aliases:dict[str, Any] = {}
		result: list[Node] = []
		names_source = names.copy()
		if isinstance(aliases, dict) and len(aliases) == 0:
			aliases = dict(zip(names, names))

		for node in nodes:
			old_name = node.variant
			if old_name is None:
				if len(names) != 0:
					new_name = names.pop(0)
				else:
					raise SoManyArgsError
			else:
				try:
					alias = aliases[old_name]
				except KeyError:
					raise KeyError(old_name)
				if names.__contains__(alias):
					names.remove(alias)
					new_name = alias
				elif names_source.__contains__(alias):
					raise ArgAlreadyNamed(old_name, alias)

			node.variant = new_name
			result.append(node)

		return result

	@staticmethod
	def unpackArgs(nodes: list[Node], ignore_fabric_values: bool = False) -> list[Node]:
		nodes = copy(nodes)
		result: list[Node] = []
		for node in nodes:
			values = []
			stack = node.value
			element: Node
			for element in stack:
				if element.type is None:
					values.append(Value(ValueTypes.NULL))
				elif element.type == Tokens.PRIMITIVE_VALUE:
					values.append(Parser.parsePrimitiveValue(element))
				elif element.type == Tokens.FABRIC_VALUE and not ignore_fabric_values:
					values.append(Parser.parseFabricValue(element))
				elif ignore_fabric_values:
					raise FactoryIntoFactory(node.variant, element.variant)
				
			node.value = values.copy()
			result.append(node)
		return result



	@staticmethod
	def parsePrimitiveValue(node: Node) -> Value:
		shell = node.other
		token = node.value
		if not len(shell) == 0:
			shell = shell["shell"].value
		return Value(ValueTypes.PRIMITIVE, shell=shell, token=token)

	@staticmethod
	def parseFabricValue(node: Node) -> Value:
		kind = node.variant
		args = node.value
		return Value(ValueTypes.FABRIC, kind=kind, args=args)

	@staticmethod
	def get_named_argument_from_node(args: list[Node], target: str, default=None) -> Node:
		try:
			return next((i for i in args if i.variant == target))
		except StopIteration:
			return default

	def null(self):
		"""Функция нужна, чтобы пайчарм не жаловался на некоторые методы, которые не используют self и @staticmethod"""
		self.index += 0

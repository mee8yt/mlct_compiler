from src.decompiler.Token import Token
from src.decompiler.Lexer import Lexer as Tokens

class Generator:
	def __init__(self, tokens, indent):
		self.tokens = tokens

		self.len = len(tokens)
		self.index = 0
		self.level = 0
		self.new_line = "\n"

		self.result = ""

		self.dictionary = {
			"SPACE": " ",
			"DOT": ".",
			"COMMA": ",",
			"SEMICOLON": ";",
			"SET": "=",
			"AT": "@",
			"OPEN_PARENT": "(",
			"CLOSE_PARENT": ")",
			"OPEN_BRACKET": "{",
			"CLOSE_BRACKET": "}",
			"OPEN_BRACE": "<",
			"CLOSE_BRACE": ">",
			"OPEN_LIST": "[",
			"CLOSE_LIST": "]"
		}

		if isinstance(indent, int):
			self.indent = " " * indent
		elif indent == "\t":
			self.indent = "\t"
		elif isinstance(indent, str):
			self.indent = indent
		elif indent is None:
			self.indent = " "
			self.new_line = " "

	def generate(self):
		self.result = f"// File decompiled from {len(self.tokens)} tokens to legacy code\n// Файл декомпилирован из {len(self.tokens)} токенов в легаси код\n\n"
		for token in self.tokens:
			if token.type == Tokens.OPEN_LINE:
				self.level = 1
			elif token.type == Tokens.OPEN_CONDITION_LEVEL:
				self.level += 1
			elif token.type == Tokens.CLOSE_CONDITION_LEVEL:
				self.level -= 1
			elif token.type == Tokens.CLOSE_LINE:
				self.level = 0
			elif token.type == Tokens.NEW_LINE:
				self.add(self.new_line)
			elif token.type == Tokens.INDENT:
				self.add(self.indent*self.level)
			else:
				if token.type in [Tokens.CODE, Tokens.NUMBER]:
					self.add(token.value)
				elif token.type == Tokens.PLAIN_VARIABLE:
					self.add(f"`{token.value}`")
				elif token.type == Tokens.STRING:
					self.add(f"\"{token.value}\"")
				else:
					self.add(self.dictionary[token.value])
		return self


	def add(self, *args):
		for arg in args:
			self.result += str(arg)

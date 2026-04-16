class Lexer:

	# Токены с разметкой целостных значений
	CODE: str = "CODE"
	NUMBER: str = "NUMBER"
	STRING: str = "STRING"
	PLAIN_VARIABLE: str = "PLAIN_VARIABLE"

	# Токены с автоматическим значением
	OPEN_BRACE = "OPEN_BRACE"  # <
	CLOSE_BRACE = "CLOSE_BRACE"  # >

	OPEN_PARENT = "OPEN_PARENT"  # (
	CLOSE_PARENT = "CLOSE_PARENT"  # )

	OPEN_BRACKET = "OPEN_BRACKET"  # {
	CLOSE_BRACKET = "CLOSE_BRACKET"  # }

	OPEN_LIST = "OPEN_LIST"  # [
	CLOSE_LIST = "CLOSE_LIST"  # ]

	AT = "AT" # @
	DOT = "DOT"  # .
	COMMA = "COMMA"  # ,
	SEMICOLON = "SEMICOLON"  # ;
	COLON = "COLON"  # :
	SET = "SET"  # =

	SPACE = "SPACE" # space
	NEW_LINE = "NEW_LINE" # \n

	# Токены с системной разметкой
	INDENT: str = "INDENT"
	CLOSE_ACTION: str = "CLOSE_ACTION"
	OPEN_LINE: str = "OPEN_LINE"
	CLOSE_LINE: str = "CLOSE_LINE"
	OPEN_CONDITION_LEVEL: str = "ADD_CONDITION_LEVEL"
	CLOSE_CONDITION_LEVEL: str = "END_CONDITION_LEVEL"
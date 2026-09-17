from src.utils.ErrorTypes import ErrorTypes as ErrorType
from src.utils.LogUtil import crash
from src.utils.ColorUtil import Color
from src.utils.TranslateUtil import Translator as t

class Error:
    def __init__(self, type: str, executor: str, error: str, value, *args, comment: str = None, crashContent: list = None):
        self.type: str = type
        self.executor = executor
        self.error = error
        self.value = value
        self.args = args
        self.comment = comment
        self.crashContent = crashContent

        color = ""

        if type == ErrorType.WARNING:
            color = Color.LIGHT_YELLOW
        elif type == ErrorType.ERROR:
            color = Color.LIGHT_RED
        self.color = color

        print(color + "[" + type.upper() + "]" + f" {executor}" + ":")
        match self.executor:
            case ErrorType.FILE_ERROR:
                content = self.fileError()

            case ErrorType.LEXER_ERROR:
                content = self.lexerError()

            case ErrorType.PARSE_ERROR:
                content = self.parserError()

            case ErrorType.BUILD_ERROR:
                content = self.buildError()

            case ErrorType.VALUE_ERROR:
                content = self.valueError()

            case ErrorType.VERSION_ERROR:
                content = self.versionError()
            case _:
                content = t.get("error.unknown_error", self.executor, self.error)

        if content is None:
            content = t.get("error.unknown_error")
        print("\t> " + color + content.replace("\n", "\n\t> "))

        if comment is not None:
            for mess in comment.split("\n"):
                print("\t> " + color + mess)

        print(Color.RESET)
        if type == ErrorType.ERROR:
            crash(
                type = self.type,
                executor = self.executor,
                error = self.error,
                value = self.value,
                args = self.args,
                comment = self.comment,
                crash_content = self.crashContent
            )

    def lexerError(self):
        match self.error:
            case ErrorType.INCORRECT_TOKEN_VALUE_ERROR:
                return t.get("error.lexer_error.incorrect_token_value", self.args[0], self.args[1], self.value)
            case ErrorType.INVALID_COMMENTARY:
                return t.get("error.lexer_error.incorrect_comment", self.value)
            case ErrorType.FILE_ENDED:
                str = self.args[0].split("\n")[0]
                return t.get("error.lexer_error.not_closed_value", self.value, str, self.args[1])
            case ErrorType.FILE_EMPTY:
                return t.get("error.lexer_error.file_is_empty", self.value)


    def parserError(self):
        match self.error:
            case ErrorType.SYNTAX_ERROR:
                return t.get("error.parser_error.syntax_error", self.value)
            case ErrorType.NAME_DEFINE_ERROR:
                return t.get("error.parser_error.unknown_lang_key", self.value)
            case ErrorType.NAME_DEPRECATED:
                return t.get("error.parser_error.deprecated_lang_key", *self.args)
            case ErrorType.POSITION_ERROR:
                return t.get("error.parser_error.block_buffer", self.value)
            case ErrorType.ENV_VALUE_ERROR:
                return t.get("error.parser_error.constant_not_found", self.value)
            case ErrorType.EXPRESSION_ERROR:
                return t.get("error.parser_error.expression_error", self.value)
            case ErrorType.MODULE_ERROR:
                return t.get("error.parser_error.import", self.value)
            case ErrorType.ARGUMENT_ERROR:
                return t.get("error.parser_error.argument")
            case _:
                return ""

    def buildError(self):
        match self.error:
            case ErrorType.FILE_EMPTY:
                return t.get("error.build_error.no_one_block_of_code", self.value)
            case ErrorType.STATEMENT_ERROR:
                return t.get("error.builder_error.statement_error", self.value)
            case ErrorType.VALUE_ERROR:
                return t.get("error.build_error.argument_error.value_error", [i.value for i in self.value])
            case ErrorType.ARGUMENT_ERROR:
                return t.get("error.build_error.argument_error", self.value)

    def valueError(self):
        match self.error:
            case ErrorType.INCORRECT_TOKEN_VALUE_ERROR:
                return t.get("error.value_error", self.value, self.args[0])
            case ErrorType.INVALID_SHELL:
                return t.get("error.value_error.unknown_shell", self.value)

    def fileError(self):
        return t.get("error.file_error.not_found", self.value)

    def versionError(self):
        match self.error:
            case ErrorType.COMPILER_ANOTHER:
                return t.get("error.another_compiler", *self.args)
            case ErrorType.LANG_FORMAT_VERSION:
                return t.get("error.lang_format_version", *self.args)
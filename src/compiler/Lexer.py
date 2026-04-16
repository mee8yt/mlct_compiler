import sys

from src.compiler.Token import Token
from src.compiler.LexerTokens import LexerTokens as Tokens
from src.utils.ErrorUtil import Error
from src.utils.ErrorTypes import ErrorTypes as e
from src.utils.TranslateUtil import Translator as t


class Lexer:
    def __init__(self, file, moduleName):
        self.file = file
        self.moduleName = moduleName

        self.index = 0
        self.len = len(self.file)
        self.tokens = []

    def tokenize(self):
        self.addToken(Tokens.BOF, Tokens.BOF)
        elem = self.get()
        while elem != Tokens.EOF:
            if elem in ["#", "/"]:
                self.tokenizeComment()
            elif elem in ["\t", " ", "\n"]:
                self.next()
            elif elem in ["\"", "\'"]:
                self.tokenizeString()
            elif elem.isdigit() or (elem == "-" and self.get(1).isdigit()):
                self.tokenizeNumber()
            elif elem == "`":
                self.tokenizeVariable()
            elif elem.isalpha():
                self.tokenizeCode()
            else:
                self.tokenizeChar()
            elem = self.get()

        self.addToken(Tokens.EOF, Tokens.EOF)
        if len(self.tokens) == 2:
            Error(e.ERROR, e.LEXER_ERROR, e.FILE_EMPTY, self.moduleName)
        return self.tokens

    def tokenizeString(self):
        startpos = self.index
        key = self.get()
        string = ""
        sym = self.next()
        while sym != Tokens.EOF and (sym not in ["\n", key]):
            if sym == "\\":
                sym = self.next()
                if sym == key:
                    string += key
                elif sym == "n":
                    string += "\n"
                # elif sym == "t":
                #     string += "\t"
                
                elif sym == "\n":
                    while sym in ["\t", " ", "\n"]:
                        sym = self.next()
                    self.index -= 1
                elif sym == "\\":
                    string += "\\"
                elif sym in ["{", "}"]:
                    string += "\\" + sym
            else:
                string += sym
            sym = self.next()
        if sym == Tokens.EOF:
            Error(e.ERROR, e.LEXER_ERROR, e.FILE_ENDED, "STRING", string, startpos, crashContent=self.tokens)
        if sym == "\n":
            Error(e.ERROR, e.LEXER_ERROR, e.INCORRECT_TOKEN_VALUE_ERROR, self.index, "STRING", string, comment=t.get("error.lexer_error.not_closed_value", "STRING", startpos, string), crashContent=self.tokens)
        self.addToken(Tokens.STRING, string)
        self.next()

    def tokenizeChar(self):
        char = self.get(0)
        match char:
            case "<":
                self.addToken(Tokens.OPEN_BRACE, char)
            case ">":
                self.addToken(Tokens.CLOSE_BRACE, char)
            case "(":
                self.addToken(Tokens.OPEN_PARENT, char)
            case ")":
                self.addToken(Tokens.CLOSE_PARENT, char)
            case "{":
                self.addToken(Tokens.OPEN_BRACKET, char)
            case "}":
                self.addToken(Tokens.CLOSE_BRACKET, char)
            case "[":
                self.addToken(Tokens.OPEN_LIST, char)
            case "]":
                self.addToken(Tokens.CLOSE_LIST, char)
            case ".":
                self.addToken(Tokens.DOT, char)
            case ",":
                self.addToken(Tokens.COMMA, char)
            case ";":
                self.addToken(Tokens.SEMICOLON, char)
            case ":":
                self.addToken(Tokens.COLON, char)
            case "=":
                self.addToken(Tokens.SET, char)
            case "@":
                self.addToken(Tokens.AT, char)
            # case "%":
            #     self.tokenizeMath()
            case _:
                Error(e.ERROR, e.LEXER_ERROR, e.INCORRECT_TOKEN_VALUE_ERROR, self.index, "CHAR", char, comment=t.get("error.lexer_error.incorrect_char_comment"), crashContent=self.tokens)
        self.next()

    def tokenizeNumber(self):
        startpos = self.index
        number = ''
        dotPlaced = False
        sym = self.get()
        if sym == "-":
            number = "-"
            sym = self.next()
        while sym != Tokens.EOF and (sym.isalnum() or (sym == '.' and not dotPlaced)):
            if sym == '.':
                dotPlaced = True
            number += sym
            sym = self.next()
        if sym == '.' and dotPlaced:
            Error(e.WARNING, e.LEXER_ERROR, e.INCORRECT_TOKEN_VALUE_ERROR, startpos, "NUMBER", number, comment=t.get("error.lexer_error.so_many_dots_in_number"), crashContent=self.tokens)
        self.addToken(Tokens.NUMBER, number)
    
    #вырезано
    # def tokenizeMath(self):
    #     math = ''
    #     brackets = 1
    #     if self.getSeveral(6) == "%math(":
    #         self.index += 6
    #         print(self.get())
    #     sym: str = self.get()
    #     while sym != Tokens.EOF and sum != "%" and (sym.isalnum() or (sym in ['.', '+', '-', '/', '*', '%', '(', ')', '']) or sym.isalpha()):
    #         if sym == "(":
    #             brackets += 1
    #         elif sym == ")":
    #             brackets -= 1
    #         if brackets == 0:
    #             self.next()
    #             break
    #         math += sym
    #         sym = self.next()
    #     self.addToken(Tokens.NUMBER_MATH, math)

    def tokenizeVariable(self):
        startpos = self.index
        variable = ""
        sym = self.next()
        while sym not in ["`", "\n", Tokens.EOF]:
            variable += sym
            sym = self.next()
        if sym == Tokens.EOF:
            Error(e.ERROR, e.LEXER_ERROR, e.FILE_ENDED, "PLAIN_VARIABLE", variable, startpos, crashContent=self.tokens)
        if sym == "\n":
            Error(e.ERROR, e.LEXER_ERROR, e.INCORRECT_TOKEN_VALUE_ERROR, self.index, "PLAIN_VARIABLE", variable, comment=t.get("error.lexer_error.not_closed_value", "PLAIN_VARIABLE", startpos, variable), crashContent=self.tokens)
        self.addToken(Tokens.PLAIN_VARIABLE, variable)
        self.next()

    def tokenizeCode(self):
        startpos = self.index
        sym = self.get()
        value = ""
        while (sym.isalnum() or sym == "_") and sym != Tokens.EOF:
            value += sym
            sym = self.next()
        if sym == Tokens.EOF:
            Error(e.ERROR, e.LEXER_ERROR, e.FILE_ENDED, "PLAIN_VARIABLE", value, startpos, crashContent=self.tokens)

        self.addToken(Tokens.CODE, value)

    def tokenizeComment(self):
        elem = self.get()
        multiLine = False
        if elem == "/" and not self.get(1) in ['/', '*']:
            Error(e.ERROR, e.LEXER_ERROR, e.INVALID_COMMENTARY, self.index,
                  comment=t.get("error.lexer_error.incorrect_comment.bad_start"), crashContent=self.tokens)
        if self.get(1) == "*":
            multiLine = True
        if not multiLine:
            while elem not in ["\n", Tokens.EOF]:
                elem = self.next()
        else:
            while not ((elem == "*" and self.get(1) == "/") or elem == Tokens.EOF):
                elem = self.next()
            self.index += 2

    def addToken(self, name, value):
        self.tokens.append(Token(name, value))

    def get(self, relative_index=0):
        index = self.index + relative_index
        if index >= self.len:
            return Tokens.EOF
        return self.file[index]

    def getSeveral(self, relative_index=0):
        index = self.index + relative_index
        if index >= self.len:
            return Tokens.EOF
        return self.file[self.index:index]

    def next(self):
        self.index += 1
        return self.get()

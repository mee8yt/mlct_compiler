"""
    MLCT - Mineland Code Translator
    Транслятор сделан на основе компилятора
    ACII от Iliushenka

    Баги и вопросы пишите в:
        Discord: mee8yt
        TG: Mee8_32

    Я, как разработчик, признаю, что
    этот код полностью ужасен и костылен
"""


import time, math, datetime
from pathlib import Path
import Config
from Config import *
from src.compiler.Lexer import Lexer
from src.compiler.Parser import Parser
from src.compiler.Builder import Builder
from src.decompiler.Generator import Generator
from src.decompiler.Unpacker import Unpacker
from src.utils.ErrorUtil import Error
from src.utils.ErrorTypes import ErrorTypes as e
from src.utils.LogUtil import *
from src.utils.ColorUtil import Color as color
from src.utils.TranslateUtil import Translator

def compile_code(file_path: str):
    timestart = time.time()
    try:
        f = open(file_path, "r", encoding="UTF-8")
    except FileNotFoundError:
        Error(e.ERROR, e.FILE_ERROR, e.FILE_ERROR, file_path)
    content = f.read()
    lexer = Lexer(content, file_path)
    tokens = lexer.tokenize()
    f.close()

    parser = Parser(tokens, file_path)
    code = parser.parse()
    builder = Builder(code, file_path)
    builder.result.append(
        {
            "type": "module",
            "compiler": compiler_ver,
            "compiler_version": compiler_ver_p,
            "language_format": lang_format_ver
        }
    )
    builder.build()
    result = builder.generate()

    new_file_path = Path(file_path).with_suffix(".json")
    if not Config.compile_output_path is None:
        compile_output_path = Path(Config.compile_output_path)
        if not compile_output_path.exists():
            compile_output_path.mkdir(parents=True, exist_ok=True)
        new_file_path = new_file_path.name
        new_file_path = compile_output_path / new_file_path
    file = open(f"{new_file_path}", 'w', encoding="UTF-8")
    sp = None
    if spaces != 0:
        sp = spaces
    dump = json.dumps(result, indent=sp, ensure_ascii=False)
    file.write(dump)
    file.close()

    debug = debugCompileBuild(content, tokens, code, builder.reduced, dump, timestart, time.time())
    if debugConsole:
        print(color.YELLOW + debug[0])
        print(color.RESET + debug[1])

        print(color.YELLOW + debug[2])
        print(color.RESET + debug[3])

        print(color.YELLOW + debug[4])
        print(color.RESET + debug[5])

        print(color.YELLOW + debug[6])
        print(color.RESET + debug[7])

        print(color.YELLOW + debug[8])
        print(color.RESET + debug[9])

        print(color.YELLOW + debug[10])
        print(color.RESET + debug[11])

        print(color.YELLOW + debug[12])
        print(color.RESET + debug[13])
        print()

    if debugDump:
        text = ""
        for i in debug:
            text = text + i + "\n"
        write_log(f"log_{datetime.datetime.now()}.txt", text)

def decompile_code(file_path):
    try:
        f = open(file_path, "r", encoding="UTF-8")
    except FileNotFoundError:
        Error(e.ERROR, e.FILE_ERROR, e.FILE_ERROR, file_path)
    content = f.read()
    unpacker = Unpacker(content)
    module_params = unpacker.content[0]
    if module_params["type"] == "module":
        if module_params["compiler_version"] != compiler_ver_p:
            Error(e.WARNING, e.VERSION_ERROR, e.COMPILER_ANOTHER, None, module_params["compiler"], compiler_ver)
        if module_params["language_format"] != lang_format_ver:
            Error(e.WARNING, e.VERSION_ERROR, e.LANG_FORMAT_VERSION, None, module_params["compiler"], lang_format_ver)
        tokens = unpacker.tokenize()
        if len(tokens) > 0:
            generator = Generator(tokens, spaces)
            result = generator.generate().result
            new_file_path = file_path.split(".")
            new_file_path.pop(-1)
            new_file_name = ""
            for i in new_file_path:
                new_file_name = new_file_name + i + "."
            new_file_name = new_file_name + "txt"
            # Создаём файл копии, если существует уже скомпилированный варик
            if os.path.isfile(new_file_name):
                file_count = 0
                file_name = new_file_name
                while os.path.isfile(file_name):
                    file_name = new_file_name.replace(".txt", f"_({file_count}).txt")
                    file_count += 1
                new_file_name = file_name
            file = open(new_file_name, 'w', encoding="UTF-8")
            file.write(result)
            file.close()
            debug = debug_decompile_build(content, tokens, result)
            if debugConsole:
                print(color.YELLOW + debug[0])
                print(color.RESET + debug[1])
                print(color.YELLOW + debug[2])
                print(color.RESET + debug[3])
                print(color.YELLOW + debug[4])
                print(color.RESET + debug[5])
            if debugDump:
                text = ""
                for i in debug:
                    text = text + i + "\n"
                write_log(f"log_{datetime.datetime.now()}.txt", text)
        else:
            Error(e.ERROR, e.FILE_ERROR, e.FILE_EMPTY, file_path)
    else:
        Error(e.ERROR, e.ERROR, e.FILE_ERROR, file_path)


def debugCompileBuild(file, tokens, nodes, units, result, timeStart, timeEnd):
    def split(target, separator=None):
        output = ""
        if isinstance(target, str):
            target = target.split(separator)
        elif isinstance(target, list):
            pass
        else:
            sys.exit("ERR 1")
        for elem in target:
            output += f"* {elem}\n"
        return output

    return [
        "===================== FILE =====================",
        split(file, "\n"),
        "===================== LANG =====================",
        split(lang.debug(), "\n"),
        "===================== TOKENS =====================",
        split(tokens),
        "===================== NODES =====================",
        split(nodes),
        "===================== UNITS =====================",
        split(units),
        "===================== RESULT =====================",
        split(result, "\n"),
        "===================== OTHER =====================",
        "* Time: " + str(math.floor(((timeEnd - timeStart) * 1000))) + " ms."
    ]

def debug_decompile_build(file, tokens, result):
    def split(target, separator=None):
        output = ""
        if isinstance(target, str):
            target = target.split(separator)
        elif isinstance(target, list):
            pass
        else:
            sys.exit("ERR 1")
        for elem in target:
            output += f"* {elem}\n"
        return output
    return [
        "===================== FILE =====================",
        split(file, separator="\n"),
        "===================== TOKENS =====================",
        split(tokens),
        "===================== RESULT =====================",
        split(result, separator="\n")
    ]


if load_mode == "compile":
    compile_code(path_file)
    print(color.LIGHT_GREEN + Translator.get("mlct.compilation_done"))
    if askEnterToExit:
        print(color.LIGHT_GREEN + Translator.get("mlct.done_2"))
        input()
elif load_mode == "decompile":
    decompile_code(path_file)
    print(color.LIGHT_GREEN + Translator.get("mlct.done_1"))
    if askEnterToExit:
        print(color.LIGHT_GREEN + Translator.get("mlct.done_2"))
        input()

# Для сброса цвета консоли
print(color.RESET)
os.system("color")
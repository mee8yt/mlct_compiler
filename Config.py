#start
import json
import os
import sys
is_default_start = len(sys.argv) >= 2

if is_default_start:
    load_mode = "compile" if sys.argv[1][1:][:-1].endswith((".mlct", ".txt")) else "decompile"
    load_default_file = False
    path_file = sys.argv[1][1:][:-1]
    os.chdir(os.path.abspath(str(__file__).replace("Config.py", "")))
else:
    load_default_file = True


#paths
path_lang = "src/assets/MlCodeLang.json"
path_env = "src/assets/Environment.json"
path_translation = "src/assets/Translation.json"
path_project = str(__file__).replace("Config.py", "")


#config
try:
    compiler_ver =          "1.0"
    compiler_ver_p =        1
    lang_format_ver =       1
    config =                json.load(open("settings.json", ))
    userLanguage =          config["language"]
    askFileName =           config["ask_file_name"]
    default_file_path =     config["default_file_name"]
    spaces =                config["result_tab_spaces"]
    debugConsole =          config["send_debug_to_console"]
    debugDump =             config["write_debug_to_logs"]
    askEnterToExit =        config["ask_enter_to_exit"]
    compile_output_path =   config["compile_output_path"]
except FileNotFoundError:
    sys.exit("Config.json not found")
except KeyError as e:
    sys.exit("Config not contains all options")
except json.decoder.JSONDecodeError as e:
    sys.exit("Json decoder error"  + str(e.args) + "\n" + e.msg)

#translations init
from src.utils.TranslateUtil import Translator
with open(path_translation, "r", encoding="UTF-8") as f:
    Translator.loadContent(f.read(), userLanguage)

#get file path
if load_default_file:
    if askFileName:
        from tkinter import filedialog
        while True:
            path_file = filedialog.askopenfilename()
            if path_file != "":
                break
    else:
        path_file = default_file_path

    if path_file.endswith(".json"):
        load_mode = "decompile"
    else:
        load_mode = "compile"
path_current = os.path.dirname(path_file)


#mlct-lang init
from src.compiler.Lang import Lang
lang = Lang(path_lang, path_env)

#compiler reg

# print("mlct_path", path_project)
# print("file_path", path_file)
# print("file_dir", os.path.dirname(path_file))

# Код этого файла был выпрошен у чата гпт

import winreg as reg
import os
import sys
import ctypes
import re

python_exe = "py"
mlct_path = os.getcwd()

if not re.fullmatch(r"^[A-Za-z0-9_\- \\:]+$", mlct_path):
    print("Расположите папку с компилятором в пути, которая содержит только английские буквы"+"\nPlace the folder with the compiler in the path, which contains only English letters.")
    input()
    sys.exit()


# Класс
file_type = "MLCT-File"

# Команда для запуска
bat_path = f"{mlct_path}\\src\\utils\\.mlct.bat"
command = f'"{bat_path}" \"%1\"'
icon_path = fr"{mlct_path}\src\assets\icon.ico"

def getAdmin():
    script = os.path.abspath(sys.argv[0])
    params = " ".join([f'"{arg}"' for arg in sys.argv[1:]])
    try:
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script}" {params}', None, 1)
    except Exception as e:
        print(f"Ошибка запроса админских прав: {e}")
    sys.exit()

def setup():
    try:
        # Создание расширения .mlct, и привязка к классу MLCT-File
        reg.CreateKey(reg.HKEY_CLASSES_ROOT, '.mlct')
        key = reg.OpenKey(reg.HKEY_CLASSES_ROOT, '.mlct', 0, reg.KEY_SET_VALUE)
        reg.SetValue(key, '', reg.REG_SZ, file_type)
        key.Close()

        # Создание самого класса MLCT-File
        reg.CreateKey(reg.HKEY_CLASSES_ROOT, file_type)
        reg.SetValue(reg.HKEY_CLASSES_ROOT, file_type, reg.REG_SZ, "MineLand Code Translator file")
        reg.CreateKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\shell\open\command')

        # Задаём иконку расширению
        reg.CreateKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\DefaultIcon')
        key = reg.OpenKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\DefaultIcon', 0, reg.KEY_SET_VALUE)
        reg.SetValue(key, '', reg.REG_SZ, icon_path)
        key.Close()

        # Задаем команду для открытия
        key = reg.OpenKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\shell\open\command', 0, reg.KEY_SET_VALUE)
        reg.SetValue(key, '', reg.REG_SZ, command)
        key.Close()

        print("Expansion .mlct has been successfully registered!\nIf you don't seen changes, restart your PC\n\nРасширение .mlct зарегистрировано!\nЕсли изменений нет, перезагрузи ПК")
    except PermissionError:
        print("Ошибка: Скрипт нужно запустить от имени администратора!\nError: Start this file with admin right")
    except Exception as e:
        print(f"Error: {e}")

    with open(bat_path, "w", encoding="ASCII") as f:
        f.write(f"@echo off\n{python_exe} \"{mlct_path}\\Main.py\" \\\"%1\\\"")

    input("\nPress ENTER to exit")

def uninstall():
    try:
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\shell\open\command')
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\shell\open')
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\shell')
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, fr'{file_type}\DefaultIcon')
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, file_type)
        reg.DeleteKey(reg.HKEY_CLASSES_ROOT, '.mlct')
        print(".mlct deleted")
    except FileNotFoundError:
        print("Ключи не найдены. Возможно, расширение уже удалено.")
    except PermissionError:
        print("Ошибка: Скрипт нужно запускать от имени администратора!")
    except Exception as e:
        print(f"Ошибка: {e}")

if ctypes.windll.shell32.IsUserAnAdmin():
    setup()
else:
    print("Программе нужны права админа, чтобы зарегистрировать расширение .mlct. Нажмите ENTER, если даёте добро\n")
    print("The program will request administrator rights. Press ENTER if you give the go ahead")
    input()
    getAdmin()

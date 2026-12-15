# Glyph 1.0

## Сборка для Windows x64

Установите Python 3.14 x64 с поддержкой Tcl/Tk и добавьте Python в PATH. Распакуйте архив целиком. В корне репозитория запустите `build.bat`. Скрипт создаст окружение `.venv`, установит зависимости из интернета и соберёт `dist\Glyph.exe`.

## Build for Windows x64

Install Python 3.14 x64 with Tcl/Tk and add Python to PATH. Extract the entire archive. Run `build.bat` from the repository root. It creates a virtual environment in `.venv`, downloads dependencies and builds `dist\Glyph.exe`.

## Запуск из исходников / Run from source

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe src\glyph.py
```

# build_all.py
import PyInstaller.__main__
import os
import shutil

def clean():
    if os.path.exists('dist'):
        shutil.rmtree('dist')
    if os.path.exists('build'):
        shutil.rmtree('build')

def build_desktop():
    print("Сборка десктопной версии...")
    PyInstaller.__main__.run([
        'desktop.py',
        '--onefile',
        '--windowed',
        '--name=TariffSales',
        '--add-data=core.py;.',
        '--add-data=db.py;.',
        '--add-data=treeLog.py;.',
        '--add-data=uiDesktop.py;.',
        '--add-data=data.json;.',
        '--hidden-import=openpyxl',
        '--hidden-import=docx',
    ])

def build_mobile():
    print("Сборка мобильной версии...")
    PyInstaller.__main__.run([
        'mobile.py',
        '--onefile',
        '--windowed',
        '--name=TariffSalesMobile',
        '--add-data=core.py;.',
        '--add-data=db.py;.',
        '--add-data=cardLog.py;.',
        '--add-data=uiMobile.py;.',
        '--add-data=data.json;.',
        '--hidden-import=flet',
        '--hidden-import=openpyxl',
        '--hidden-import=docx',
        '--collect-all=flet',
    ])

if __name__ == '__main__':
    clean()
    build_desktop()
    build_mobile()
    print("Готово! EXE файлы в папке dist/")
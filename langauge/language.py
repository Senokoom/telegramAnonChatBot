from pathlib import Path
from logger import Log
import os
import yaml

class Language:
    log = Log('language', 'data').logger
    log.info("---------------------------------------------NEW SESSION----------------------------------------------------")
    def __init__(self):
        self.current_language = 'ru'
        self.text = {}
        self.language_path = self.set_language(self.current_language)


    def set_language(self, language: str) -> bool:
        self.log.info(f"Ставлю язык на {language}")
        result_path = Path(__file__).resolve().parent / f'{language}.yaml'
        if os.path.exists(result_path):
            self.current_language = language
            with open(result_path, 'r', encoding='utf-8') as f:
                self.text = yaml.safe_load(f)
                self.log.info(f"Загрузил языковой файл по пути {result_path}")
                return True
        else:
            self.log.info(f"Выбран язык: {language}. Такого языка нет, устанавливаю язык на русский")
            self.set_language('ru')
            return False
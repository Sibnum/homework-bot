import logging
import os
import requests
import sys
import time


from dotenv import load_dotenv
from telebot import TeleBot

load_dotenv()


PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

RETRY_PERIOD = 600
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}


HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.'
}


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s %(message)s]',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)


def check_tokens():
    """Проверка доступности переменных окружения."""
    if not PRACTICUM_TOKEN:
        raise ValueError(
            'Отсутствует токен Практикума. Работа бота завершена.'
        )
    if not TELEGRAM_TOKEN:
        raise ValueError(
            'Отсутствует токен Telegram. Работа бота завершена.'
        )
    if not TELEGRAM_CHAT_ID:
        raise ValueError(
            'Отсутствует токен Telegram chat_id. Работа бота завершена.'
        )


def send_message(bot, message):
    """Отправка сообщений в Telegram-чат."""
    ...


def get_api_answer(timestamp):
    """Запрос к единственному эндпоинту API-сервиса."""
    try:
        response = requests.get(ENDPOINT)
    except Exception as error:



def check_response(response):
    """Проверка АPI на соответствие документации."""
    ...


def parse_status(homework):
    """Извлечение  информации о конкретной домашней работе."""
    ...

    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def main():
    """Основная логика работы бота."""
    bot = TeleBot(token=TELEGRAM_TOKEN)
    timestamp = int(time.time())
    check_tokens()
    while True:
        try:
            get_api_answer(timestamp)

        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            ...
        ...


if __name__ == '__main__':
    main()

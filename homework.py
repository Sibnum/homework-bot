"""Telegram-бот для отслеживания статуса домашних работ на Яндекс.Практикуме.

Модуль предоставляет функционал для автоматической проверки статуса домашних
работ студентов через API Яндекс.Практикума и отправки уведомлений в Telegram.

Основные возможности:
- Периодическая проверка статуса домашних работ через API
- Отправка уведомлений об изменении статуса в Telegram
- Обработка ошибок подключения и API исключений
- Логирование работы приложения

Переменные окружения:
- PRACTICUM_TOKEN: Токен для доступа к API Яндекс.Практикума
- TELEGRAM_TOKEN: Токен Telegram бота
- TELEGRAM_CHAT_ID: ID чата для отправки уведомлений
"""

import logging
import logging.handlers
import os
import sys
import time

import requests
from dotenv import load_dotenv
from telebot import TeleBot

load_dotenv()


PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

RETRY_PERIOD = 600
EVALUATION_PERIOD_IN_SECONDS = RETRY_PERIOD

ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}


HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.'
}


logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.handlers.RotatingFileHandler(
            'homework.log',
            maxBytes=5000000,
            backupCount=3
        )
    ]
)


def check_tokens():
    """Проверка доступности переменных окружения."""
    if not PRACTICUM_TOKEN:
        logging.critical(
            'Отсутствует токен Практикума. Работа бота завершена.'
        )
        raise ValueError(
            'Отсутствует токен Практикума. Работа бота завершена.'
        )
    if not TELEGRAM_TOKEN:
        logging.critical(
            'Отсутствует токен Telegram. Работа бота завершена.'
        )
        raise ValueError(
            'Отсутствует токен Telegram. Работа бота завершена.'
        )
    if not TELEGRAM_CHAT_ID:
        logging.critical(
            'Отсутствует токен Telegram chat_id. Работа бота завершена.'
        )
        raise ValueError(
            'Отсутствует токен Telegram chat_id. Работа бота завершена.'
        )


def send_message(bot, message):
    """Отправка сообщений в Telegram-чат."""
    try:
        bot.send_message(TELEGRAM_CHAT_ID, message)
        logging.debug('Сообщение успешно отправлено.')
    except Exception as error:
        logging.error(f'Ошибка при отправке сообщения: {error}')


def get_api_answer(timestamp):
    """Запрос к единственному эндпоинту API-сервиса."""
    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params={'from_date': timestamp}
        )
        if response.status_code != 200:
            raise Exception(
                f'Эндпоинт {ENDPOINT} вернул код {response.status_code}'
            )
        return response.json()
    except requests.exceptions.ConnectionError as error:
        logging.error(
            f'Эндпоинт {ENDPOINT} недоступен: {error}'
        )
        raise Exception(
            f'Эндпоинт {ENDPOINT} недоступен: {error}'
        )
    except requests.exceptions.RequestException as error:
        logging.error(
            f'Ошибка при запросе к {ENDPOINT}: {error}'
        )
        raise Exception(
            f'Ошибка при запросе к {ENDPOINT}: {error}'
        )
    except ValueError as error:
        logging.error(f'Ошибка JSON: {error}')
        raise Exception(
            f'Ошибка JSON: {error}'
        )


def check_response(response):
    """Проверка АPI на соответствие документации."""
    if not isinstance(response, dict):
        raise TypeError('Ответ API не является словарём.')
    if 'homeworks' not in response:
        raise KeyError('Отсутствует ключ homeworks в ответе API.')
    if 'current_date' not in response:
        raise KeyError('Отсутствует ключ current_date в ответе API.')
    homeworks = response['homeworks']
    if not isinstance(homeworks, list):
        raise TypeError('Ответ API под ключом homeworks не является списком.')
    return homeworks


def parse_status(homework):
    """Извлечение  информации о конкретной домашней работе."""
    if 'homework_name' not in homework:
        logging.error('Отсутствует ключ homework_error в ответе API.')
        raise KeyError('Отсутствует ключ homework_error в ответе API.')
    if 'status' not in homework:
        logging.error('Отсутствует ключ status в ответе API.')
        raise KeyError('Отсутствует ключ status в ответе API.')
    homework_name = homework['homework_name']
    status = homework['status']
    if status not in HOMEWORK_VERDICTS:
        logging.error(f'Неизвестный статус работы: {status}')
        raise ValueError(f'Неизвестный статус работы: {status}')
    verdict = HOMEWORK_VERDICTS[status]
    logging.debug(f'Новый статус работы {homework_name}: {status}')
    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def main():
    """Основная логика работы бота."""
    bot = TeleBot(token=TELEGRAM_TOKEN)
    timestamp = int(time.time())
    check_tokens()
    while True:
        try:
            response = get_api_answer(timestamp)
            homeworks = check_response(response)
            if homeworks:
                try:
                    message = parse_status(homeworks[0])
                    send_message(bot, message)
                except Exception as error:
                    logging.error(
                        f'Ошибка при обработке статуса домашней работы: '
                        f'{error}'
                    )
            else:
                logging.debug('Новых статусов домашних работ нет.')
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logging.error(message)
            send_message(bot, message)
        time.sleep(EVALUATION_PERIOD_IN_SECONDS)


if __name__ == '__main__':
    main()

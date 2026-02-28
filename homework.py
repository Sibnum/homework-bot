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
from http import HTTPStatus

import requests
import telebot
from dotenv import load_dotenv
from telebot import TeleBot

from exceptions import ApiRequestError, TelegramApiException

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
    handlers=(
        logging.StreamHandler(sys.stdout),
        logging.handlers.RotatingFileHandler(
            'homework.log',
            maxBytes=5000000,
            backupCount=3,
            encoding='utf-8',
        )
    )
)


def check_tokens():
    """Проверка доступности переменных окружения."""
    tokens = {
        'PRACTICUM_TOKEN': PRACTICUM_TOKEN,
        'TELEGRAM_TOKEN': TELEGRAM_TOKEN,
        'TELEGRAM_CHAT_ID': TELEGRAM_CHAT_ID
    }

    for token_name, token_value in tokens.items():
        if not token_value:
            logging.critical(
                f'Отсутствует токен {token_name}. Работа бота завершена.'
            )
            sys.exit(1)


def send_message(bot, message):
    """Отправка сообщений в Telegram-чат."""
    try:
        bot.send_message(TELEGRAM_CHAT_ID, message)
    except telebot.apihelper.ApiException as error:
        raise TelegramApiException(
            error,
            'send_message',
            error.result
        ) from error
    except requests.exceptions.RequestException as error:
        raise TelegramApiException(
            f'Ошибка сети при отправке сообщения: {error}.',
            'send_message',
            None,
        ) from error
    except Exception as error:
        raise TelegramApiException(
            f'Ошибка при отправке сообщения: {error}',
            'send_message',
            None,
        ) from error
    logging.debug('Сообщение успешно отправлено.')


def get_api_answer(timestamp):
    """Запрос к единственному эндпоинту API-сервиса."""
    params = {'from_date': timestamp}
    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params=params,
        )
    except requests.exceptions.RequestException as error:
        raise ApiRequestError(
            endpoint=ENDPOINT,
            status_code='RequestException',
            params=params,
            response_text=str(error)
        ) from error
    if response.status_code != HTTPStatus.OK:
        raise ApiRequestError(
            endpoint=ENDPOINT,
            status_code=response.status_code,
            params=params,
            response_text=response.text
        )
    return response.json()


def check_response(response):
    """Проверка АPI на соответствие документации."""
    response_type = type(response)
    if not isinstance(response, dict):
        raise TypeError(
            f'Ответ API не является словарём. '
            f'Получен тип данных {response_type}.'
        )
    if 'homeworks' not in response:
        raise KeyError('Отсутствует ключ homeworks в ответе API.')
    if 'current_date' not in response:
        raise KeyError('Отсутствует ключ current_date в ответе API.')
    homeworks = response['homeworks']
    if not isinstance(homeworks, list):
        raise TypeError(
            f'Ответ API под ключом homeworks не является списком. '
            f'Получен тип данных {response_type}.'
        )
    return homeworks


def parse_status(homework):
    """Извлечение  информации о конкретной домашней работе."""
    if 'homework_name' not in homework:
        raise KeyError('Отсутствует ключ homework_name в ответе API.')
    if 'status' not in homework:
        raise KeyError('Отсутствует ключ status в ответе API.')
    homework_name = homework['homework_name']
    status = homework['status']
    if status not in HOMEWORK_VERDICTS:
        raise ValueError(f'Неизвестный статус работы: {status}')
    verdict = HOMEWORK_VERDICTS[status]
    logging.debug(f'Новый статус работы {homework_name}: {status}')
    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def process_homework_status(bot, homework):
    """Обработка статуса домашней работы."""
    message = parse_status(homework)
    send_message(bot, message)


def main():
    """Основная логика работы бота."""
    bot = TeleBot(token=TELEGRAM_TOKEN)
    timestamp = int(time.time())
    check_tokens()
    while True:
        try:
            response_content = get_api_answer(timestamp)
            homeworks = check_response(response_content)
            if not homeworks:
                logging.debug('Новых статусов домашних работ нет.')
                message = 'Новых статусов домашних работ нет.'
                send_message(bot, message)
                continue
            process_homework_status(bot, homeworks[0])
        except Exception as error:
            message = f'Сбой в работе программы: {error}.'
            logging.error(message)
            if not send_message(bot, message):
                logging.error(
                    'Не удалось отправить сообщение об ошибке в Telegram.'
                )
        finally:
            time.sleep(EVALUATION_PERIOD_IN_SECONDS)


if __name__ == '__main__':
    main()

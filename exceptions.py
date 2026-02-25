"""Модуль кастомных исключений для Telegram-бота."""


class ApiRequestError(Exception):
    """Исключение для ошибок запросов к API.

    Атрибуты:
        endpoint (str): Адрес API endpoint
        status_code (int/str): Код ошибки HTTP или тип ошибки
        params (dict): Параметры запроса
        response_text (str): Тело ответа от API
    """

    def __init__(self, endpoint, status_code, params, response_text):
        self.endpoint = endpoint
        self.status_code = status_code
        self.params = params
        self.response_text = response_text

        message = (
            f'Эндпоинт {endpoint} вернул код {status_code}. '
            f'Параметры запроса: {params}. '
            f'Тело ответа: {response_text}.'
        )
        super().__init__(message)

    def get_error_details(self):
        """Возвращает словарь с деталями ошибки для логирования."""
        return {
            'endpoint': self.endpoint,
            'status_code': self.status_code,
            'params': self.params,
            'response_text': self.response_text
        }


class TelegramApiException(Exception):
    """Исключение для ошибок API Telegram при отправке сообщений."""

    def __init__(self, message, function_name, result):
        super().__init__(
            f'Запрос к Telegram API завершился неудачно. {message}.'
        )
        self.function_name = function_name
        self.result = result

class SiteError(Exception):
    """Сайт ответил не тем, что ожидалось."""


class AccessBlockedError(SiteError):
    def __init__(self):
        super().__init__(
            "Сайт заблокировал автоматический запрос (защита Anubis). "
            "Программа не обходит эту защиту."
        )


class UnexpectedContentError(SiteError):
    pass


class Cancelled(Exception):
    """Операция отменена пользователем или заменена новой."""

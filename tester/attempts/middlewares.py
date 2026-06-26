import re
import logging
from django.shortcuts import redirect

logger = logging.getLogger(__name__)


class EnforceQuizMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        test_id_cookie = request.COOKIES.get("test_id")

        match = re.match(r'^/quiz/(\d+)/', request.path)

        if match:
            url_test_id = match.group(1)

            if test_id_cookie and test_id_cookie != url_test_id:
                logger.info(f"Перенаправление на активный тест: cookie_test_id={test_id_cookie}, url_test_id={url_test_id}")
                return redirect(f'/quiz/{test_id_cookie}/')

        elif request.path.startswith("/logout/"):
            logger.debug(f"Запрос на выход: path={request.path}")
            pass
        elif test_id_cookie and not request.path.startswith(('/static/', '/media/')):
            logger.debug(f"Перенаправление на тест из куки: test_id={test_id_cookie}, path={request.path}")
            return redirect(f'/quiz/{test_id_cookie}/')

        return self.get_response(request)
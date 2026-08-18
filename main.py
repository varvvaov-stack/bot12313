import os
import httpx
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from telegram import Update
from telegram.request import HTTPXRequest
from config import TOKEN
from database import init_db
from handlers import (
    start,
    help_command,
    who_command,
    handle_all_messages,
    cancel_send_callback,
    show_sender_callback
)


class NoProxyHTTPXRequest(HTTPXRequest):
    def _build_client(self):
        return httpx.AsyncClient(
            proxy=None,
            trust_env=False,
            timeout=self._client_kwargs.get('timeout', 60.0)
        )


def main():
    for var in ['HTTP_PROXY', 'HTTPS_PROXY', 'SOCKS_PROXY', 'ALL_PROXY',
                'http_proxy', 'https_proxy', 'socks_proxy', 'all_proxy']:
        os.environ.pop(var, None)

    init_db()

    request = NoProxyHTTPXRequest(
        proxy=None,
        read_timeout=60,
        connect_timeout=60,
        write_timeout=60,
        pool_timeout=60
    )

    application = Application.builder() \
        .token(TOKEN) \
        .request(request) \
        .get_updates_request(request) \
        .build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("who", who_command))

    application.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            handle_all_messages
        )
    )

    application.add_handler(CallbackQueryHandler(cancel_send_callback, pattern="^cancel_send$"))
    application.add_handler(CallbackQueryHandler(show_sender_callback, pattern="^show_sender_"))

    print("🤖 Бот запущен...")
    application.run_polling()


if __name__ == '__main__':
    main()
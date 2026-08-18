import logging

TOKEN = '8856938962:AAFGV4iJ5jKenuGnOfeCGI0jA-kSEiLGAKM'

# ТОЛЬКО ОДИН АДМИНИСТРАТОР
ADMIN_IDS = [8827371012, 6639235759]   # или просто [8827371012], если второй не нужен

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)
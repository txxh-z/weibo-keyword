# -*- coding: utf-8 -*-
import os

BOT_NAME = 'keyword_weibo_spider'

SPIDER_MODULES = ['spiders']
NEWSPIDER_MODULE = 'spiders'

ROBOTSTXT_OBEY = False


def _load_cookie():
    cookie_from_env = os.environ.get('WEIBO_COOKIE', '').strip()
    if cookie_from_env:
        return cookie_from_env

    cookie_file = os.environ.get('WEIBO_COOKIE_FILE', 'cookie.txt')
    try:
        with open(cookie_file, 'rt', encoding='utf-8') as f:
            return f.read().strip()
    except FileNotFoundError:
        return ''


cookie = _load_cookie()
if not cookie:
    raise RuntimeError(
        'Missing Weibo cookie. Set WEIBO_COOKIE, or copy cookie.example.txt '
        'to cookie.txt and paste your own cookie there.'
    )

DEFAULT_REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Cookie': cookie,
    'Referer': 'https://weibo.com/',
    'X-Requested-With': 'XMLHttpRequest',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Encoding': 'gzip, deflate, br',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

# 同时发出的最大请求数，建议保持保守
CONCURRENT_REQUESTS = 2

# 每次请求之间等待的秒数
DOWNLOAD_DELAY = 3
RANDOMIZE_DOWNLOAD_DELAY = True
AUTOTHROTTLE_ENABLED = True

DOWNLOADER_MIDDLEWARES = {
    'scrapy.downloadermiddlewares.cookies.CookiesMiddleware': None,
    'scrapy.downloadermiddlewares.redirect.RedirectMiddleware': None,
    'scrapy.downloadermiddlewares.httpproxy.HttpProxyMiddleware': 101,
}

ITEM_PIPELINES = {
    'pipelines.CsvWriterPipeline': 300,
}

# 采集到这个数量后自动停止（防止意外爬太多）
CLOSESPIDER_ITEMCOUNT = 200000

# ---------------- 断点续爬配置 ----------------
# 每个任务用一个独立的名字，互不干扰：
#   - 中途中断后重启同一个 JOB_NAME，会自动从中断处继续
#   - 换关键词 / 换时间范围 / 换采集上限 都应该改一个新名字
#   - 想完全重新开始 = 换新名字，或手动删除 crawls/{JOB_NAME}/ 与对应 CSV
# 可以在运行时用环境变量覆盖，例如：
#   JOB_NAME=demo_run BRAND_IDS=example_topic_cn python main.py
JOB_NAME = os.environ.get('JOB_NAME', 'default')

# Scrapy 用这个目录持久化"已爬过的 URL 指纹 + 待爬队列"
JOBDIR = f'crawls/{JOB_NAME}'

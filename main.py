#!/usr/bin/env python
# encoding: utf-8
"""
微博关键词爬虫启动入口

使用方法：
    cd keyword_weibo_spider
    python main.py

修改关键词组、时间窗口和每组采集上限：
    打开 spiders/tweet_by_keyword.py，修改 start_requests() 函数顶部的 brands、windows 和 limit_per_brand
"""
import os
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from spiders.tweet_by_keyword import TweetSpiderByKeyword

if __name__ == '__main__':
    os.environ['SCRAPY_SETTINGS_MODULE'] = 'settings'
    settings = get_project_settings()

    job_name = settings.get('JOB_NAME', 'default')
    jobdir = settings.get('JOBDIR', '')
    spider_name = TweetSpiderByKeyword.name
    csv_path = f'output/{spider_name}_{job_name}.csv'

    print('=' * 60)
    print(f'[当前任务名 JOB_NAME ] {job_name}')
    print(f'[续爬目录 JOBDIR    ] {jobdir}')
    print(f'[输出 CSV 文件      ] {csv_path}')
    print(f'[关键词组过滤 BRAND_IDS] {os.environ.get("BRAND_IDS", "全部关键词组")}')
    print(f'[任务过滤 TASK_IDS  ] {os.environ.get("TASK_IDS", "全部任务")}')
    print(f'[分组上限 LIMIT     ] {os.environ.get("LIMIT_PER_BRAND", os.environ.get("LIMIT_PER_TASK", "使用代码默认值"))}')
    print('-' * 60)
    print('如果这是一个"新任务"（换关键词 / 换时间范围 / 换采集上限），')
    print('请先按 Ctrl+C 停止，修改 JOB_NAME 后再运行。')
    print('如果是"继续上次中断的任务"，直接等待开始即可。')
    print('=' * 60)

    process = CrawlerProcess(settings)
    process.crawl(TweetSpiderByKeyword)
    process.start()

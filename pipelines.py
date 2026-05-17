# -*- coding: utf-8 -*-
import csv
import datetime
import os
import time

# 定义 CSV 的列名（顺序即为 CSV 中的列顺序）
CSV_FIELDS = [
    'task_id',
    'brand_id',
    'arm',
    'kw_type',
    'window',
    'keyword',
    'search_start_time',
    'search_end_time',
    'time_bucket_start',
    'time_bucket_end',
    'brand_limit',
    'tweet_id',
    'mblogid',
    'created_at',
    'content',
    'source',
    'ip_location',
    'reposts_count',
    'comments_count',
    'attitudes_count',
    'pic_num',
    'is_retweet',
    'retweet_id',
    'url',
    'user_id',
    'user_name',
    'user_verified',
    'user_location',
    'user_followers_count',
    'user_friends_count',
    'crawl_time',
]


class CsvWriterPipeline(object):
    """
    将采集到的微博数据保存为 CSV 文件
    文件保存在 output/ 文件夹，文件名含爬虫名称和启动时间
    """

    def __init__(self):
        self.file = None
        self.writer = None
        if not os.path.exists('output'):
            os.mkdir('output')

    def process_item(self, item, spider):
        if not self.file:
            # 文件名跟随 JOB_NAME，同一个任务始终写同一个文件，支持断点续爬时追加
            job_name = spider.settings.get('JOB_NAME', 'default')
            file_name = f'{spider.name}_{job_name}.csv'
            file_path = f'output/{file_name}'
            file_exists = os.path.exists(file_path) and os.path.getsize(file_path) > 0
            if file_exists:
                with open(file_path, 'rt', encoding='utf-8-sig', newline='') as existing_file:
                    existing_header = next(csv.reader(existing_file), [])
                if existing_header != CSV_FIELDS:
                    raise ValueError(
                        f'{file_path} 的表头和当前 CSV 字段不一致。'
                        f'请修改 settings.py 里的 JOB_NAME 开始一个新任务，'
                        f'或同时删除 crawls/{job_name}/ 和 {file_path} 后重跑。'
                    )
            # 'at' 追加模式：续爬时新数据接在旧数据后面，不覆盖
            self.file = open(file_path, 'at', encoding='utf-8-sig', newline='')
            # utf-8-sig 让 Excel 打开中文时不乱码
            self.writer = csv.DictWriter(self.file, fieldnames=CSV_FIELDS, extrasaction='ignore')
            if not file_exists:
                self.writer.writeheader()

        user = item.get('user', {})

        row = {
            'task_id':             item.get('task_id', ''),
            'brand_id':            item.get('brand_id', ''),
            'arm':                 item.get('arm', ''),
            'kw_type':             item.get('kw_type', ''),
            'window':              item.get('window', ''),
            'keyword':             item.get('keyword', ''),
            'search_start_time':   item.get('search_start_time', ''),
            'search_end_time':     item.get('search_end_time', ''),
            'time_bucket_start':   item.get('time_bucket_start', ''),
            'time_bucket_end':     item.get('time_bucket_end', ''),
            'brand_limit':         item.get('brand_limit', ''),
            'tweet_id':            item.get('_id', ''),
            'mblogid':             item.get('mblogid', ''),
            'created_at':          item.get('created_at', ''),
            'content':             item.get('content', ''),
            'source':              item.get('source', ''),
            'ip_location':         item.get('ip_location', ''),
            'reposts_count':       item.get('reposts_count', 0),
            'comments_count':      item.get('comments_count', 0),
            'attitudes_count':     item.get('attitudes_count', 0),
            'pic_num':             item.get('pic_num', 0),
            'is_retweet':          item.get('is_retweet', False),
            'retweet_id':          item.get('retweet_id', ''),
            'url':                 item.get('url', ''),
            'user_id':             user.get('_id', ''),
            'user_name':           user.get('nick_name', ''),
            'user_verified':       user.get('verified', False),
            'user_location':       user.get('location', ''),
            'user_followers_count': user.get('followers_count', 0),
            'user_friends_count':  user.get('friends_count', 0),
            'crawl_time':          datetime.datetime.fromtimestamp(int(time.time())).strftime('%Y-%m-%d %H:%M:%S'),
        }

        self.writer.writerow(row)
        self.file.flush()
        return item

    def close_spider(self, spider):
        if self.file:
            self.file.close()

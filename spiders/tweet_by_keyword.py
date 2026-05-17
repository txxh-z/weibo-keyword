#!/usr/bin/env python
# encoding: utf-8
import datetime
import json
import os
import re
from urllib.parse import quote

from scrapy import Spider, Request
from spiders.common import parse_tweet_info


class TweetSpiderByKeyword(Spider):
    """
    关键词搜索采集
    修改 start_requests() 里的 brands 和 windows 来控制关键词组和时间窗口
    """
    name = "tweet_spider_by_keyword"
    base_url = "https://s.weibo.com/"

    def __init__(self, task_ids=None, brand_ids=None, limit_per_brand=None, limit_per_task=None, is_split_by_hour=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        task_ids = task_ids or os.environ.get('TASK_IDS')
        brand_ids = brand_ids or os.environ.get('BRAND_IDS')
        limit_per_brand = limit_per_brand or os.environ.get('LIMIT_PER_BRAND') or limit_per_task or os.environ.get('LIMIT_PER_TASK')
        is_split_by_hour = is_split_by_hour or os.environ.get('IS_SPLIT_BY_HOUR')

        self.only_task_ids = self._parse_csv_arg(task_ids)
        self.only_brand_ids = self._parse_csv_arg(brand_ids)
        self.limit_per_brand_override = int(limit_per_brand) if limit_per_brand else None
        if is_split_by_hour is None:
            self.is_split_by_hour_override = None
        else:
            self.is_split_by_hour_override = str(is_split_by_hour).lower() in ('1', 'true', 'yes')
        self.brand_limits = {}
        self.brand_item_counts = {}
        self.limit_logged_brand_ids = set()

    @staticmethod
    def _parse_csv_arg(value):
        if not value:
            return None
        return {item.strip() for item in value.split(',') if item.strip()}

    def start_requests(self):
        # -----------------------------------------------
        # 在这里配置关键词组。kw_en 为 None 时，不生成英文关键词任务。
        # brand_id/arm 只是沿用字段名，也可以理解为 group_id/group_name。
        brands = [
            {"brand_id": "example_topic_cn", "arm": "demo", "kw_zh": "示例关键词", "kw_en": None},
            {"brand_id": "example_topic_bilingual", "arm": "demo", "kw_zh": "人工智能", "kw_en": "AI"},
        ]

        # 在这里配置时间窗口。window 会写入 CSV。
        windows = [
            {
                "window": "example_day",
                "start_time": datetime.datetime(year=2024, month=1, day=1, hour=0),
                "end_time": datetime.datetime(year=2024, month=1, day=2, hour=0),
            },
        ]

        # 每个关键词组最多写入 100 条 raw posts；不做跨 task 去重。
        limit_per_brand = self.limit_per_brand_override or 100
        is_split_by_hour = True if self.is_split_by_hour_override is None else self.is_split_by_hour_override

        tasks = self._build_tasks(brands, windows, limit_per_brand, is_split_by_hour)
        if self.only_brand_ids:
            known_brand_ids = {brand["brand_id"] for brand in brands}
            missing_brand_ids = self.only_brand_ids - known_brand_ids
            if missing_brand_ids:
                raise ValueError(f"指定的 brand_id 不存在: {', '.join(sorted(missing_brand_ids))}")
            tasks = [task for task in tasks if task["brand_id"] in self.only_brand_ids]
        if self.only_task_ids:
            missing_task_ids = self.only_task_ids - {task["task_id"] for task in tasks}
            if missing_task_ids:
                raise ValueError(f"指定的 task_id 不存在: {', '.join(sorted(missing_task_ids))}")
            tasks = [task for task in tasks if task["task_id"] in self.only_task_ids]
        # -----------------------------------------------

        for brand in brands:
            brand_id = brand["brand_id"]
            if self.only_brand_ids and brand_id not in self.only_brand_ids:
                continue
            self.brand_limits[brand_id] = limit_per_brand
            self.brand_item_counts[brand_id] = 0

        for task in tasks:
            task_id = task["task_id"]
            keyword = task["keyword"]
            start_time = task["start_time"]
            end_time = task["end_time"]
            limit = task.get("brand_limit")
            is_split_by_hour = task.get("is_split_by_hour", True)

            if start_time >= end_time:
                raise ValueError(f"{task_id} 的 start_time 必须早于 end_time")
            if limit is not None and limit <= 0:
                self.logger.warning(f"{task['brand_id']} 的 brand_limit 小于等于 0，已跳过")
                continue

            if not is_split_by_hour:
                yield self._build_search_request(
                    task=task,
                    start_time=start_time,
                    end_time=end_time,
                    task_start_time=start_time,
                    task_end_time=end_time,
                )
            else:
                time_cur = start_time
                while time_cur < end_time:
                    bucket_end_time = min(time_cur + datetime.timedelta(hours=1), end_time)
                    yield self._build_search_request(
                        task=task,
                        start_time=time_cur,
                        end_time=bucket_end_time,
                        task_start_time=start_time,
                        task_end_time=end_time,
                    )
                    time_cur = bucket_end_time

    @staticmethod
    def _build_tasks(brands, windows, limit_per_brand, is_split_by_hour):
        tasks = []
        seen_task_ids = set()
        for brand in brands:
            for window in windows:
                for kw_type, keyword in (("zh", brand.get("kw_zh")), ("en", brand.get("kw_en"))):
                    if not keyword:
                        continue
                    task_id = f'{brand["brand_id"]}_{kw_type}_{window["window"]}'
                    if task_id in seen_task_ids:
                        raise ValueError(f"task_id 不能重复: {task_id}")
                    seen_task_ids.add(task_id)
                    tasks.append({
                        "task_id": task_id,
                        "brand_id": brand["brand_id"],
                        "arm": brand["arm"],
                        "kw_type": kw_type,
                        "window": window["window"],
                        "keyword": keyword,
                        "start_time": window["start_time"],
                        "end_time": window["end_time"],
                        "brand_limit": limit_per_brand,
                        "is_split_by_hour": is_split_by_hour,
                    })
        return tasks

    def _build_search_request(self, task, start_time, end_time, task_start_time, task_end_time):
        _start_time = start_time.strftime("%Y-%m-%d-%H")
        _end_time = end_time.strftime("%Y-%m-%d-%H")
        keyword = task["keyword"]
        url = f"{self.base_url}weibo?q={quote(keyword)}&timescope=custom%3A{_start_time}%3A{_end_time}&page=1"
        return Request(url, callback=self.parse, meta={
            "task_id": task["task_id"],
            "brand_id": task["brand_id"],
            "arm": task["arm"],
            "kw_type": task["kw_type"],
            "window": task["window"],
            "keyword": keyword,
            "search_start_time": task_start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "search_end_time": task_end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "time_bucket_start": start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "time_bucket_end": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "brand_limit": task["brand_limit"],
        })

    def parse(self, response, **kwargs):
        if self._is_task_done(response.meta):
            return

        html = response.text
        if '<p>抱歉，未找到相关结果。</p>' in html:
            self.logger.info(f'no search result. url: {response.url}')
            return
        tweets_infos = re.findall('<div class="from"\s+>(.*?)</div>', html, re.DOTALL)
        for tweets_info in tweets_infos:
            if self._is_task_done(response.meta):
                return

            tweet_ids = re.findall(r'weibo\.com/\d+/(.+?)\?refer_flag=1001030103_" ', tweets_info)
            for tweet_id in tweet_ids:
                if self._is_task_done(response.meta):
                    return
                url = f"https://weibo.com/ajax/statuses/show?id={tweet_id}"
                yield Request(url, callback=self.parse_tweet, meta=response.meta, priority=10, dont_filter=True)
        next_page = re.search('<a href="(.*?)" class="next">下一页</a>', html)
        if next_page and not self._is_task_done(response.meta):
            url = "https://s.weibo.com" + next_page.group(1)
            yield Request(url, callback=self.parse, meta=response.meta)

    def parse_tweet(self, response):
        if self._is_task_done(response.meta):
            return

        data = json.loads(response.text)
        item = parse_tweet_info(data)
        self._fill_task_fields(item, response.meta)
        if item['isLongText']:
            url = "https://weibo.com/ajax/statuses/longtext?id=" + item['mblogid']
            yield Request(url, callback=self.parse_long_tweet, meta={'item': item}, priority=20, dont_filter=True, headers={
                'Referer': 'https://weibo.com/',
                'X-Requested-With': 'XMLHttpRequest'
            })
        else:
            limited_item = self._limit_item(item)
            if limited_item:
                yield limited_item

    def parse_long_tweet(self, response):
        item = response.meta['item']
        data = json.loads(response.text)['data']
        item['content'] = data['longTextContent']

        limited_item = self._limit_item(item)
        if limited_item:
            yield limited_item

    @staticmethod
    def _fill_task_fields(item, meta):
        item['task_id'] = meta['task_id']
        item['brand_id'] = meta['brand_id']
        item['arm'] = meta['arm']
        item['kw_type'] = meta['kw_type']
        item['window'] = meta['window']
        item['keyword'] = meta['keyword']
        item['search_start_time'] = meta['search_start_time']
        item['search_end_time'] = meta['search_end_time']
        item['time_bucket_start'] = meta['time_bucket_start']
        item['time_bucket_end'] = meta['time_bucket_end']
        item['brand_limit'] = meta['brand_limit']

    def _is_task_done(self, meta):
        brand_id = meta['brand_id']
        limit = self.brand_limits.get(brand_id)
        return limit is not None and self.brand_item_counts.get(brand_id, 0) >= limit

    def _limit_item(self, item):
        brand_id = item['brand_id']
        limit = self.brand_limits.get(brand_id)
        current_count = self.brand_item_counts.get(brand_id, 0)
        if limit is not None and current_count >= limit:
            if brand_id not in self.limit_logged_brand_ids:
                self.logger.info(f'{brand_id} 已达到关键词组采集上限 {limit} 条')
                self.limit_logged_brand_ids.add(brand_id)
            return None

        self.brand_item_counts[brand_id] = current_count + 1
        if limit is not None and self.brand_item_counts[brand_id] >= limit:
            self.logger.info(f'{brand_id} 已达到关键词组采集上限 {limit} 条')
            self.limit_logged_brand_ids.add(brand_id)
        return item

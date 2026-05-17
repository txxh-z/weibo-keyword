# Weibo Keyword Spider

一个基于 Scrapy 的微博关键词搜索爬虫。项目聚焦于“关键词组 × 时间窗口”的批量采集，结果写入 CSV，并支持中断后续爬。

本项目最初参考并改造自 [nghuyong/WeiboSpider](https://github.com/nghuyong/WeiboSpider)。原项目是 MIT License，本仓库保留上游版权声明；公开版本只保留关键词搜索相关逻辑，不包含个人 Cookie、采集结果、断点队列或特定研究配置。

## 功能

- 按关键词和自定义时间范围采集微博搜索结果
- 将一个关键词组自动展开为多个 task：中文关键词、可选英文关键词、多个时间窗口
- 可按小时切分搜索范围，降低单个搜索页的结果遗漏风险
- 支持 `JOB_NAME` 断点续爬：中断后使用同一个任务名继续
- 支持多个 session：修改 `JOB_NAME` 即可开启新的断点目录和输出文件
- 支持环境变量过滤部分关键词组或 task，方便多台机器并行运行
- 输出 CSV，字段包含微博内容、互动数、用户基础信息、关键词组和时间窗口信息

## 目录结构

```text
.
├── main.py
├── settings.py
├── pipelines.py
├── requirements.txt
├── cookie.example.txt
└── spiders/
    ├── __init__.py
    ├── common.py
    └── tweet_by_keyword.py
```

运行后会自动生成：

```text
output/    # CSV 结果，不入库
crawls/    # Scrapy 断点续爬状态，不入库
cookie.txt # 你的微博 Cookie，不入库
```

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 配置 Cookie

两种方式任选一种：

```bash
export WEIBO_COOKIE='your_cookie_here'
```

或：

```bash
cp cookie.example.txt cookie.txt
# 打开 cookie.txt，替换成你自己的 Cookie
```

`cookie.txt` 已经写入 `.gitignore`，不要把真实 Cookie 提交到公开仓库。

## 配置关键词和时间窗口

打开 `spiders/tweet_by_keyword.py`，修改 `start_requests()` 顶部的三个配置：

```python
brands = [
    {"brand_id": "example_topic_cn", "arm": "demo", "kw_zh": "示例关键词", "kw_en": None},
    {"brand_id": "example_topic_bilingual", "arm": "demo", "kw_zh": "人工智能", "kw_en": "AI"},
]

windows = [
    {
        "window": "example_day",
        "start_time": datetime.datetime(year=2024, month=1, day=1, hour=0),
        "end_time": datetime.datetime(year=2024, month=1, day=2, hour=0),
    },
]

limit_per_brand = 100
is_split_by_hour = True
```

字段说明：

| 字段 | 含义 |
|---|---|
| `brand_id` | 关键词组 ID。字段名沿用原实现，也可以理解为 `group_id` |
| `arm` | 分组标签。可用于标记实验组、主题组、批次等 |
| `kw_zh` | 中文搜索关键词 |
| `kw_en` | 英文搜索关键词。设为 `None` 时不生成英文 task |
| `window` | 时间窗口 ID，会写入 CSV |
| `start_time` / `end_time` | 搜索时间范围 |
| `limit_per_brand` | 每个关键词组最多写入的 raw posts 数 |
| `is_split_by_hour` | 是否按小时拆分搜索范围 |

## 运行

```bash
python main.py
```

运行时可以用环境变量覆盖部分配置：

```bash
JOB_NAME=demo_run BRAND_IDS=example_topic_cn LIMIT_PER_BRAND=20 python main.py
```

常用环境变量：

| 变量 | 含义 |
|---|---|
| `JOB_NAME` | 输出 CSV 和断点目录名称，默认 `default` |
| `BRAND_IDS` | 只运行指定关键词组，逗号分隔 |
| `TASK_IDS` | 只运行指定 task，逗号分隔 |
| `LIMIT_PER_BRAND` | 临时覆盖每个关键词组写入上限 |
| `LIMIT_PER_TASK` | 兼容旧变量名，效果同 `LIMIT_PER_BRAND` |
| `IS_SPLIT_BY_HOUR` | 是否按小时切分，`true` 或 `false` |
| `WEIBO_COOKIE` | 直接从环境变量传入 Cookie |
| `WEIBO_COOKIE_FILE` | 指定 Cookie 文件路径，默认 `cookie.txt` |

## 断点续爬和 session

`JOB_NAME` 同时控制两件事：

- `crawls/{JOB_NAME}/`：Scrapy 的请求指纹和队列状态
- `output/tweet_spider_by_keyword_{JOB_NAME}.csv`：CSV 输出文件

同一个 `JOB_NAME` 用于继续上次中断的任务。换关键词、换时间窗口、换采集上限或想重新开始时，请使用新的 `JOB_NAME`，或者同时删除对应的 `crawls/{JOB_NAME}/` 和 CSV 文件。

## 输出字段

CSV 会包含 task 信息、关键词组信息、微博正文、互动数、发布来源、IP 属地、微博链接、用户基础信息和采集时间等字段。字段顺序定义在 `pipelines.py` 的 `CSV_FIELDS`。

## 注意

- 不要提交真实 Cookie、输出 CSV、断点队列或本地虚拟环境
- Cookie 过期后可能出现 0 条数据或缺数据，请更新 Cookie 并使用新的 `JOB_NAME`
- 采集频率应保持保守，并遵守目标网站服务条款和当地法律法规

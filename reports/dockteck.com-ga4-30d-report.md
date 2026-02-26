# dockteck.com - GA4（近 30 天数据报告）

- **Property**: `properties/337059212`
- **显示名**: dockteck.com - GA4
- **账号**: `accounts/245294732`
- **时区**: Asia/Shanghai
- **币种**: CNY
- **日期范围**: 近 30 天（`30daysAgo` ~ `yesterday`）

## 总览（近 30 天）

- **活跃用户（Active Users）**: **4987**
- **事件数（Event Count）**: **23961**

## 趋势图（按天）

> 说明：以下日期为 GA Data API 返回的 `date`（YYYYMMDD），已在图表横轴中简写为 `MM-DD`。

### 活跃用户（Active Users / day）

```mermaid
xychart-beta
  title "Active Users (Daily) — Last 30 Days"
  x-axis ["12-08","12-09","12-10","12-11","12-12","12-13","12-14","12-15","12-16","12-17","12-18","12-19","12-20","12-21","12-22","12-23","12-24","12-25","12-26","12-27","12-28","12-29","12-30","12-31","01-01","01-02","01-03","01-04","01-05","01-06"]
  y-axis "activeUsers" 0 --> 260
  line [187,132,161,150,171,206,194,109,235,107,189,148,253,177,120,228,182,129,111,202,116,194,163,135,164,185,149,185,162,185]
```

### 事件数（Event Count / day）

```mermaid
xychart-beta
  title "Event Count (Daily) — Last 30 Days"
  x-axis ["12-08","12-09","12-10","12-11","12-12","12-13","12-14","12-15","12-16","12-17","12-18","12-19","12-20","12-21","12-22","12-23","12-24","12-25","12-26","12-27","12-28","12-29","12-30","12-31","01-01","01-02","01-03","01-04","01-05","01-06"]
  y-axis "eventCount" 0 --> 1250
  line [927,667,817,749,881,1047,933,570,1204,548,869,625,871,785,482,1109,824,624,530,959,542,927,812,683,753,865,696,875,851,936]
```

## Top 10 国家（按活跃用户，近 30 天）

```mermaid
xychart-beta
  title "Top Countries by Active Users — Last 30 Days"
  x-axis ["US","CN","SG","IN","RO","DE","UK","NL","CA","ES"]
  y-axis "activeUsers" 0 --> 2600
  bar [2427,537,392,295,205,143,126,90,87,84]
```

| 排名 | 国家 | 活跃用户 | 事件数 |
|---:|---|---:|---:|
| 1 | United States | 2427 | 12350 |
| 2 | China | 537 | 2293 |
| 3 | Singapore | 392 | 508 |
| 4 | India | 295 | 1278 |
| 5 | Romania | 205 | 879 |
| 6 | Germany | 143 | 1156 |
| 7 | United Kingdom | 126 | 681 |
| 8 | Netherlands | 90 | 370 |
| 9 | Canada | 87 | 547 |
| 10 | Spain | 84 | 423 |

## Top 10 事件（按事件数，近 30 天）

```mermaid
xychart-beta
  title "Top Events by Event Count — Last 30 Days"
  x-axis ["page_view","session_start","first_visit","user_engagement","view_item","scroll","click","file_download","begin_checkout","add_to_cart"]
  y-axis "eventCount" 0 --> 8000
  bar [7462,4893,4635,4163,1481,874,171,141,55,40]
```

| 排名 | eventName | 事件数 |
|---:|---|---:|
| 1 | page_view | 7462 |
| 2 | session_start | 4893 |
| 3 | first_visit | 4635 |
| 4 | user_engagement | 4163 |
| 5 | view_item | 1481 |
| 6 | scroll | 874 |
| 7 | click | 171 |
| 8 | file_download | 141 |
| 9 | begin_checkout | 55 |
| 10 | add_to_cart | 40 |

## Top 10 渠道（sessionSourceMedium，按活跃用户，近 30 天）

```mermaid
xychart-beta
  title "Top sessionSourceMedium by Active Users — Last 30 Days"
  x-axis ["direct","google","not set","bing","ddg","n/a","chatgpt","yahoo","ecosia","yandex"]
  y-axis "activeUsers" 0 --> 3100
  bar [2945,1072,546,279,40,19,17,15,11,9]
```

| 排名 | sessionSourceMedium | 活跃用户 | 事件数 |
|---:|---|---:|---:|
| 1 | (direct) / (none) | 2945 | 13614 |
| 2 | google / organic | 1072 | 6685 |
| 3 | (not set) | 546 | 1097 |
| 4 | bing / organic | 279 | 1615 |
| 5 | duckduckgo / organic | 40 | 237 |
| 6 | (data not available) | 19 | 130 |
| 7 | chatgpt.com / (not set) | 17 | 80 |
| 8 | yahoo / organic | 15 | 128 |
| 9 | ecosia.org / organic | 11 | 57 |
| 10 | yandex.ru / referral | 9 | 52 |

## 实时快照（Realtime）

### 当前活跃用户（按国家）

```mermaid
xychart-beta
  title "Realtime Active Users by Country (Snapshot)"
  x-axis ["United States"]
  y-axis "activeUsers" 0 --> 5
  bar [2]
```

## 数据来源 / 口径说明

- 本报告数据来自 **Google Analytics Data API**（通过 `analytics_mcp` MCP 工具调用）。
- `activeUsers` 为所选时间范围内的活跃用户（去重口径），按日图表为每日的活跃用户；“总览”的 `activeUsers=4987` 为整个 30 天区间口径（非按日累加）。
- 如需补充：**收入、转化、漏斗、Landing Page、按设备/浏览器**等维度的图表，我可以基于同一属性继续生成扩展章节。



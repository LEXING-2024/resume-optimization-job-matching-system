import logging
import random
import re
import time
import csv
import os
from urllib.parse import urlparse, parse_qs, quote
from DrissionPage import ChromiumPage
from DrissionPage._configs.chromium_options import ChromiumOptions
from DrissionPage.errors import PageDisconnectedError, ElementNotFoundError

# ===================== 日志配置 =====================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding="utf8",
    filemode='a'
)
console_handler = logging.StreamHandler()
logger = logging.getLogger(__name__)
logger.addHandler(console_handler)

# ===================== 浏览器配置 =====================
edge_path = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

co = ChromiumOptions()
co.set_browser_path(edge_path)
co.set_local_port(9112)
co.set_user_data_path(r'D:\crawl_edge_browser2')  # 永久保留登录状态
co.no_imgs()  # 不加载图片，提速
co.headless(False)  # 显示浏览器

page = ChromiumPage(addr_or_opts=co)


# ===================== 清洗函数 =====================
def clean_desc(text):
    """清除职位描述中的干扰词（如BOSS直聘、kanzhun等）"""
    if not text:
        return text
    noise_words = ['BOSS直聘', 'BOSS', 'boss', 'kanzhun', '直聘']
    for word in noise_words:
        text = text.replace(word, '')
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_company_from_attr(attr_text):
    """从 boss-info-attr 文本中提取公司名（格式：公司名 · 职位）"""
    if not attr_text:
        return ''
    parts = attr_text.split('·')
    return parts[0].strip() if parts else ''


# ===================== 解析URL中的职位类型 =====================
def get_job_type_from_url(url):
    """根据URL参数 jobType 返回职位类型（如实习、全职、兼职等）"""
    try:
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        job_type_code = params.get('jobType', [''])[0]

        # BOSS直聘职位类型编码映射
        type_map = {
            '1901': '全职',
            '1902': '实习',
            '1903': '兼职',
        }
        return type_map.get(job_type_code, '未知')
    except Exception as e:
        logger.warning(f"解析职位类型失败: {e}")
        return '未知'


# ===================== 文件写入函数（追加模式） =====================
CSV_FILENAME = 'boss_python_jobs.csv'
header_written = os.path.isfile(CSV_FILENAME)


def append_to_csv(data_dict):
    """将一条数据追加到CSV文件（自动处理表头）"""
    global header_written
    fieldnames = ['job_name', 'salary', 'tags', 'description', 'company', 'address', 'url', 'job_type']
    with open(CSV_FILENAME, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not header_written:
            writer.writeheader()
            header_written = True
        writer.writerow(data_dict)


# ===================== 配置参数 =====================
# 城市列表（BOSS直聘 city 参数，这里提供几个主要城市）
CITIES = [
    {'name': '广州', 'code': '101280600'},
    {'name': '深圳', 'code': '101280100'},
    {'name': '北京', 'code': '101010100'},
    {'name': '上海', 'code': '101020100'},
    {'name': '杭州', 'code': '101210100'},
    # 可继续添加更多城市
]

# 职位关键词列表
KEYWORDS = [
    # '教师',
    # '培训讲师',
    # 销售行业
    # '销售',
    # '大客户销售',
    # '电话销售',
    # '销售经理',
    # '销售顾问',
    'Java开发',
    # '前端开发',
    # '会计',
    '财务',
    # '出纳',
    "设计",
    'UI设计师',
    '平面设计',
    # '室内设计',
    # 医疗健康
    '护士',
    '医生',
]

# 职位类型（保持不变，这里使用实习）
JOB_TYPE = '1902'  # 1901=全职，1902=实习，1903=兼职

# ===================== 主循环：遍历城市和关键词 =====================
for city in CITIES:
    for keyword in KEYWORDS:
        # 动态构造搜索 URL
        encoded_keyword = quote(keyword)
        START_URL = f'https://www.zhipin.com/web/geek/jobs?city={city["code"]}&jobType={JOB_TYPE}&query={encoded_keyword}'

        logger.info(f"开始抓取：城市={city['name']}({city['code']})，关键词={keyword}，类型编码={JOB_TYPE}")
        current_job_type = get_job_type_from_url(START_URL)
        logger.info(f"当前抓取职位类型: {current_job_type}")

        # 访问搜索页
        page.get(START_URL)
        page.wait.ele_displayed('.job-card-box', timeout=10)
        page.wait.ele_displayed('.job-detail-container', timeout=10)

        processed_links = set()  # 每个组合重置已处理链接

        while True:
            cards = page.eles('.job-card-box')
            new_found = 0

            for card in cards:
                try:
                    job_link = card.ele('.job-name')
                    if not job_link:
                        continue
                    href = job_link.attr('href')
                    if href in processed_links:
                        continue
                except (PageDisconnectedError, ElementNotFoundError) as e:
                    logger.warning(f"卡片失效，跳过: {e}")
                    continue

                try:
                    card.scroll.to_see()
                    time.sleep(random.uniform(0.5, 1.2))
                    job_link.click()
                except Exception as e:
                    logger.warning(f"点击失败: {e}")
                    continue

                try:
                    page.wait.ele_displayed('.job-detail-container .job-name', timeout=5)
                    time.sleep(1)
                except Exception as e:
                    logger.warning(f"右侧详情加载超时: {e}")
                    continue

                detail_container = page.ele('.job-detail-container')
                if not detail_container:
                    logger.warning("未找到右侧详情容器")
                    continue

                try:
                    job_name = detail_container.ele('.job-name').text if detail_container.ele('.job-name') else ''
                    salary = detail_container.ele('.job-salary').text if detail_container.ele('.job-salary') else ''
                    tags = [li.text for li in detail_container.eles('.job-label-list li')]
                    desc = detail_container.ele('.desc').text if detail_container.ele('.desc') else ''
                    desc = clean_desc(desc)

                    boss_attr = detail_container.ele('.boss-info-attr')
                    if boss_attr:
                        company = extract_company_from_attr(boss_attr.text)
                    else:
                        company = ''

                    address = detail_container.ele('.job-address-desc').text if detail_container.ele(
                        '.job-address-desc') else ''
                except Exception as e:
                    logger.warning(f"提取详情信息失败: {e}")
                    continue

                # 组装数据（新增 job_type 字段）
                data_item = {
                    'job_name': job_name,
                    'salary': salary,
                    'tags': tags,
                    'description': desc,
                    'company': company,
                    'address': address,
                    'url': href,
                    'job_type': current_job_type
                }

                # 立即追加到文件
                append_to_csv(data_item)

                logger.info(f"职位：{job_name} | 薪资：{salary} | 公司：{company} | 类型：{current_job_type}")
                logger.info(f"技能标签：{tags}")
                logger.info(f"地址：{address}")
                logger.info(f"描述：{desc[:100]}...")
                logger.info('-' * 50)

                processed_links.add(href)
                new_found += 1

                time.sleep(random.uniform(0.5, 1))

            # 翻页/滚动逻辑保持不变
            if new_found == 0:
                before_scroll = len(page.eles('.job-card-box'))
                page.scroll.to_bottom()
                time.sleep(random.uniform(2, 3))
                after_scroll = len(page.eles('.job-card-box'))
                if after_scroll > before_scroll:
                    continue
                else:
                    logger.info("已加载全部职位，退出当前组合。")
                    break

logger.info(f"所有城市和关键词爬取完成，数据已保存至 {CSV_FILENAME}")
page.quit()
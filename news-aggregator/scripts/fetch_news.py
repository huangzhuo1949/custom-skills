#!/usr/bin/env python3
"""
新闻聚合抓取脚本 - 5家媒体 (联合早报、中时电子报、NYT、WSJ、WaPo)

用法:
  python3 fetch_news.py [--date YYYY-MM-DD] [--output-dir /path/to/dir]

输出:
  - stdout 仅输出保存后的 Markdown 文件路径（单行）
  - 保存完整 Markdown 到 output-dir/<date>.md
  - 保存结构化数据到 output-dir/<date>.json

改进:
  - NYT/WaPo 使用 Google News RSS 代替直接 RSS（解决网络封锁）
  - 仅抓取最近24小时的新闻
  - 中时电子报繁体标题自动转简体
"""

import urllib.request
import re
import json
import sys
import os
import html as html_lib
import argparse
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime


HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8',
}

DEFAULT_OUTPUT_DIR = os.path.expanduser('/home/huangzhuo/private/news')


# ─────────────────────── 繁体→简体 常用字映射 ─────────────────────────
# 覆盖新闻标题中高频繁体字（~500字），用 str.maketrans 一次性转换，性能优于逐字替换
_T2S_MAP = {
    '國':'国','際':'际','經':'经','濟':'济','軍':'军','實':'实','總':'总',
    '統':'统','選':'选','舉':'举','報':'报','導':'导','記':'记','調':'调',
    '發':'发','現':'现','問':'问','題':'题','議':'议','計':'计','畫':'画',
    '關':'关','於':'于','據':'据','對':'对','運':'运','動':'动','製':'制',
    '貿':'贸','環':'环','響':'响','應':'应','準':'准','備':'备','處':'处',
    '聯':'联','衝':'冲','擊':'击','認':'认','為':'为','開':'开','個':'个',
    '區':'区','領':'领','當':'当','該':'该','識':'识','強':'强','維':'维',
    '護':'护','討':'讨','論':'论','財':'财','務':'务','執':'执','結':'结',
    '構':'构','觀':'观','點':'点','態':'态','積':'积','極':'极','優':'优',
    '勢':'势','壓':'压','雜':'杂','創':'创','傳':'传','機':'机','採':'采',
    '廣':'广','適':'适','歷':'历','數':'数','圖':'图','書':'书','館':'馆',
    '體':'体','驗':'验','產':'产','業':'业','針':'针','標':'标','節':'节',
    '約':'约','組':'组','織':'织','歸':'归','臺':'台','勞':'劳','華':'华',
    '僑':'侨','學':'学','術':'术','達':'达','豐':'丰','責':'责','嘗':'尝',
    '專':'专','競':'竞','爭':'争','戰':'战','贊':'赞','穩':'稳','設':'设',
    '規':'规','貢':'贡','錄':'录','預':'预','億':'亿','萬':'万','審':'审',
    '諮':'咨','詢':'询','簡':'简','從':'从','損':'损','壞':'坏','後':'后',
    '車':'车','輛':'辆','鑑':'鉴','條':'条','寫':'写','農':'农','飛':'飞',
    '場':'场','長':'长','養':'养','雞':'鸡','觸':'触','電':'电','話':'话',
    '腦':'脑','彈':'弹','藥':'药','單':'单','獨':'独','義':'义','監':'监',
    '獄':'狱','園':'园','鬥':'斗','豬':'猪','飼':'饲','價':'价','營':'营',
    '銷':'销','進':'进','階':'阶','項':'项','鏈':'链','類':'类','別':'别',
    '評':'评','顯':'显','鍵':'键','裝':'装','氣':'气','資':'资','訊':'讯',
    '網':'网','語':'语','盡':'尽','門':'门','檢':'检','質':'质','號':'号',
    '碼':'码','鑰':'钥','衛':'卫','飾':'饰','詞':'词','輸':'输','層':'层',
    '銜':'衔','雲':'云','頭':'头','夢':'梦','齊':'齐','黨':'党','儀':'仪',
    '樓':'楼','塊':'块','隊':'队','隨':'随','證':'证','燈':'灯','廠':'厂',
    '搶':'抢','奪':'夺','團':'团','鋼':'钢','鐵':'铁','決':'决','啟':'启',
    '參':'参','與':'与','權':'权','禍':'祸','盜':'盗','範':'范','廳':'厅',
    '測':'测','塵':'尘','種':'种','撥':'拨','幣':'币','幫':'帮','練':'练',
    '員':'员','帶':'带','習':'习','滿':'满','穀':'谷','陣':'阵','綫':'线',
    '盤':'盘','勝':'胜','負':'负','紀':'纪','蘭':'兰','閱':'阅','銳':'锐',
    '鋒':'锋','線':'线','鏡':'镜','試':'试',
    '張':'张','陳':'陈','劉':'刘','鄭':'郑','趙':'赵','黃':'黄','馬':'马',
    '許':'许','鍾':'钟','鄧':'邓','蕭':'萧','賴':'赖','龍':'龙','盧':'卢',
    '蔣':'蒋','韓':'韩','嚴':'严','蘇':'苏','龔':'龚',
    '兩':'两','們':'们','無':'无','時':'时','過':'过','這':'这','還':'还',
    '見':'见','買':'买','賣':'卖','說':'说','請':'请','讓':'让','變':'变',
    '東':'东','將':'将','雙':'双','隻':'只','難':'难','靈':'灵',
    '聽':'听','鎮':'镇','韌':'韧','興':'兴','灣':'湾','獻':'献','獲':'获',
    '漢':'汉','駐':'驻','騙':'骗','驅':'驱','殲':'歼','殺':'杀',
    '毀':'毁','歡':'欢','擴':'扩','擾':'扰','攔':'拦','攝':'摄',
    '擲':'掷','擬':'拟','擋':'挡','擔':'担','撐':'撑','撲':'扑','撈':'捞',
    '搗':'捣','連':'连','遠':'远','確':'确','陽':'阳','陰':'阴','離':'离',
    '餘':'余','補':'补','覽':'览','購':'购','趨':'趋','辦':'办',
    '漲':'涨','險':'险','頻':'频','額':'额','願':'愿','續':'续','緊':'紧',
    '縣':'县','縮':'缩','績':'绩','罰':'罚','傑':'杰','鄰':'邻','醫':'医',
    '釋':'释','紹':'绍','紐':'纽','給':'给','緣':'缘','編':'编','繡':'绣',
    '繳':'缴','罷':'罢','聰':'聪','聲':'声','腳':'脚','臉':'脸',
    '舊':'旧','舖':'铺','艙':'舱','萊':'莱','葉':'叶','蝦':'虾','螢':'萤',
    '覺':'觉','親':'亲','訂':'订','訓':'训','訪':'访','詐':'诈','詩':'诗',
    '詳':'详','誇':'夸','誠':'诚','課':'课','談':'谈','諸':'诸','謂':'谓',
    '謝':'谢','謹':'谨','譽':'誉','讀':'读','爐':'炉','瑣':'琐','畝':'亩',
    '療':'疗','禮':'礼','築':'筑','職':'职','歲':'岁','繼':'继','繩':'绳',
    '複':'复','齡':'龄','嘆':'叹','攬':'揽','閣':'阁','閥':'阀','閃':'闪',
    '閉':'闭','閑':'闲','間':'间','閘':'闸','閨':'闺','閩':'闽','閹':'阉',
    '閻':'阎','闆':'板','闈':'闱','闊':'阔','闌':'阑','闔':'阖','闖':'闯',
    '闡':'阐','闢':'辟','蹟':'迹','蹤':'踪','轉':'转','轟':'轰','辭':'辞',
    '遲':'迟','遷':'迁','遼':'辽','鄉':'乡','醬':'酱','鈴':'铃','銘':'铭',
    '鋪':'铺','錢':'钱','錯':'错','鍋':'锅','鎖':'锁','鐘':'钟','陸':'陆',
    '霧':'雾','靜':'静','頓':'顿','頗':'颇','顆':'颗','顏':'颜','顧':'顾',
    '風':'风','颱':'台','飄':'飘','飲':'饮','駕':'驾','騎':'骑','騰':'腾',
    '驚':'惊','髮':'发','鬆':'松','鬧':'闹','債':'债','偽':'伪','側':'侧',
    '傾':'倾','僅':'仅','嗎':'吗','嘩':'哗','嘮':'唠','噴':'喷','嚇':'吓',
    '圍':'围','墊':'垫','墜':'坠','壇':'坛','壘':'垒','壯':'壮','夠':'够',
    '奧':'奥','奮':'奋','妝':'妆','婦':'妇','嬰':'婴','孫':'孙','寶':'宝',
    '寬':'宽','屆':'届','屍':'尸','嶺':'岭','嶽':'岳','師':'师','幹':'干',
    '廟':'庙','廢':'废','廬':'庐','彎':'弯','彙':'汇','彌':'弥','徹':'彻',
    '恆':'恒','悅':'悦','慘':'惨','慣':'惯','憂':'忧','憑':'凭','憶':'忆',
    '懇':'恳','懲':'惩','懷':'怀','懼':'惧','戀':'恋','戲':'戏','戶':'户',
    '攜':'携','斃':'毙','斷':'断','曆':'历','曉':'晓','會':'会','棟':'栋',
    '楓':'枫','榮':'荣','槍':'枪','樂':'乐','歐':'欧','殘':'残','毆':'殴',
    '匯':'汇','協':'协','卻':'却','廁':'厕','來':'来','鳥':'鸟','齒':'齿',
    '龜':'龟','麗':'丽','籌':'筹',
    '賽':'赛','贏':'赢','輪':'轮','鐐':'镣','潛':'潜','緝':'缉','輝':'辉',
    '擊':'击','傳':'传','繫':'系','誌':'志','閤':'合','綬':'绶','繽':'缤',
    '紮':'扎','紛':'纷','紡':'纺','紋':'纹','紙':'纸','純':'纯','紗':'纱',
    '綁':'绑','綜':'综','綠':'绿','綱':'纲','網':'网','綻':'绽','緒':'绪',
    '緯':'纬','縫':'缝','縱':'纵','總':'总','繁':'繁','繃':'绷','繪':'绘',
    '纖':'纤','續':'续',
}
_T2S_TABLE = str.maketrans(_T2S_MAP)

def t2s(text):
    """繁体中文→简体中文转换"""
    return text.translate(_T2S_TABLE)


def fetch_url(url, timeout=20):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode('utf-8', errors='replace')


def clean_title(t):
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'^[《》「」【】\|\-\s]+', '', t)
    t = re.sub(r'[《》「」【】\|\-\s]+$', '', t)
    return t


def is_within_hours(pub_date_str, hours=36):
    """判断 pubDate 是否在最近 N 小时内"""
    try:
        pub_dt = parsedate_to_datetime(pub_date_str)
        now = datetime.now(timezone.utc)
        return (now - pub_dt) < timedelta(hours=hours)
    except Exception:
        return True  # 无法解析时默认保留


# ─────────────────────────── RSS 解析通用函数 ────────────────────────────

def parse_rss(xml_content, max_items=30, filter_hours=36):
    """解析 RSS/Atom XML，返回 [{title, url}] 列表，可选时间过滤"""
    items = re.findall(r'<item>(.*?)</item>', xml_content, re.DOTALL)
    if not items:
        items = re.findall(r'<entry>(.*?)</entry>', xml_content, re.DOTALL)
    news = []
    seen = set()
    for item in items[:max_items * 2]:  # 多取一些，过滤后可能减少
        # 标题（支持 CDATA）
        title_m = re.search(
            r'<title>(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?</title>', item, re.DOTALL
        )
        # 链接（优先 feedburner:origLink，其次 <link>，再次 perma guid）
        link_m = (
            re.search(r'<feedburner:origLink>(https?://[^<]+)</feedburner:origLink>', item)
            or re.search(r'<link>(https?://[^<]+)</link>', item)
            or re.search(r'<guid[^>]*isPermaLink="true"[^>]*>(https?://[^<]+)</guid>', item)
        )
        if not title_m or not link_m:
            continue
        title = html_lib.unescape(re.sub(r'\s+', ' ', title_m.group(1)).strip())
        link = link_m.group(1).strip()

        # 时间过滤
        if filter_hours:
            pubdate_m = re.search(r'<pubDate>(.*?)</pubDate>', item)
            if pubdate_m and not is_within_hours(pubdate_m.group(1), filter_hours):
                continue

        if len(title) < 8 or link in seen:
            continue
        seen.add(link)
        news.append({'title': title, 'url': link})
        if len(news) >= max_items:
            break
    return news


def parse_google_news_rss(xml_content, source_suffix, max_items=30):
    """
    解析 Google News RSS，返回 [{title, url}] 列表。
    Google News RSS 的 title 带有 " - Source Name" 后缀，需要去掉。
    Google News when:1d 参数已确保只返回最近1天的新闻。
    """
    items = re.findall(r'<item>(.*?)</item>', xml_content, re.DOTALL)
    news = []
    seen_titles = set()
    for item in items[:max_items * 2]:
        title_m = re.search(r'<title>(.*?)</title>', item, re.DOTALL)
        # Google News link 格式特殊：<link/>后跟URL，或 <link>URL</link>
        link_m = re.search(r'<link/>\s*(https?://[^\s<]+)', item)
        if not link_m:
            link_m = re.search(r'<link>(https?://[^\s<]+)</link>', item)
        if not title_m or not link_m:
            continue

        title = html_lib.unescape(title_m.group(1).strip())
        link = link_m.group(1).strip()

        # 去掉 Google News 添加的来源后缀，如 " - The New York Times"
        for suffix in source_suffix:
            title = re.sub(r'\s*-\s*' + re.escape(suffix) + r'$', '', title)

        title = title.strip()
        # 去重（基于标题，因为 Google News 链接是代理链接）
        title_key = title.lower()[:60]
        if len(title) < 8 or title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        news.append({'title': title, 'url': link})
        if len(news) >= max_items:
            break
    return news


# ─────────────────────────── 各媒体抓取 ────────────────────────────

def fetch_zaobao():
    """联合早报 - 实时新闻"""
    news = []
    seen = set()
    urls = [
        'https://www.zaobao.com.sg/realtime/china',
        'https://www.zaobao.com.sg/realtime/world',
        'https://www.zaobao.com.sg/realtime/singapore',
    ]
    for url in urls:
        try:
            html = fetch_url(url)
            matches = re.findall(
                r'href="(/news/[^"]+story\d+[^"]*)"[^>]*>([^<]{5,120})', html
            )
            for link, title in matches:
                title = clean_title(title)
                if title and link not in seen and len(title) > 4:
                    seen.add(link)
                    news.append({'title': title, 'url': f'https://www.zaobao.com.sg{link}'})
        except Exception:
            pass
    return news


def fetch_chinatimes():
    """中时电子报 - 即时新闻 + 国际（繁体→简体转换）"""
    news = []
    seen = set()
    urls = [
        'https://www.chinatimes.com/realtimenews/?chdtv',
        'https://www.chinatimes.com/world?chdtv',
    ]
    for url in urls:
        try:
            html = fetch_url(url)
            matches = re.findall(
                r'href="(https://www\.chinatimes\.com/(?:realtimenews|international)/\d+[^"]*)"'
                r'[^>]*>\s*([^<\n]{5,120})',
                html
            )
            if not matches:
                matches = re.findall(
                    r'href="(/(?:realtimenews|international)/\d+[^"]*)"[^>]*>\s*([^<\n]{5,120})',
                    html
                )
            for link, title in matches:
                title = clean_title(title)
                # 繁体→简体转换
                title = t2s(title)
                if title and link not in seen and len(title) > 4:
                    seen.add(link)
                    if link.startswith('/'):
                        link = 'https://www.chinatimes.com' + link
                    link = link.split('?')[0]
                    news.append({'title': title, 'url': link})
        except Exception:
            pass
    return news


def fetch_nytimes():
    """纽约时报 - 通过 Google News RSS（绕过直接访问限制）"""
    news = []
    # 主要方式：Google News RSS
    google_rss_url = (
        'https://news.google.com/rss/search?'
        'q=site:nytimes.com+when:1d&hl=en-US&gl=US&ceid=US:en'
    )
    try:
        xml = fetch_url(google_rss_url, timeout=15)
        news = parse_google_news_rss(xml, ['The New York Times', 'NYTimes.com'])
        if news:
            return news
    except Exception:
        pass

    # 备用方式：直接 RSS（可能被墙）
    rss_feeds = [
        'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
        'https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml',
    ]
    seen = set()
    for url in rss_feeds:
        try:
            xml = fetch_url(url, timeout=12)
            for art in parse_rss(xml, filter_hours=36):
                if art['url'] not in seen:
                    seen.add(art['url'])
                    news.append(art)
        except Exception:
            pass
    return news


def fetch_wsj():
    """华尔街日报 - RSS (World + Markets + US)，带时间过滤"""
    news = []
    seen = set()
    rss_feeds = [
        'https://feeds.content.dowjones.io/public/rss/RSSWorldNews',
        'https://feeds.content.dowjones.io/public/rss/RSSMarketsMain',
        'https://feeds.content.dowjones.io/public/rss/RSSWSJD',
    ]
    for url in rss_feeds:
        try:
            xml = fetch_url(url, timeout=12)
            for art in parse_rss(xml, filter_hours=36):
                if art['url'] not in seen:
                    seen.add(art['url'])
                    news.append(art)
        except Exception:
            pass

    # 如果直接 RSS 失败，用 Google News 备用
    if not news:
        try:
            google_url = (
                'https://news.google.com/rss/search?'
                'q=site:wsj.com+when:1d&hl=en-US&gl=US&ceid=US:en'
            )
            xml = fetch_url(google_url, timeout=15)
            news = parse_google_news_rss(
                xml, ['The Wall Street Journal', 'WSJ']
            )
        except Exception:
            pass
    return news


def fetch_washingtonpost():
    """华盛顿邮报 - 通过 Google News RSS（绕过直接访问限制）"""
    news = []
    # 主要方式：Google News RSS
    google_rss_url = (
        'https://news.google.com/rss/search?'
        'q=site:washingtonpost.com+when:1d&hl=en-US&gl=US&ceid=US:en'
    )
    try:
        xml = fetch_url(google_rss_url, timeout=15)
        news = parse_google_news_rss(
            xml, ['The Washington Post', 'Washington Post']
        )
        if news:
            return news
    except Exception:
        pass

    # 备用方式：直接 RSS（可能不通）
    rss_feeds = [
        'https://feeds.washingtonpost.com/rss/world',
        'https://feeds.washingtonpost.com/rss/national',
        'https://feeds.washingtonpost.com/rss/business',
    ]
    seen = set()
    for url in rss_feeds:
        try:
            xml = fetch_url(url, timeout=12)
            for art in parse_rss(xml, filter_hours=36):
                if art['url'] not in seen:
                    seen.add(art['url'])
                    news.append(art)
        except Exception:
            pass
    return news


# ─────────────────────────── 共同报道识别 ────────────────────────────

def extract_entities_zh(title):
    """提取中文标题关键实体（连续汉字 ≥2）"""
    entities = set(re.findall(r'[\u4e00-\u9fff]{2,10}', title))
    stopwords = {
        '报道', '表示', '认为', '指出', '发布', '公布', '宣布', '最新', '今日',
        '相关', '有关', '消息', '内容', '情况', '问题', '方面', '目前', '已经',
        '超链接', '新闻', '记者', '采访', '独家', '即时', '分析', '评论', '报告',
    }
    return entities - stopwords


def extract_entities_en(title):
    """提取英文标题关键实体（首字母大写词组）"""
    words = re.findall(r'\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\b', title)
    entities = set()
    for w in words:
        if len(w) > 3:
            entities.add(w.lower())
    return entities


# 跨语言关键词映射
CROSS_LANG_KEYWORDS = [
    (['特朗普', '川普'],          ['trump'],              'trump'),
    (['习近平', '习主席'],        ['xi jinping'],         'xi'),
    (['伊朗'],                   ['iran'],               'iran'),
    (['以色列'],                  ['israel'],             'israel'),
    (['俄罗斯', '俄乌'],          ['russia'],             'russia'),
    (['乌克兰'],                  ['ukraine'],            'ukraine'),
    (['台湾'],                   ['taiwan'],             'taiwan'),
    (['台积电'],                  ['tsmc'],               'tsmc'),
    (['美联储', '联准会'],        ['federal reserve'],    'fed'),
    (['关税'],                   ['tariff'],             'tariff'),
    (['朝鲜', '北韩'],            ['north korea'],        'north_korea'),
    (['沙特', '波斯湾', '海湾'],  ['saudi', 'gulf states', 'gulf'], 'gulf'),
    (['拉里贾尼'],               ['larijani'],           'larijani'),
    (['霍尔木兹'],               ['hormuz'],             'hormuz'),
    (['北约'],                   ['nato'],               'nato'),
    (['马斯克'],                  ['musk'],               'musk'),
    (['芬太尼', '芬太奴'],        ['fentanyl'],           'fentanyl'),
    (['加沙'],                   ['gaza'],               'gaza'),
    (['胡塞'],                   ['houthi'],             'houthi'),
    (['巴拿马'],                  ['panama'],             'panama'),
    (['朝中'],                   ['beijing pyongyang'],  'china_nk'),
    (['辉达', 'Nvidia', 'nvidia'], ['nvidia'],            'nvidia'),
    (['金正恩', '金委员长'],      ['kim jong un', 'kim'], 'kim'),
    (['世界棒球经典赛'],          ['world baseball classic'], 'wbc'),
]


def get_cross_lang_keys(title):
    """返回标题中出现的跨语言关键词的标准化 key 集合"""
    title_lower = title.lower()
    keys = set()
    for zh_kws, en_kws, norm_key in CROSS_LANG_KEYWORDS:
        matched = any(kw in title for kw in zh_kws) or any(kw in title_lower for kw in en_kws)
        if matched:
            keys.add(norm_key)
    return keys


def find_common_stories(all_sources):
    """
    识别多个信息源中的共同报道。
    策略：按每个 key 独立聚合，最后按 story 覆盖的源数量排序输出，
    避免将不同角度的同主题报道强行合并成一条。
    返回: list of {'key', 'sources': {source_name: {title, url}}}
    """
    article_keys = {}
    for source_name, articles in all_sources.items():
        for i, art in enumerate(articles):
            title = art['title']
            keys = get_cross_lang_keys(title)
            if any('\u4e00' <= c <= '\u9fff' for c in title):
                for ent in extract_entities_zh(title):
                    if len(ent) >= 3:
                        keys.add(ent)
            else:
                for ent in extract_entities_en(title):
                    if len(ent) > 5:
                        keys.add(ent)
            article_keys[(source_name, i)] = keys

    key_to_sources = {}
    for (source_name, i), keys in article_keys.items():
        for k in keys:
            if k not in key_to_sources:
                key_to_sources[k] = {}
            if source_name not in key_to_sources[k]:
                key_to_sources[k][source_name] = (i, all_sources[source_name][i])

    candidates = []
    for k, src_map in key_to_sources.items():
        if len(src_map) < 2:
            continue
        candidates.append({
            'key': k,
            'sources': {sname: art for sname, (_, art) in src_map.items()},
        })

    candidates.sort(key=lambda c: (-len(c['sources']), c['key']))

    seen_urls = set()
    result = []
    for cand in candidates:
        deduped = {
            sname: art for sname, art in cand['sources'].items()
            if art['url'] not in seen_urls
        }
        if len(deduped) < 2:
            continue
        for art in deduped.values():
            seen_urls.add(art['url'])
        result.append({'sources': deduped, 'key': cand['key']})

    return result


# ─────────────────────────── 格式化输出 ────────────────────────────

SOURCE_NAMES = {
    'zaobao':         '《联合早报网》',
    'chinatimes':     '《中时电子报》',
    'nytimes':        '《纽约时报》',
    'wsj':            '《华尔街日报》',
    'washingtonpost': '《华盛顿邮报》',
}

SOURCE_ORDER = ['zaobao', 'chinatimes', 'nytimes', 'wsj', 'washingtonpost']


def format_output(all_sources, common_stories, date_str):
    lines = [f'# 每日新闻聚合 - {date_str}', '']

    # 统计
    total = sum(len(arts) for arts in all_sources.values())
    lines.append(f'> 共抓取 {total} 条新闻，来自 {sum(1 for v in all_sources.values() if v)} 家媒体')
    lines.append('')

    # ── 共同报道（按参与媒体数降序）──
    if common_stories:
        common_stories.sort(key=lambda s: len(s['sources']), reverse=True)
        lines.append('## 多媒体共同报道')
        lines.append('')
        for i, story in enumerate(common_stories, 1):
            rep = next(
                (story['sources'][s] for s in SOURCE_ORDER if s in story['sources']), None
            )
            if not rep:
                continue
            src_labels = '、'.join(
                SOURCE_NAMES[s] for s in SOURCE_ORDER if s in story['sources']
            )
            lines.append(f'{i}. {rep["title"]}（{src_labels}）（超链接：{rep["url"]}）')
        lines.append('')

    # ── 各媒体独家 ──
    common_urls = {art['url'] for story in common_stories for art in story['sources'].values()}

    for sname in SOURCE_ORDER:
        articles = all_sources.get(sname, [])
        unique = [a for a in articles if a['url'] not in common_urls]
        if not unique:
            lines.append(f'## {SOURCE_NAMES[sname]}')
            lines.append('')
            lines.append('*无法获取或无最新新闻*')
            lines.append('')
            continue
        lines.append(f'## {SOURCE_NAMES[sname]}')
        lines.append('')
        for i, art in enumerate(unique[:15], 1):
            lines.append(f'{i}. {art["title"]}（超链接：{art["url"]}）')
        lines.append('')

    return '\n'.join(lines)


# ─────────────────────────── 主程序 ────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='新闻聚合抓取')
    parser.add_argument('--date', default=None, help='日期 YYYY-MM-DD，默认今天（UTC+8）')
    parser.add_argument('--output-dir', default=DEFAULT_OUTPUT_DIR,
                        help=f'输出目录 (默认: {DEFAULT_OUTPUT_DIR})')
    args = parser.parse_args()

    if args.date:
        date_str = args.date
    else:
        tz8 = timezone(timedelta(hours=8))
        date_str = datetime.now(tz8).strftime('%Y-%m-%d')

    print(f'[抓取日期: {date_str}]', file=sys.stderr)

    fetchers = {
        'zaobao':         fetch_zaobao,
        'chinatimes':     fetch_chinatimes,
        'nytimes':        fetch_nytimes,
        'wsj':            fetch_wsj,
        'washingtonpost': fetch_washingtonpost,
    }

    all_sources = {}
    for name, fn in fetchers.items():
        print(f'  正在抓取 {SOURCE_NAMES[name]}...', file=sys.stderr)
        try:
            articles = fn()
        except Exception as e:
            print(f'    → 失败: {e}', file=sys.stderr)
            articles = []
        all_sources[name] = articles
        status = f'{len(articles)} 条' if articles else '无法访问（已跳过）'
        print(f'    → {status}', file=sys.stderr)

    print('[识别共同报道...]', file=sys.stderr)
    common = find_common_stories(all_sources)
    print(f'  → 发现 {len(common)} 组共同报道', file=sys.stderr)

    output_text = format_output(all_sources, common, date_str)

    os.makedirs(args.output_dir, exist_ok=True)

    md_path = os.path.join(args.output_dir, f'{date_str}.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(output_text)

    json_path = os.path.join(args.output_dir, f'{date_str}.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            'date': date_str,
            'sources': {k: v[:25] for k, v in all_sources.items()},
            'common_stories': [
                {sn: art for sn, art in story['sources'].items()}
                for story in common
            ],
        }, f, ensure_ascii=False, indent=2)

    print(md_path)


if __name__ == '__main__':
    main()

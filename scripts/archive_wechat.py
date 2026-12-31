# /// script
# requires-python = ">=3.10"
# dependencies = ["beautifulsoup4>=4.12", "lxml>=5", "pillow>=10", "markdown-it-py>=3"]
# ///
"""本地公众号归档。uv run scripts/archive_wechat.py [--retry | --check | --reformat]
只访问资料表中的原链接及正文引用的微信图片。验证页不入库。
--import-dir 接受按资料表序号命名的浏览器导出 JSON（url、title、byline、body、img）。
"""
import argparse
import gzip
import hashlib
import html
import io
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit, unquote

from bs4 import BeautifulSoup, Comment, NavigableString
from markdown_it import MarkdownIt
from PIL import Image
from lxml import etree

DATA = Path(__file__).resolve().parents[1] / '资料'
ROOT = DATA / '公众号原文'
CACHE = ROOT / '.归档'
MD = MarkdownIt('commonmark').enable('table')
HOSTS = {'mmbiz.qpic.cn', 'mmecoa.qpic.cn', 'mmbiz.qlogo.cn', 'res.wx.qq.com', 'wx.qlogo.cn'}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def records():
    part = section = None
    for line in (DATA / '公众号.md').read_text().splitlines():
        if line.startswith('## '):
            part = line[3:].strip()
            if (not re.fullmatch(r'[A-FS] · [^/]+', part)
                    or not (DATA.parent / '章节' / part).is_dir()):
                raise ValueError('未找到对应的篇目录 ' + part)
            section = None
        elif line.startswith('#### '):
            section = line.split()[1]
        elif line.startswith('- ['):
            if not part or not section:
                raise ValueError('公众号链接缺少篇名或小节 ' + line)
            urls = re.findall(r'\(<([^>]+)>\)', line)
            if not urls or any(not u.startswith('https://mp.weixin.qq.com/s') for u in urls):
                raise ValueError('链接格式有误 ' + line)
            yield dict(part=part, section=section, title=line[3:line.index('](<')],
                       urls=urls, key=digest(urls[0].encode())[:20])


def fetch(url, direct=False):
    cmd = ['curl', '-fsSL', '--compressed', '--max-time', '35', '--max-filesize', '50000000',
           '--proto', '=https', '--max-redirs', '4', '-A',
           'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36']
    if direct:
        cmd += ['--noproxy', urlsplit(url).hostname]
    if urlsplit(url).hostname in HOSTS:
        cmd += ['-e', 'https://mp.weixin.qq.com/']
    p = subprocess.run(cmd + ['--', url], capture_output=True)
    if p.returncode:
        raise ValueError('下载失败 curl ' + str(p.returncode))
    return p.stdout


def text(s, css):
    tag = s.select_one(css)
    return tag.get_text(strip=True) if tag else ''


def extract(source, url):
    soup = BeautifulSoup(source, 'lxml')
    c = soup.select_one('#js_content')
    if c is None or not text(soup, '#activity-name') or not (c.text.strip() or c.img):
        if '环境异常' in source or 'secitptpage/verify' in source:
            raise ValueError('微信要求验证')
        raise ValueError(text(soup, '.weui-msg__title') or '未识别到微信正文')
    date = re.search(r"\bcreate_time:\s*'([\d :-]+)'", source)
    return dict(url=url, title=text(soup, '#activity-name'), body=c.decode_contents(),
                byline=str(soup.select_one('#meta_content')), date=date[1] if date else '')


def validate(article):
    if not article.get('title') or not article.get('body') or '[Truncated]' in article['body']:
        raise ValueError('微信正文空缺或截断')
    meta = BeautifulSoup(article['byline'], 'lxml')
    article.update(account=text(meta, '#js_name'), author=text(meta, '#js_author_name_text') or
                   text(meta, '#js_author_name'), date=article.get('date') or text(meta, '#publish_time'))
    if not article['account'] or not article['date']:
        raise ValueError('公众号名称或日期缺失')
    return article


def safe_name(s):
    return s.replace('/', '／').replace(':', '：').replace('\\', '＼').replace('\n', ' ').strip()


def source_url(t):
    return (t.get('data-src') or t.get('src') or '').split('#imgIndex')[0].strip()


def backgrounds(t):
    return re.findall(r"""url\(['"]?((?:https?:)?//[^)"']+)['"]?\)""", t.get('style', ''))


def image_type(data):
    if data.lstrip().startswith(b'<') and b'<svg' in data[:600]:
        root = etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True))
        if etree.QName(root).localname != 'svg' or re.search(rb'(?i)<script|\son\w+\s*=|javascript:|<!DOCTYPE', data):
            raise ValueError('SVG 内容需核对')
        return 'svg'
    with Image.open(io.BytesIO(data)) as im:
        im.verify()
        return im.format.lower().replace('jpeg', 'jpg')


def put_image(folder, data, ext):
    file = folder / (digest(data)[:24] + '.' + ext)
    if not file.exists():
        file.write_bytes(data)
    return '配图/' + file.name


def localize(c, folder, direct, cached=None):
    folder.mkdir(exist_ok=True)
    for t in c.select('iframe[data-cover]'):
        t['poster'] = unquote(t['data-cover'])
    urls = {source_url(t) for t in c.select('img')} | {t['poster'] for t in c.select('iframe[poster]')}
    urls.update(u for t in c.select('[style*="url("]') for u in backgrounds(t))
    urls.discard('')

    def save(u):
        if cached is not None:
            rel = cached.get(u, '')
            if not re.fullmatch(r'配图/[a-f0-9]{24}\.\w+', rel) or not (folder / Path(rel).name).is_file():
                raise ValueError('缺少本地图像映射或文件')
            return rel
        uri = 'https:' + u if u.startswith('//') else re.sub('^http:', 'https:', u)
        if urlsplit(uri).hostname not in HOSTS:
            raise ValueError('非微信图源')
        data = fetch(uri, direct)
        return put_image(folder, data, image_type(data))

    mapped = {}
    errors = []
    with ThreadPoolExecutor(5) as pool:
        pending = {u: pool.submit(save, u) for u in sorted(urls)}
        for u, job in pending.items():
            try:
                mapped[u] = job.result()
            except Exception as e:
                mapped[u] = u
                errors.append(f'{u} {e}')
    # MathJax 以 SVG 路径显示公式，不能只提取 textContent。
    for node in list(c.select('svg')):
        if node.parent is None or node.find_parent('svg') or node.find('foreignobject'):
            continue
        if not node.find(['path', 'g', 'rect', 'image']) and node.get('viewbox') == '0 0 1 1':
            node.decompose()
            continue
        if not node.find():
            continue
        node['xmlns'] = 'http://www.w3.org/2000/svg'
        data = str(node).replace('viewbox=', 'viewBox=').replace('preserveaspectratio=', 'preserveAspectRatio=').encode()
        node['local'] = put_image(folder, data, image_type(data))
    return mapped, errors


def escape(s):
    s = re.sub(r'&(?=#?\w+;)', '&amp;', s)
    s = re.sub(r'([\\\[\]*`])|(?<!\w)_(?!\s)|(?<!\s)_(?!\w)', r'\\\g<0>', s)
    s = re.sub(r'(^\s*\d{1,9})([.)])(?=\s|$)', r'\1\\\2', s)
    s = re.sub(r'^(\s*)([-+#>])(?=\s|$)', r'\1\\\2', s)
    return s.replace('<', r'\<')


def video_link(t, url):
    target = source_url(t)
    if not target.startswith(('https://', 'http://')):
        target = url
    label = ' '.join((t.get('data-desc') or '视频').split())
    return '[' + escape(label) + '](<' + target.replace('>', '%3E') + '>)'


def format_blocks(parts):
    # 微信模板常把编号和标题分成两个独立块。仅在重复出现时合并，
    # 不碰代码围栏、引用、表格或列表中的数字。
    pair = re.compile(r'^(## )?\*{0,2}(\d{1,2})\*{0,2}\n\n(?:#{2,6} )?(?![#>|`!\- ])(.{1,70})$', re.M)
    matches = [m for part in parts[::2] for m in pair.finditer(part)]
    numbered = len(matches) >= 2
    extra_level = numbered and not any(m[1] for m in matches)
    mixed = any(len(m[2]) == 1 for m in matches) and any(m[2].startswith('0') for m in matches)

    def unbold(label):
        return re.sub(r'(?<!\\)\*{1,2}([^*\n]+?)(?<!\\)\*{1,2}', r'\1', label).strip()

    def join_title(m):
        prefix = '### ' if mixed and m[2].startswith('0') else '## '
        return prefix + m[2] + ' ' + unbold(m[3])

    part_titles = sum(len(re.findall(r'^Part \d+\n\n', x, re.M)) for x in parts[::2]) >= 2
    # 微信标题常跳级。正文始于二级，保持层次且一次只深入一级。
    levels = []
    def level(m):
        depth = len(m[1])
        while levels and depth < levels[-1]:
            levels.pop()
        if not levels or levels[-1] != depth:
            levels.append(depth)
        return '#' * min(6, 1 + len(levels)) + ' '

    for i in range(0, len(parts), 2):
        part = parts[i]
        if part_titles:
            part = re.sub(r'^(Part \d+)\n\n(?:#{2,6} )?([^#\n]{1,65})$', r'## \1 \2', part, flags=re.M)
        if numbered:
            if extra_level:
                part = re.sub(r'^(#{2,5}) (?!\d{1,2}$)', r'#\1 ', part, flags=re.M)
            part = pair.sub(join_title, part)
            part = re.sub(r'^(#{2,3} \d{1,2} .{1,50}[，、：])\n\n(?:#{2,6} |\*)(.{1,35}?)\*?$',
                          r'\1\2', part, flags=re.M)
        part = re.sub(r'^\*\*(\d+\.\d+(?:\.\d+)?\s+[^*\n]{1,57})\*\*$',
                      lambda m: '#' * (2 + m[1].split()[0].count('.')) + ' ' + m[1], part, flags=re.M)
        part = re.sub(r'^\*\*(\d{2}\s*[|｜]\s*[^*\n]{1,66})\*\*$', r'## \1', part, flags=re.M)
        parts[i] = re.sub(r'^(#{2,6}) ', level, part, flags=re.M)
    return ''.join(parts).strip() + '\n'


def render(c, mapped, url):
    headings = ('h1', 'h2', 'h3', 'h4', 'h5', 'h6')

    def is_heading(t):
        label = t.get_text(strip=True)
        return (not t.find('a') and 0 < len(label) <= 65 and not label.endswith(('。', '；', '，'))
                and not t.find(('img', 'pre', 'table', 'ul', 'ol', 'blockquote'))
                and not t.find_parent(('table', 'li', 'pre', *headings)))

    # 部分模板用段落加大字号或下划线绘制标题。
    for block in c.find_all(('p', 'section')):
        if block.find(('p', 'section', 'pre', 'img', 'svg', 'table', 'ul', 'ol', 'a', *headings)):
            continue
        if not is_heading(block) or block.find_parent(('blockquote', 'figure')):
            continue
        label = block.get_text(strip=True)
        style = block.parent.get('style', '')
        if re.match(r'^(?:○\s*)?[零一二三四五六七八九十百]+、|^○\s*\d+\.|^▐', label):
            block.name = 'h2' if re.match(r'^○\s*\d+\.\d+|^▐', label) else 'h1'
        elif re.search(r'border-bottom:\s*5px solid', style):
            block.name = 'h1'
        elif re.match(r'^\d+(?:\.\d+){1,2}\s+', label) and re.search(r'font-weight:\s*(?:700|bold)', block.get('style','')):
            block.name = 'h' + str(1 + label.split()[0].count('.'))
        elif (block.strong and re.search(r'font-size:\s*16px;.*color:\s*rgb\(', style)
              and block.strong.get_text(strip=True) == label):
            block.name = 'h1'
        elif re.search(r'font-size:\s*20px;.*font-weight:\s*700', block.get('style', '')) and not label.isnumeric():
            block.name = 'h1'
        elif block.find(style=re.compile(r'font-size:\s*(?:18|20)px')) and not label.isnumeric():
            block.name = 'h1'

    levels = sorted({int(h.name[1]) for h in c.find_all(headings) if is_heading(h)})

    # 缓存中的图像路径相对于公众号原文根目录，文章在其下一级篇目录中。
    def image_link(path, alt=''):
        if path.startswith('配图/'):
            path = '../' + path
        return '![' + escape(' '.join(alt.split())) + '](<' + path + '>)'

    def picture(u, alt=''):
        if not u:
            return ''
        return image_link(mapped[u], alt)

    def as_html(t):
        if isinstance(t, Comment):
            return ''
        if isinstance(t, NavigableString):
            return html.escape(str(t),quote=False).replace('\n','&#10;')
        if t.name in ('script','style') or 'code-snippet__line-index' in t.get('class', []):
            return ''
        if t.name == 'br':
            return '<br>'
        if t.name in ('img','hr','svg','iframe','mp-common-videosnap'):
            return MD.renderInline(visit(t))
        if t.name == 'pre' and not t.img:
            return MD.render(visit(t)).strip().replace('\n','&#10;')
        v = ''.join(as_html(ch) for ch in t.children)
        if t.name in ('table','thead','tbody','th','tr','td','li','ol','ul','strong','em','b',
                      'i','p','a','sub','sup','s','code','blockquote','h1','h2','h3','h4','h5','h6'):
            attrs = ''.join(f' {k}="{int(t[k])}"' for k in ('rowspan','colspan','start') if t.get(k,'').isdigit())
            if t.name == 'a' and t.get('href','').startswith(('https://','http://')):
                attrs += ' href="'+html.escape(t['href'])+'"'
            return f'<{t.name}{attrs}>{v}</{t.name}>'
        return '<div>'+v+'</div>' if t.name in ('section','div') else v

    def visit(t):
        if isinstance(t, Comment):
            return ''
        if isinstance(t, NavigableString):
            return escape(str(t).replace('\n', ' '))
        name = t.name
        if name in ('script', 'style') or 'code-snippet__line-index' in t.get('class', []):
            return ''
        if name == 'img':
            return picture(source_url(t), t.get('alt', ''))
        if name == 'svg' and t.get('local'):
            return image_link(t['local'])
        if name == 'br':
            return '  \n'
        if name == 'hr':
            return '\n\n---\n\n'
        if name == 'pre' and not t.find(['img', 'svg']):
            for br in t.select('br'):
                br.replace_with('\n')
            lines = t.find_all('code', recursive=False)
            code = '\n'.join(x.text.rstrip('\n') for x in lines) if len(lines) > 1 and all(x.name == 'code' or not x.text.strip() for x in t.children) else t.text
            fence = '`' * max([3] + [len(x)+1 for x in re.findall('`+', code)])
            lang = re.sub(r'[^\w#+.-]', '', t.get('data-lang', ''))
            decorations = ''.join(
                picture(u) + '\n\n'
                for element in t.select('[style*="url("]') for u in backgrounds(element)
            )
            return '\n\n' + decorations + fence + lang + '\n' + code.replace('\xa0', ' ').rstrip('\n') + '\n' + fence + '\n\n'
        if name == 'code' and not t.find(['img', 'svg', 'br']) and t.text.strip():
            value = t.text.replace('\xa0', ' ').replace('\n', ' ')
            delim = '`' * (1 + max(map(len, re.findall('`+', value)), default=0))
            pad = ' ' if value.startswith(('`', ' ')) or value.endswith(('`', ' ')) else ''
            return delim + pad + value + pad + delim
        if name == 'table' and t.select_one('pre,ul,ol,h1,h2,h3,h4,h5,h6,[colspan],[rowspan],table'):
            return '\n\n'+as_html(t)+'\n\n'
        if name == 'table':
            rows = [[re.sub(r'(?: *\n)+', '<br>', visit(cell).strip()).replace('|', r'\|')
                     for cell in row.find_all(['td','th'], recursive=False)] for row in t.select('tr')]
            width = max(map(len, rows), default=0)
            if width:
                if any(len(r)!=width for r in rows):
                    return '\n\n'+as_html(t)+'\n\n'
                rows.insert(1, ['---'] * width)
                return '\n\n'+'\n'.join('| '+' | '.join(r)+' |' for r in rows)+'\n\n'
        if name in ('ul', 'ol'):
            start = int(t.get('start','1')) if t.get('start','1').isdigit() else 1
            result = []
            indent = '  '
            for item in t.children:
                if not item.name and not item.strip():
                    continue
                value = visit(item).strip()
                if not value:
                    continue
                # 微信有时将嵌套列表挂到父列表而非上一项之下。
                if item.name in ('ol', 'ul'):
                    if result:
                        result[-1] += '\n' + indent + value.replace('\n', '\n' + indent)
                    else:
                        result.append(value)
                elif item.name == 'li':
                    mark = f'{start}. ' if name == 'ol' else '- '
                    start += 1
                    indent = ' ' * len(mark)
                    result.append(mark + value.replace('\n', '\n' + indent))
                else:
                    return '\n\n'+as_html(t)+'\n\n'
            if result:
                return '\n\n'+'\n'.join(result)+'\n\n'
        if name in ('iframe','mp-common-videosnap'):
            return '\n\n' + picture(t.get('poster')) + video_link(t, url) + '\n\n'
        v = ''.join(picture(u) for u in backgrounds(t))
        for child in t.children:
            fragment = visit(child)
            if v.endswith('`') and fragment.startswith('`'):
                v += ' '
            if v.endswith('** ') and fragment.startswith(' **'):
                v = v[:-3] + fragment[3:]
                continue
            if v.endswith('** ') and re.match(r'[，。；、！？：）”\s]', fragment):
                v = v[:-1]
            if v.endswith((' ', '（', '“', '\xa0')) and fragment.startswith(' **'):
                fragment = fragment[1:]
            v += fragment
        if not v.strip():
            return '' if name in (*headings, 'p', 'section', 'div', 'blockquote') else v
        if name in ('strong', 'b', 'em', 'i') and '\n' not in v:
            if t.find_parent((*headings, 'strong', 'b', 'em', 'i')) or not t.get_text(strip=True):
                return v
            marker = '**' if name in ('strong', 'b') else '*'
            return ' ' + marker + v.strip() + marker + ' '
        if name in ('sup', 'sub', 'u', 's') and '\n' not in v:
            return f'<{name}>{v}</{name}>'
        if name == 'a':
            href = t.get('href','')
            if href.startswith(('https://','http://','mailto:')):
                return '['+v.strip()+'](<'+href.replace('>', '%3E')+'>)'
        if name in headings:
            if not is_heading(t):
                return '\n\n' + v.strip() + '\n\n'
            level = min(6, levels.index(int(name[1])) + 2)
            label = re.sub(r'\s*\n\s*', ' ', v.strip())
            label = re.sub(r'((?:○\s*)?\d{1,9})\\([.)])', r'\1\2', label)
            return '\n\n' + '#' * level + ' ' + label + '\n\n'
        if name == 'blockquote':
            return '\n\n> '+v.strip().replace('\n','\n> ')+'\n\n'
        if name in ('section','div','p','figure','figcaption','ne-p','ne-oli'):
            return '\n\n'+v.strip()+'\n\n'
        return v
    body = visit(c).strip()
    parts = re.split(r'(^[ >]*(?:`{3,})[^\n]*\n[\s\S]*?^[ >]*`{3,}[ \t]*$)', body, flags=re.M)
    parts[::2] = [re.sub(r'\n(?:[ \t]*\n)+', '\n\n', v) for v in parts[::2]]
    return format_blocks(parts)


@lru_cache(maxsize=1)
def banner_paths():
    # 只排除经人工看图确认的页首装饰，同一位置的技术图仍须保留。
    path = CACHE / '页首装饰图.json'
    return json.loads(path.read_text()) if path.exists() else {}


INTRO_LINE = re.compile(
    r'作者[：:|｜][^。！？；]{1,85}|这是\d{4}年的第\d+篇文章|（本文阅读时间：约\d+分钟）'
    r'|全文\d+字，预计阅读时间\d+分钟|阿里妹导读|关注腾讯云开发者，一手技术干货提前解锁👇'
    r'|开发者公众号专属群聊|扫码加入获取更多一手教程、科技前沿报告|点击上方蓝字关注“支付宝技术”'
    r'|点击蓝字，关注我们|点亮👆“☆”星标，不错过推送内容~|文末抽奖~'
    r'|文末有礼（含腾讯视频月卡及深入浅出LLM解析原版PDF）'
)


def body_tree(article, clean=True):
    c = BeautifulSoup('<div id="wx-body">'+article['body']+'</div>', 'lxml').select_one('#wx-body')
    if not clean:
        return c
    account = article['account']
    approved = banner_paths().get(account, [])
    for tag in c.find_all(style=re.compile(r'url\('), limit=1):
        for u in backgrounds(tag):
            if urlsplit(u).path in approved:
                tag['style'] = tag['style'].replace(u, '')
    for img in c.find_all('img', limit=9):
        if urlsplit(source_url(img)).path not in approved:
            break
        img.decompose()
    # 仅处理开头独立成段的署名与提示，不搜索替换正文中的词句。
    blocks = ('section', 'div', 'p', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6')
    first = c.find(string=lambda x: x.strip() and not isinstance(x, Comment))
    if first and first.parent.name == 'span' and first.parent.find_next_sibling(blocks):
        if INTRO_LINE.fullmatch(re.sub(r'\s+', '', first)):
            first.extract()
    seen = chars = 0
    for block in c.find_all(blocks, limit=60):
        if block.find(blocks) or block.find_parent(('pre', 'code', 'table', 'li')):
            continue
        line = re.sub(r'\s+', '', block.get_text())
        if not line:
            continue
        seen += 1
        chars += len(line)
        if seen > 10 or chars > 800:
            break
        if block.find(('img', 'svg', 'iframe', 'pre', 'table', 'mp-common-videosnap')):
            continue
        if INTRO_LINE.fullmatch(line) or (account == '百度Geek说' and seen == 1 and line == '。'):
            block.decompose()
    return c


def header(article):
    title = article['title']
    return f'# {title}\n\n**原文链接**　[{title}](<{article["url"]}>)\n\n'


def format_article(article, part, direct=False, image_map=None, offline=False):
    folder = ROOT / part
    folder.mkdir(exist_ok=True, parents=True)
    c = body_tree(article)
    cached = json.loads(image_map.read_text()) if offline else None
    mapped, errors = localize(c, ROOT / '配图', direct, cached)
    if image_map and not offline and not errors:
        image_map.parent.mkdir(parents=True, exist_ok=True)
        tmp = image_map.with_suffix('.tmp')
        tmp.write_text(json.dumps(mapped, ensure_ascii=False))
        tmp.replace(image_map)
    title = article['title']
    file = folder / (safe_name(article['account']+'：'+title)+'.md')
    body = render(c, mapped, article['url'])
    return file, header(article) + body, errors


def inspect_doc(path, article):
    """核对渲染后的字符顺序、代码行、图像引用及图片文件。"""
    s = path.read_text()
    prefix = header(article)
    if not s.startswith(prefix):
        raise ValueError('原文标题或链接不一致')
    body = s[len(prefix):]
    c = body_tree(article)
    rendered = BeautifulSoup(MD.render(body), 'lxml')
    for video in c.select('iframe,mp-common-videosnap'):
        expected_link = BeautifulSoup(MD.renderInline(video_link(video, article['url'])), 'lxml').a
        actual = next((t for t in rendered.find_all('a', href=expected_link['href'])
                       if t.text == expected_link.text), None)
        if not actual:
            raise ValueError('视频入口不一致')
        actual.decompose()
    expected = sum(bool(source_url(img)) for img in c.select('img'))
    expected += len(c.select('iframe[data-cover]'))
    expected += sum(len(backgrounds(t)) for t in c.select('[style*="url("]'))
    expected += sum(1 for t in c.select('svg') if not t.find_parent('svg') and t.find()
                    and not t.find('foreignobject') and
                    (t.find(['path','g','rect','image']) or t.get('viewbox') != '0 0 1 1'))
    for tag in c.select('svg,script,style'):
        if tag.parent and not tag.find('foreignobject'):
            tag.decompose()
    def norm(x):
        return re.sub(r'\s+', '', x)

    def tables(tree):
        return [norm(t.text) for t in tree.select('table') if t.get_text(strip=True) or t.find('img')]

    if tables(c) != tables(rendered):
        raise ValueError('表格内容或顺序不一致')
    if norm(c.text) != norm(rendered.text):
        raise ValueError('Markdown 渲染文字与微信正文不符')
    codes = []
    for t in c.select('pre'):
        if t.find_parent('pre') or t.find(['img','svg']):
            continue
        for br in t.select('br'):
            br.replace_with('\n')
        parts = t.find_all('code', recursive=False)
        if len(parts)>1 and all(x.name=='code' or not x.text.strip() for x in t.children):
            codes.append('\n'.join(x.text.rstrip('\n') for x in parts))
        else:
            codes.append(t.text)
    if [x.replace('\xa0',' ').rstrip('\n') for x in codes] != [t.text.rstrip('\n') for t in rendered.select('pre')]:
        raise ValueError('代码或换行不一致')
    images = [unquote(t.get('src','')) for t in rendered.select('img')]
    if len(images) != expected:
        raise ValueError('图像引用缺失')
    for u in set(images):
        if not re.fullmatch(r'\.\./配图/[a-f0-9]{24}\.\w+', u):
            raise ValueError('配图路径无效 ' + u)
        f = path.parent/u
        data = f.read_bytes()
        if not digest(data).startswith(f.stem) or image_type(data)!=f.suffix[1:]:
            raise ValueError('配图不完整 '+u)
    return dict(images=len(images), tables=len(tables(c)), codes=len(codes),
                videos=len(c.select('iframe,mp-common-videosnap')), chars=len(norm(c.text)))


def retrieve(item, n, args):
    cache = CACHE / (item['key']+'.json.gz')
    browser = args.import_dir / f'{n}.json' if args.import_dir else None
    if browser and browser.exists():
        data = json.loads(browser.read_text())
        if data['url'] not in item['urls']:
            raise ValueError('浏览器导出的链接与表中不一致')
        article = validate(data)
        if article.get('img') != len(body_tree(article, clean=False).select('img')):
            raise ValueError('浏览器导出缺图')
    elif cache.exists():
        return validate(json.loads(gzip.decompress(cache.read_bytes())))
    else:
        failures = []
        for url in item['urls']:
            try:
                time.sleep(1)
                article = validate(extract(fetch(url, args.direct).decode('utf-8'), url))
                break
            except ValueError as e:
                failures.append(str(e))
        else:
            raise ValueError('、'.join(dict.fromkeys(failures)))
    cache.write_bytes(gzip.compress(json.dumps(article,ensure_ascii=False).encode()))
    return article


def archive(item, n, args, previous):
    if previous.get('file') and (ROOT / previous['file']).parent != ROOT / item['part']:
        raise ValueError('归档路径应位于篇目录 ' + item['part'])
    if args.check or args.reformat:
        cache = CACHE / (item['key']+'.json.gz')
        if not cache.exists():
            raise ValueError(previous.get('reason','尚未读取原文'))
        article = validate(json.loads(gzip.decompress(cache.read_bytes())))
        if not previous.get('file'):
            raise ValueError(previous.get('reason','尚未完成归档'))
        path = ROOT / previous['file']
        if digest(path.read_bytes()) != previous['sha256']:
            raise ValueError('本地文件已变化，请核对')
    else:
        article = retrieve(item,n,args)
    if args.check:
        stats = inspect_doc(path, article)
    else:
        image_map = CACHE / '图片映射' / (item['key']+'.json')
        path, doc, issues = format_article(article, item['part'], args.direct, image_map, args.reformat)
        if args.reformat and (path != ROOT / previous['file'] or article['url'] not in item['urls']):
            raise ValueError('快照与原归档路径或链接不符')
        if issues:
            raise ValueError(f'{len(issues)} 张图片未下载，详见本地记录 ' + ' '.join(issues))
        if not args.reformat and path.exists() and path.read_text()!=doc:
            raise ValueError('本地同名文件有差异，已保留')
        tmp = path.with_suffix('.md.tmp')
        try:
            tmp.write_text(doc)
            stats = inspect_doc(tmp,article)
            if args.reformat and digest(path.read_bytes()) != previous['sha256']:
                raise ValueError('保存前本地文件已变化，已保留')
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return dict(file=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes()),
                title=article['title'], **stats)


def print_summary(items, state):
    passed = sum(1 for item in items
                 if (row := state.get(item['key'])) and row.get('file') and not row.get('reason'))
    print(f'共 {len(items)} 篇，图文通过检查 {passed} 篇，待核 {len(items) - passed} 篇。')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--retry',action='store_true',help='只重试已记录的失败项')
    mode.add_argument('--check',action='store_true',help='离线核对正文、代码、配图与本地记录')
    mode.add_argument('--reformat', action='store_true', help='用本地快照和配图离线重新排版，跳过手工修改过的文件')
    parser.add_argument('--direct',action='store_true',help='当前请求直连微信，不使用环境变量中的代理')
    parser.add_argument('--import-dir',type=Path,help='读取浏览器暂存目录下的 序号.json')
    parser.add_argument('--section',help='按公众号资料表的小节筛选链接，如 1.1，原文按篇存放')
    args=parser.parse_args()
    if (args.check or args.reformat) and args.import_dir:
        parser.error('离线核对、重新排版不能与导入同时使用')
    items=list(records())
    if not items or (args.section and not any(x['section']==args.section for x in items)):
        parser.error('没有匹配的资料记录')
    CACHE.mkdir(parents=True,exist_ok=True)
    manifest=CACHE/'state.json'
    state=json.loads(manifest.read_text()) if manifest.exists() else {}
    errors=0
    for n,item in enumerate(items,1):
        key=item['key']
        old=state.get(key,{})
        if args.section and args.section!=item['section']:
            continue
        if args.import_dir and not (args.import_dir / f'{n}.json').exists():
            continue
        if args.retry and not old.get('reason'):
            continue
        if not (args.check or args.reformat) and old.get('file') and not old.get('reason'):
            existing = ROOT / old['file']
            if (existing.parent == ROOT / item['part'] and existing.is_file()
                    and digest(existing.read_bytes()) == old['sha256']):
                continue
        try:
            state[key]=archive(item,n,args,old)
            print(n,'通过',state[key]['title'],flush=True)
        except (OSError,ValueError,KeyError,etree.XMLSyntaxError) as e:
            errors+=1
            state[key]={**old,'reason':str(e)}
            print(n, '待核', item['title'], str(e)[:100], flush=True)
        if not args.check:
            tmp=manifest.with_suffix('.tmp')
            tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2))
            tmp.replace(manifest)
    if args.check:
        tmp=manifest.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2))
        tmp.replace(manifest)
    print_summary(items, state)
    return int(bool(errors))


if __name__=='__main__':
    raise SystemExit(main())

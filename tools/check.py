"""Release checks for the article that is actually served by GitHub Pages."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re

ROOT = Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.images = []
        self.text = []
        self.lang = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'html':
            self.lang = attrs['lang']
        for key in ['href', 'src', 'poster']:
            if key in attrs:
                self.links.append(attrs[key])
        if tag == 'img':
            assert attrs.get('alt'), 'An image needs its editorial caption as alt text.'
            self.images.append(attrs['src'])

    def handle_data(self, text):
        self.text.append(text)

def normal(text):
    return re.sub(r'\s+', '', text)

for lang, relative in [('zh', 'index.html'), ('en', 'en/index.html')]:
    file = ROOT / 'site' / relative
    report = json.loads((ROOT / f'data/report.{lang}.json').read_text())
    notes = json.loads((ROOT / 'data/field-notes.en.json').read_text()) if lang == 'en' else None
    page = Page()
    content = file.read_text()
    page.feed(content)
    assert page.lang == ('zh-CN' if lang == 'zh' else 'en')
    assert len(page.ids) == len(set(page.ids)), 'Duplicate IDs break navigation.'
    for source in report['sources'] + (notes['sources'] if notes else []):
        assert f'source-{source["id"]}' in page.ids
        assert source['url'].startswith('https://')
    text = normal(''.join(page.text))
    for section in report['sections']:
        assert f'chapter-{section["id"]}' in page.ids
        for paragraph in section['paragraphs']:
            assert normal(paragraph) in text, ('Missing or changed paragraph', lang, section['id'])
    for target in page.links:
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc:
            continue
        if not parsed.path:
            assert not parsed.fragment or unquote(parsed.fragment) in page.ids, ('Broken anchor', target)
        else:
            local = (file.parent / unquote(parsed.path)).resolve()
            assert local.is_relative_to((ROOT / 'site').resolve()), ('Asset escaped site', target)
            assert local.exists(), ('Missing local file', target)
            if local.is_dir():
                assert (local / 'index.html').exists(), ('Missing directory entry', target)
    assert len(page.images) == 11 + (len(notes['visit']['photos']) if notes else 0)
    assert (chr(47) + 'Users' + chr(47)) not in content and 'PENDING' not in content
    if lang == 'en':
        assert normal(notes['credit']) in text
        for key in ['visit', 'route', 'maunakea']:
            note = notes[key]
            assert note['id'] in page.ids
            for paragraph in note['paragraphs']:
                assert normal(paragraph) in text
        assert notes['maunakea']['film']['id'] in page.ids
        for clip in notes['visit']['videos'] + [notes['maunakea']['film']]:
            prefix = '../assets/trip/' + clip['file']
            for suffix in ('.mp4', '-poster.jpg', '.vtt'):
                assert prefix + suffix in page.links, ('Missing field video asset', clip['file'], suffix)
        for item in page.text:
            assert not re.search('[\u4e00-\u9fff]', item.replace('中文', '')), ('Untranslated English text', item[:80])
    else:
        assert '喷泉' not in ''.join(page.text), 'Use the edited eruption terminology consistently.'
    print(f'{lang}: full article, sources, navigation, imagery and local files verified')

zh = json.loads((ROOT / 'data/report.zh.json').read_text())
en = json.loads((ROOT / 'data/report.en.json').read_text())
assert len(zh['sections']) == len(en['sections']) == 14
for original, translated in zip(zh['sections'], en['sections']):
    assert original['id'] == translated['id']
    assert len(original['paragraphs']) == len(translated['paragraphs'])
    for one, two in zip(original['paragraphs'], translated['paragraphs']):
        assert re.findall(r'\[\d+\]', one) == re.findall(r'\[\d+\]', two)
assert len(zh['sources']) == len(en['sources']) == 32
print('Both editions preserve their section structure and claim citations')

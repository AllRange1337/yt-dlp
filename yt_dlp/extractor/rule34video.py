import re

from .common import InfoExtractor
from ..utils import (
    clean_html,
    determine_ext,
    extract_attributes,
    get_element_by_attribute,
    get_element_by_class,
    get_element_html_by_class,
    get_elements_by_class,
    int_or_none,
    parse_count,
    parse_duration,
    parse_filesize,
    parse_resolution,
    unescapeHTML,
)
from ..utils.traversal import traverse_obj


class Rule34VideoIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?rule34video\.com/videos?/(?P<id>\d+)'
    _TESTS = [
        {
            'url': 'https://rule34video.com/video/3065157/shot-it-mmd-hmv/',
            'md5': 'ffccac2c23799dabbd192621ae4d04f3',
            'info_dict': {
                'id': '3065157',
                'ext': 'mp4',
                'title': 'Shot It-(mmd hmv)',
                'thumbnail': 'https://rule34video.com/contents/videos_screenshots/3065000/3065157/preview.jpg',
                'duration': 347.0,
                'age_limit': 18,
                'view_count': int,
                'like_count': int,
                'comment_count': int,
                'timestamp': 1639872000,
                'description': 'https://discord.gg/aBqPrHSHvv',
                'upload_date': '20211219',
                'uploader': 'Sweet HMV',
                'uploader_url': 'https://rule34video.com/members/22119/',
                'categories': ['3D', 'MMD', 'iwara'],
                'tags': 'mincount:10',
            },
        },
        {
            'url': 'https://rule34video.com/videos/3065296/lara-in-trouble-ep-7-wildeerstudio/',
            'md5': '6bb5169f9f6b38cd70882bf2e64f6b86',
            'info_dict': {
                'id': '3065296',
                'ext': 'mp4',
                'title': 'Lara in Trouble Ep. 7 [WildeerStudio]',
                'thumbnail': 'https://rule34video.com/contents/videos_screenshots/3065000/3065296/preview.jpg',
                'duration': 938.0,
                'age_limit': 18,
                'view_count': int,
                'like_count': int,
                'comment_count': int,
                'timestamp': 1640131200,
                'description': '',
                'creators': ['WildeerStudio'],
                'upload_date': '20211222',
                'uploader': 'CerZule',
                'uploader_url': 'https://rule34video.com/members/36281/',
                'categories': ['3D', 'Tomb Raider'],
                'tags': 'mincount:40',
            },
        },
        {
            'url': 'https://rule34video.com/video/3257364/using-stable-diffusion-to-create-ai-nsfw-art-harry-heck/',
            'info_dict': {
                'id': '3257364',
                'ext': 'mp4',
                'title': 'Using Stable Diffusion to create AI NSFW Art - Harry Heck',
                'thumbnail': 'https://rule34video.com/contents/videos_screenshots/3257000/3257364/preview.jpg',
                'duration': 4731.0,
                'age_limit': 18,
                'view_count': int,
                'like_count': int,
                'comment_count': int,
                'timestamp': 1705795200,
                'description': 'md5:82f7f4ab1463b4ef113197cb2121b3be',
                'upload_date': '20240121',
                'uploader': 'Anime Nyan',
                'uploader_url': 'https://rule34video.com/members/807029/',
                'categories': ['Tutorials'],
                'creators': ['Anime Nyan'],
                'tags': ['sound'],
            },
            'params': {
                'skip_download': True,
            },
        },
    ]

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)

        formats = []
        for mobj in re.finditer(r'<a[^>]+href="(?P<video_url>[^"]+download=true[^"]*)"[^>]*>(?P<inner>.*?)</a>', webpage, re.DOTALL):
            video_url = mobj.group('video_url')
            inner = clean_html(mobj.group('inner'))
            m = re.search(r'(?P<ext>[A-Za-z0-9]+)\s+(?P<quality>\d+)p\s*(?P<filesize>[0-9.]+\s*[KMGT]?i?[bB])?', inner, re.IGNORECASE)
            ext, height, filesize = None, None, None
            if m:
                ext = m.group('ext').lower()
                height = int_or_none(m.group('quality'))
                filesize = parse_filesize(m.group('filesize'))

            if not height:
                height = int_or_none(self._search_regex(r'_(\d+)(?:p)?\.[a-z0-9]+', video_url, 'quality', default=None, fatal=False))

            formats.append({
                'url': video_url,
                'ext': ext or determine_ext(video_url, default_ext='mp4'),
                'height': height,
                'format_id': f'{height}p' if height else None,
                'filesize': filesize,
                **(parse_resolution(video_url) if not height else {}),
            })

        categories = []
        cat_match = re.search(r'<div[^>]+data-suggest-type="category"[^>]*>(.*?)</div>\s*(?:</div>|<div)', webpage, re.DOTALL)
        if cat_match:
            for a_match in re.finditer(r'<a[^>]+href="https?://(?:www\.)?rule34video\.com/categories/[^"]+"[^>]*>(.*?)</a>', cat_match.group(1), re.DOTALL):
                span_text = re.findall(r'<span[^>]*>(.*?)</span>', a_match.group(1), re.DOTALL)
                if span_text:
                    categories.append(clean_html(span_text[-1]))
        if not categories:
            for col in get_elements_by_class('col', webpage):
                if clean_html(get_element_by_class('label', col)) == 'Categories:':
                    categories = list(map(clean_html, get_elements_by_class('item', col)))
                    break

        creators = []
        art_match = re.search(r'<div[^>]+data-suggest-type="model"[^>]*>(.*?)</div>\s*(?:</div>|<div)', webpage, re.DOTALL)
        if art_match:
            for a_match in re.finditer(r'<a[^>]+href="https?://(?:www\.)?rule34video\.com/models/[^"]+"[^>]*>(.*?)</a>', art_match.group(1), re.DOTALL):
                span_text = re.findall(r'<span[^>]*>(.*?)</span>', a_match.group(1), re.DOTALL)
                if span_text:
                    creators.append(clean_html(span_text[-1]))
        if not creators:
            for col in get_elements_by_class('col', webpage):
                if clean_html(get_element_by_class('label', col)) == 'Artist:':
                    creators = list(map(clean_html, get_elements_by_class('item', col)))
                    break

        uploader, uploader_url = None, None
        uploader_el = self._search_regex(
            r'(?s)<div[^>]+class="label"[^>]*>\s*Uploaded by\s*</div>\s*(<a[^>]+href="https?://(?:www\.)?rule34video\.com/members/[^"]+"[^>]*>.*?</a>)',
            webpage, 'uploader', default=None, fatal=False)
        if uploader_el:
            uploader_url = extract_attributes(uploader_el).get('href')
            uploader = clean_html(re.sub(r'(?s)<(?:svg|div)[^>]*>.*?</(?:svg|div)>', '', uploader_el)).strip() or None
        else:
            for col in get_elements_by_class('col', webpage):
                if clean_html(get_element_by_class('label', col)) == 'Uploaded By:':
                    uploader = clean_html(get_element_by_class('name', col))
                    uploader_url = extract_attributes(get_element_html_by_class('name', col) or '').get('href')
                    break

        tags = list(map(unescapeHTML, re.findall(
            r'<a class="tag_item"[^>]+\bhref="https?://(?:www\.)?rule34video\.com/tags/[^"/]+/"[^>]*>(?P<tag>[^<]+)</a>', webpage)))

        comment_count = int_or_none(self._search_regex(
            (
                r'<span[^>]+class="[^"]*\bvp-count\b[^"]*"[^>]*>(\d+)</span>',
                r'Comments\s*<small>(\d+)</small>',
                r'>\s*Comments\s*\(([\d,]+)\)',
                r'[^(]+\((\d+)\)',
            ),
            webpage, 'comment count', default=None, fatal=False))

        views_html = self._search_regex(
            (
                r'custom-eye.*?<span>.*?\(([\d,]+)\)</span>',
                r'"icon-eye"></i>\s+<span>([ \d]+)',
            ),
            webpage, 'views', default=None, fatal=False)
        view_count_html = int_or_none(views_html.replace(',', '').replace(' ', '')) if views_html else None

        duration_html = parse_duration(self._search_regex(
            (
                r'class="item_info">\s*<svg[^>]+class="[^"]*\bcustom-time\b[^"]*"[^>]*>.*?</svg>\s*<span>((?:\d+:?)+)</span>',
                r'"icon-clock"></i>\s+<span>((?:\d+:?)+)',
            ),
            webpage, 'duration', default=None, fatal=False))

        json_ld_data = self._search_json_ld(webpage, video_id, default={})

        return {
            'id': video_id,
            'formats': formats,
            'title': self._html_extract_title(webpage),
            'thumbnail': self._html_search_regex(
                (
                    r'preview_url:\s*\'([^\']+)\'',
                    r'preview_url:\s*"([^"]+)"',
                ),
                webpage, 'thumbnail', default=None, fatal=False),
            'duration': duration_html,
            'view_count': view_count_html,
            'like_count': parse_count(get_element_by_class('voters count', webpage)),
            'comment_count': comment_count,
            'age_limit': 18,
            'creators': creators or None,
            'uploader': uploader,
            'uploader_url': uploader_url,
            'categories': categories or None,
            'tags': tags,
            **traverse_obj(json_ld_data, {
                'title': 'title',
                'view_count': 'view_count',
                'like_count': 'like_count',
                'duration': 'duration',
                'timestamp': 'timestamp',
                'description': 'description',
                'thumbnail': ('thumbnails', 0, 'url'),
            }),
        }

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from digest.core import filter_items, item_key, parse_feed, render_digest

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Test</title>
<item><title>深圳事业单位招聘公告</title><link>https://example.com/1</link>
<description>&lt;p&gt;报名开始&lt;/p&gt;</description></item>
<item><title>无关新闻</title><link>https://example.com/2</link>
<description>other</description></item>
</channel></rss>"""

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Test</title>
<entry><title>Atom 条目</title><link href="https://example.com/a"/>
<summary>摘要</summary></entry></feed>"""


class TestParse(unittest.TestCase):
    def test_rss(self):
        items = parse_feed(RSS)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["title"], "深圳事业单位招聘公告")
        self.assertEqual(items[0]["summary"], "报名开始")

    def test_atom(self):
        items = parse_feed(ATOM)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["link"], "https://example.com/a")


class TestFilter(unittest.TestCase):
    def test_keywords(self):
        items = parse_feed(RSS)
        kept = filter_items(items, ["招聘"], 10)
        self.assertEqual(len(kept), 1)

    def test_max_items(self):
        items = parse_feed(RSS)
        self.assertEqual(len(filter_items(items, [], 1)), 1)


class TestDigest(unittest.TestCase):
    def test_render_and_key(self):
        items = parse_feed(RSS)
        text = render_digest("2026-12-12", [("测试源", items), ("空源", [])])
        self.assertIn("# 信息差日报 2026-12-12", text)
        self.assertIn("共 2 条新内容", text)
        self.assertNotEqual(item_key(items[0]), item_key(items[1]))


if __name__ == "__main__":
    unittest.main()

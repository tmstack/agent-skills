import io
import os
import unittest
from unittest.mock import patch

import fetch_x_article as reader


@patch.dict(os.environ, {"TWITTER_API_KEY": "old"}, clear=True)
class ArticleTests(unittest.TestCase):
    @patch("urllib.request.OpenerDirector.open")
    def test_url_to_article(self, send):
        os.environ.update(X_ARTICLE_PROVIDER="blipbird", BLIPBIRD_API_KEY="article")
        send.return_value = io.BytesIO(b'{"article":{"contents":[{"text":"Hello"}]}}')
        result = reader.fetch_article(reader.extract_tweet_id("https://x.com/demo/status/123"))
        self.assertEqual(result["article"]["contents"][0]["text"], "Hello")
        send.assert_called_once()
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.blipbird.com/twitter/article?tweet_id=123")
        self.assertEqual(request.get_header("X-api-key"), "article")
        self.assertIsNone(reader.NoRedirect().redirect_request(
            request, None, 302, "", {}, "https://example.org/"))

    @patch("urllib.request.OpenerDirector.open")
    def test_missing_key_never_falls_back(self, send):
        os.environ["X_ARTICLE_PROVIDER"] = "blipbird"
        with self.assertRaisesRegex(ValueError, "BLIPBIRD_API_KEY"):
            reader.fetch_article("123")
        send.assert_not_called()

    @patch("urllib.request.OpenerDirector.open")
    def test_missing_article_is_an_error(self, send):
        send.return_value = io.BytesIO(b'{"status":"error","message":"article not found"}')
        with self.assertRaisesRegex(Exception, "article not found"):
            reader.fetch_article("123")
        request = send.call_args.args[0]
        self.assertEqual(request.host, "api.twitterapi.io")
        self.assertEqual(request.get_header("X-api-key"), "old")

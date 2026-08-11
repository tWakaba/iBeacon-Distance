"""
アプリケーションインポートのテスト。
"""


def test_app_main_import():
    """mainモジュールがインポートできること。"""
    from app.main import main

    assert callable(main)


def test_web_server_import():
    """web_serverモジュールがインポートできること。"""
    from app.web_server import WebServer

    assert callable(WebServer)
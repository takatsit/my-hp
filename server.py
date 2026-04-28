#!/usr/bin/env python3
"""
server.py — Claude API プロキシ兼静的ファイルサーバー

使い方:
  ANTHROPIC_API_KEY=sk-ant-... python3 server.py
  → http://localhost:3000 でサイトを開く
"""

import os
import json
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from anthropic import Anthropic

# ── 設定 ──────────────────────────────────────
PORT       = int(os.environ.get("PORT", 3000))
API_KEY    = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL      = "claude-sonnet-4-6"
MAX_TOKENS = 1024

# チャットボット用システムプロンプト
SYSTEM_PROMPT = """あなたは伊藤誉貢のポートフォリオサイトの AI アシスタントです。
訪問者の質問に丁寧な日本語で答えてください。

【伊藤誉貢のプロフィール】
- 職業：AI エンジニア
- 専門：LLM・RAG・AI システム開発・MLOps
- スキル：Python、LLM、RAG、PyTorch、FastAPI、Docker、AWS、MLOps、Prompt Engineering

【提供サービス】
- AI コンサルティング（戦略立案・技術選定・PoC 開発）
- AI システム開発（チャットボット・文書検索・分析システム）
- LLM ファインチューニング / RAG 構築
- MLOps・本番展開支援

お問い合わせはサイトのコンタクトフォームからどうぞ。
簡潔でわかりやすい回答を心がけてください。"""

# Anthropic クライアント
client = Anthropic(api_key=API_KEY) if API_KEY else None


class Handler(SimpleHTTPRequestHandler):
    """静的ファイル配信 ＋ /api/chat エンドポイントを処理するハンドラー"""

    def log_message(self, fmt, *args):
        # アクセスログを見やすくフォーマット
        print(f"  {self.address_string()} {fmt % args}")

    def do_POST(self):
        """POST /api/chat を処理する"""
        if self.path != "/api/chat":
            self._respond(404, {"error": "Not Found"})
            return

        if not client:
            self._respond(500, {"error": "ANTHROPIC_API_KEY が設定されていません"})
            return

        # リクエストボディを読み込む
        try:
            length   = int(self.headers.get("Content-Length", 0))
            body     = json.loads(self.rfile.read(length))
            messages = body.get("messages", [])
        except (json.JSONDecodeError, ValueError):
            self._respond(400, {"error": "リクエストの形式が不正です"})
            return

        if not messages:
            self._respond(400, {"error": "メッセージが空です"})
            return

        # Claude API を呼び出す
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
            reply = response.content[0].text
            self._respond(200, {"content": reply})
        except Exception as e:
            print(f"  ❌ Claude API エラー: {e}")
            self._respond(500, {"error": "AI との通信に失敗しました"})

    def _respond(self, status: int, data: dict):
        """JSON レスポンスを返す"""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        # CORS ヘッダー（ローカル開発用）
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """CORS プリフライトリクエストに対応"""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main():
    # サーバーをサイトのディレクトリから起動
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    server = HTTPServer(("", PORT), Handler)

    print(f"✅  サーバー起動中: http://localhost:{PORT}")
    if API_KEY:
        print(f"🔑  ANTHROPIC_API_KEY: 設定済み")
    else:
        print(f"⚠️   ANTHROPIC_API_KEY: 未設定（チャットボットは動作しません）")
        print(f"     → export ANTHROPIC_API_KEY=sk-ant-... を実行してから再起動してください")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑  サーバーを停止しました")
        server.server_close()


if __name__ == "__main__":
    main()

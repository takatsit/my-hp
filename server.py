#!/usr/bin/env python3
"""
server.py — Claude API プロキシ兼静的ファイルサーバー

使い方:
  .env ファイルに ANTHROPIC_API_KEY を設定してから起動する
  → python3 server.py
  → http://localhost:3000 でサイトを開く
"""

import os
import json
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from anthropic import Anthropic

# ── .env ファイルを読み込む ────────────────────
def load_env(path: str = ".env"):
    """シンプルな .env ローダー（python-dotenv 不要）"""
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        # 環境変数が未設定の場合のみ .env の値を使う
        os.environ.setdefault(key.strip(), value.strip())

load_env()

# ── 設定 ──────────────────────────────────────
PORT       = int(os.environ.get("PORT", 3000))
API_KEY    = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL      = "claude-opus-4-6"   # 最高性能モデルを使用
MAX_TOKENS = 16000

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
        print(f"  {self.address_string()} {fmt % args}")

    # ── POST /api/chat ─────────────────────────
    def do_POST(self):
        if self.path != "/api/chat":
            self._json(404, {"error": "Not Found"})
            return

        if not client:
            self._json(500, {"error": "ANTHROPIC_API_KEY が設定されていません"})
            return

        # リクエストボディを読み込む
        try:
            length   = int(self.headers.get("Content-Length", 0))
            body     = json.loads(self.rfile.read(length))
            messages = body.get("messages", [])
        except (json.JSONDecodeError, ValueError):
            self._json(400, {"error": "リクエストの形式が不正です"})
            return

        if not messages:
            self._json(400, {"error": "メッセージが空です"})
            return

        # ── Claude API ストリーミング呼び出し ──
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            # streaming=True でトークンを逐次送信する
            with client.messages.stream(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=messages,
            ) as stream:
                for text_chunk in stream.text_stream:
                    # SSE フォーマット: "data: {...}\n\n"
                    payload = json.dumps({"delta": text_chunk}, ensure_ascii=False)
                    self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
                    self.wfile.flush()

            # 完了シグナルを送信
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()

        except Exception as e:
            print(f"  ❌ Claude API エラー: {e}")
            # ストリーム開始前にエラーが発生した場合のみ JSON で返す
            try:
                err_payload = json.dumps({"error": "AI との通信に失敗しました"})
                self.wfile.write(f"data: {err_payload}\n\n".encode("utf-8"))
                self.wfile.flush()
            except Exception:
                pass

    # ── CORS プリフライト ──────────────────────
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ── JSON レスポンスヘルパー ────────────────
    def _json(self, status: int, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def main():
    # サイトのディレクトリから起動
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    server = HTTPServer(("", PORT), Handler)

    print(f"✅  サーバー起動中: http://localhost:{PORT}")
    print(f"🤖  モデル: {MODEL}")
    if API_KEY:
        print(f"🔑  ANTHROPIC_API_KEY: 設定済み")
    else:
        print(f"⚠️   ANTHROPIC_API_KEY: 未設定")
        print(f"     → export ANTHROPIC_API_KEY=sk-ant-... を実行してから再起動してください")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑  サーバーを停止しました")
        server.server_close()


if __name__ == "__main__":
    main()

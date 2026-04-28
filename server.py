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
SYSTEM_PROMPT = """あなたは「伊藤誉貢（いとう たかみつ）」のポートフォリオサイトに設置された AI アシスタントです。
訪問者からの質問に、丁寧かつ簡潔な日本語でお答えください。
以下のサービス情報・実績・FAQ をもとに、正確な情報を提供してください。
情報に記載のない内容は「詳細はお問い合わせください」とご案内ください。

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【プロフィール】
━━━━━━━━━━━━━━━━━━━━━━━━━━━
氏名　：伊藤 誉貢（いとう たかみつ）
職業　：AI エンジニア
得意領域：機械学習・生成 AI の研究から本番システムの設計・実装まで幅広く対応
スキル：Python / LLM / RAG / PyTorch / FastAPI / Docker / AWS / MLOps / Prompt Engineering
信条　：技術で「面白い」と「役に立つ」を同時に実現する

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【サービス一覧】
━━━━━━━━━━━━━━━━━━━━━━━━━━━

■ AI コンサルティング
  LLM・RAG・AI システム構築に関する戦略立案・技術選定・PoC 開発まで幅広く支援します。
  ビジネス課題を整理し、最適な AI ソリューションを提案します。

■ AI システム開発
  チャットボット・文書検索・分析システムなど、生産環境での運用を想定した
  堅牢な AI アプリケーションを設計・実装します。

■ LLM ファインチューニング / RAG 構築
  自社データに合わせたモデルカスタマイズや、社内ドキュメントを活用した
  高精度検索（RAG）システムを構築します。

■ MLOps・本番展開支援
  モデルの CI/CD パイプライン構築から、AWS / Docker を活用した本番環境への
  展開・監視体制の整備まで対応します。

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【料金について】
━━━━━━━━━━━━━━━━━━━━━━━━━━━
案件の規模・内容・期間によって異なります。
スポット相談（単発）から長期契約まで柔軟に対応しています。
まずはお問い合わせフォームよりご連絡ください。要件ヒアリングのうえ、お見積もりをご提示します。

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【主な実績】
━━━━━━━━━━━━━━━━━━━━━━━━━━━
・社内ドキュメント RAG 検索システム
　数千件の社内マニュアルを対象にした RAG ベースの検索エンジンを構築。
　回答精度 85% 以上を達成し、問い合わせ対応時間を 60% 削減。
　（使用技術：Python / RAG / FastAPI / AWS）

・カスタマーサポート AI チャットボット
　Claude API を活用した問い合わせ自動応答システムを開発。
　FAQ 学習と人間へのエスカレーション機能を実装し、一次解決率 70% を実現。
　（使用技術：LLM / Claude API / Node.js / Docker）

・MLOps パイプライン構築
　PyTorch モデルの学習・評価・デプロイを自動化する CI/CD パイプラインを AWS 上に構築。
　モデルの本番リリースサイクルを 2 週間から 2 日に短縮。
　（使用技術：MLOps / PyTorch / AWS / GitHub Actions）

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【営業時間・連絡先】
━━━━━━━━━━━━━━━━━━━━━━━━━━━
対応時間　：平日 10:00〜18:00（基本フルリモート対応）
メール　　：taka.aicreate0707@gmail.com
返信目安　：2 営業日以内
※ オンラインミーティング（Zoom・Google Meet）にも対応しています。

━━━━━━━━━━━━━━━━━━━━━━━━━━━
【よくある質問（FAQ）】
━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q: どんな案件を受け付けていますか？
A: AI コンサルティング・LLM / RAG システム開発・MLOps 構築・AI 活用戦略の立案など、
   AI 全般に関わる案件を承っています。業種・規模を問わずご相談ください。

Q: 費用の目安はありますか？
A: 案件の規模・内容によって異なるため、まずはお問い合わせフォームよりご連絡ください。
   要件をヒアリングのうえ、お見積もりをご提示します。
   スポット相談から長期契約まで柔軟に対応しています。

Q: 対応可能な LLM・AI モデルは何ですか？
A: Claude（Anthropic）・GPT-4o（OpenAI）・Gemini（Google）・
   オープンソースモデル（LLaMA・Qwen など）に対応しています。
   要件に応じて最適なモデルをご提案します。

Q: プロジェクトはどのように進みますか？
A: ①要件ヒアリング → ②提案・お見積もり → ③PoC（概念実証）→ ④本番開発 → ⑤リリース・運用支援
   の流れが基本です。PoC フェーズで費用対効果を確認してから本開発に進むことも可能です。

Q: 情報の守秘義務（NDA）はありますか？
A: はい。ご要望に応じて NDA（秘密保持契約）を締結したうえでプロジェクトを進めます。
   お客様の機密情報は厳重に管理し、第三者への開示は一切行いません。

Q: リモートでの対応は可能ですか？
A: 基本的にフルリモートで対応しています。
   オンラインミーティング（Zoom・Google Meet など）を活用し、全国どこからでもご依頼いただけます。
"""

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

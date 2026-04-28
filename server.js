// server.js — Claude API プロキシ兼静的ファイルサーバー
const express   = require('express');
const Anthropic = require('@anthropic-ai/sdk');
const path      = require('path');

const app  = express();
const PORT = process.env.PORT || 3000;

// JSON ボディのパース
app.use(express.json());

// 静的ファイルの配信（index.html などを提供）
app.use(express.static(path.join(__dirname)));

// Claude API クライアントの初期化
const anthropic = new Anthropic({
  apiKey: process.env.ANTHROPIC_API_KEY,
});

// チャット API エンドポイント
app.post('/api/chat', async (req, res) => {
  const { messages } = req.body;

  // バリデーション
  if (!Array.isArray(messages) || messages.length === 0) {
    return res.status(400).json({ error: 'メッセージが不正です' });
  }

  try {
    const response = await anthropic.messages.create({
      model:      'claude-sonnet-4-6',
      max_tokens: 1024,
      system: `あなたは伊藤誉貢のポートフォリオサイトの AI アシスタントです。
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
簡潔でわかりやすい回答を心がけてください。`,
      messages,
    });

    res.json({ content: response.content[0].text });
  } catch (err) {
    console.error('Claude API エラー:', err.message);
    res.status(500).json({ error: 'AI との通信に失敗しました' });
  }
});

app.listen(PORT, () => {
  console.log(`✅ サーバー起動中: http://localhost:${PORT}`);
  console.log(`🔑 ANTHROPIC_API_KEY: ${process.env.ANTHROPIC_API_KEY ? '設定済み' : '⚠️  未設定（要設定）'}`);
});

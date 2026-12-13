# decision-skills

[English](README.md) | **日本語**

意思決定工学の手法で、日常の「決められない」を整理する [Agent Skill](https://agentskills.io) です。
AIの印象で答えを出すのではなく、計算の根拠を見せます。

「どの車を買うべき？」「賃貸のままでいい？」「会社を辞めて起業すべき？」とAIに聞くと、このスキルは次の順に進めます。

1. **意思決定の型を判定する**：候補から選ぶのか、買うか借りるかなのか、リスクのある一歩なのか。
2. **入力の下書きを出す**：重み、一対比較、確率をAIが先に提案し、ユーザーは違和感のある所だけ直す。
3. **計算はスクリプトで行う**：AHPと一貫性チェック、総保有コスト、期待値と後悔。暗算や雰囲気に任せない。
4. **答えの頑健さを確かめる**：重みや確率がどれだけ動くと1位が入れ替わるかを出す。
5. **1画面の意思決定メモで返す**：推奨、理由、結論が変わる条件、次の一手。

## ほかの意思決定スキルとの違い

意思決定系のスキルの多くは、どんな問題にも重み付きのメリット・デメリット表を作ります。
実際の意思決定には型があり、型ごとに合う手法があります。

| 型 | 例 | 手法 | コマンド |
|---|---|---|---|
| **候補から1つ選ぶ** | 車、物件、内定先、学校 | AHP（Saaty）＋重み付き評価、整合度、重みの感度分析 | `choose` |
| **買うか借りるか、今か後か** | 車の購入かカーシェアか、自宅ジムかジム会員か | 総保有コスト、損益分岐の利用回数・期間、割引現在価値 | `cost` |
| **やるか、やめるか** | 転職、起業、海外移住 | 利得表、期待値、マクシミン、ミニマックス・リグレット、確率の感度分析 | `risk` |

ほかにも、普通のプロンプトではやらないことをします。

- **矛盾を見つける**：A＞B、B＞C、C＞Aのような判断をすると、整合度（C.R.）を計算し、見直すべき比較を名指しする。
- **僅差なら僅差と言う**：「『積載』の重みが0.30から0.06に下がると1位が入れ替わる」のように、1つの点数より役に立つ情報を出す。
- **事実と判断を分ける**：価格などの事実はユーザーか出典から取り、推定値は推定と明記する。
- **判断ルールが割れたら説明する**：期待値は「転職」、後悔の最小化は「副業で試す」と割れたとき、それは計算ではなくリスクの取り方の問題だと伝える。

## 例

`examples/car-choose.ja.json`：通勤と週末のゴルフ用に、どの車を買うか

```
| 順位 | 選択肢                  | 総合得点 |
|------|-------------------------|----------|
| 1    | 中古ステーションワゴンB | 0.428    |
| 2    | 中古ハッチバックA       | 0.294    |
| 3    | 新車コンパクトC         | 0.279    |

感度分析（重みがどこまで動くと1位が入れ替わるか）
| 評価項目 | 重みの変化   | 逆転する選択肢    |
|----------|--------------|-------------------|
| 積載     | 0.30 → 0.06 | 中古ハッチバックA |
| 価格     | 0.36 → 0.66 | 中古ハッチバックA |
| 安全装備 | 0.23 → 0.70 | 新車コンパクトC   |
| 燃費     | 0.11 → 0.74 | 新車コンパクトC   |
```

ワゴンBの1位は、積載をほとんど重視しなくならない限り変わりません。この結論はかなり頑健です。
`examples/` の数値はすべて架空です。

## インストール

**Agent Skills対応のエージェント全般**（Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilotなど）は、[skills CLI](https://skills.sh)で入れられます。

```bash
npx skills add yoshi73/decision-skills
```

**Claude Code** のプラグインマーケットプレイス：

```
/plugin marketplace add yoshi73/decision-skills
/plugin install decision-engineering@decision-skills
```

**Claudeアプリ（claude.ai／デスクトップ）**：[Releases](../../releases) から `decision-engineering.zip` をダウンロードし、カスタムスキルとしてアップロードします（[手順](https://support.claude.com/en/articles/12512180-using-skills-in-claude)）。

**手動**：`skills/decision-engineering/` をエージェントのスキル用フォルダ（`~/.claude/skills/` や `~/.codex/skills/` など）にコピーします。

あとは「この3つの物件で迷っていて…」と話しかけるだけです。

## 計算スクリプトを直接使う

スクリプトは単体で動きます（Python 3.9以上、標準ライブラリのみ）。

```bash
python3 skills/decision-engineering/scripts/decide.py choose examples/car-choose.ja.json
python3 skills/decision-engineering/scripts/decide.py cost   examples/car-cost.ja.json
python3 skills/decision-engineering/scripts/decide.py risk   examples/job-risk.ja.json --format json
```

入力の形式：[choose](skills/decision-engineering/references/choose.md) ·
[cost](skills/decision-engineering/references/cost.md) ·
[risk](skills/decision-engineering/references/risk.md)（英語）

## 今後の予定

- `allocate`：限られた時間やお金を配分する（線形計画法）
- `vote`：友人との旅行先など、複数人で決める（ボルダ得点、コンドルセ方式）

## 作者について

よし（yoshi73）。プリセールスSEで、大学では経営工学を専攻し、意思決定工学に関心を持ち続けてきました。
手法そのものは教科書どおりのオペレーションズ・リサーチです。それを、人が実際に直面する意思決定で使える形にすることを目指しています。

考える補助のためのツールであり、金融・法律・医療の専門的な助言ではありません。

## ライセンス

[MIT](LICENSE)

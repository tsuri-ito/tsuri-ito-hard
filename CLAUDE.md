# tsuri-ito-hard

ガンシューティング用の自作コントローラー（XIAO ESP32C3 の銃 + ESP32-C3 SuperMini のドングル + Unity）。

## 必ず守ること
- **ユーザーへの返答はすべて日本語で書く。** ツールを続けて実行したあとの短い報告も日本語。詳細は `.claude/skills/japanese-reply/SKILL.md`
- 書き込み前に、ポートにつながっているボードを **MAC アドレスで確認** する（XIAO と SuperMini は同じポート名になる）

## 資料
- 仕様：`docs/spec_A_LED2_IMU.md`（採用中）、`docs/spec_B_LED4_PnP.md`
- 手順・記録：`docs/procedure.md`
- 試作の銃の全体配置図（基板・LED・ボタン）：`docs/proto_overview.html`
- 試作基板（PC給電）：`docs/proto_board.md`、図入り手順 `docs/proto_board_guide.html`、はんだ付け講座 `docs/soldering_lecture.html`
- 必要なものリスト（部品・電源・道具）：`docs/parts_list.md`
- 故障の切り分け：`docs/bench_test.md`（BenchTest ファーム + `tools/bench_log.py`）

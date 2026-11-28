# ガンコントローラー 作業手順書

最終更新: 2026-11-19
ステータス: 着手前（ドングルから作る）

---

## 0. この文書について

- 対象：ガンシューティング用コントローラーの試作を、**どの順番で・何をすれば・どうなれば完了か**をまとめた手順書
- 前提となる仕様：
  - [spec_A_LED2_IMU.md](spec_A_LED2_IMU.md)（方式A：LED 2個＋GY-521）
  - [spec_B_LED4_PnP.md](spec_B_LED4_PnP.md)（方式B：LED 4個のみ）
- 進め方：**各ステップの「完了条件」を満たしてから次へ進む**。うまくいかないときは各ステップの「切り分け」を上から順に確認する
- 方式A・Bで共通の部分（ドングル、無線、Unity受信）を先に作り、そのあと方式ごとの部分に分かれる

### 0.1 作業ルール（AIアシスタント向け）
過去の Arduino 開発（game1 プロジェクト）と同じルールで進める。

| # | ルール |
|---|---|
| 1 | 1.1 の「手元にある部品」に無い部品を、持っている前提で使わない。必要なら「追加で必要」と明記して確認を取る |
| 2 | ピン配置・向き・印字は個体差があるため、断定できなければ推測で進めず、写真や印字の読み取りを依頼する |
| 3 | 配線は必ず「接続元 → 接続先」の表形式で書く。ブレッドボードを使う場合は穴の位置まで指定する |
| 4 | 電源（5V / 3V3）と GND の配線を省略しない |
| 5 | シリアル出力は英語（ASCII）のみ（文字化け防止） |
| 6 | 新しいライブラリを使うときは `arduino-cli lib install "<名前>"` も示す |
| 7 | 動かないときの切り分け手順（何を確認すればどこが原因か分かるか）も一緒に示す |
| 8 | ビルド・書き込みは arduino-cli で行う |

### 0.2 方針変更（2026-11-20）
カメラ処理は Python ではなく **Unity 内（WebCamTexture + Compute Shader）**で行い、1つの macOS アプリにまとめる。詳細は spec_A 0.1。ステップ7 は内蔵カメラで LED が検出できるかの確認に置き換える。

---

## 1. 前提

### 1.1 手元にある部品（2026-11-19 時点）
| 部品 | 状態 |
|---|---|
| Seeed XIAO ESP32C3（ピンはんだ付け済み、外付けアンテナ付属） | あり |
| ESP32-C3 SuperMini | あり。Mac で `/dev/cu.usbmodem101` として認識済み |
| NPNトランジスタ PN2222 / S8050 | あり |
| USB Webカメラ ELECOM UCAM-C520FBBK | あり |
| GY-521（MPU6050） | **未所持**（AliExpress 等で入手予定） |
| LED（可視光の赤・緑・青。IRは使わない）、抵抗、タクトスイッチ | **要確認** |
| ブレッドボード、ジャンパー線 | **要確認** |
| 3.7V LiPo、スライドスイッチ | **未所持**。試作中は不要（USB給電） |

### 1.2 開発環境
| 項目 | 内容 |
|---|---|
| PC | macOS |
| ビルド・書き込み | arduino-cli（`/opt/homebrew/bin/arduino-cli`）。Arduino IDE もインストール済み |
| ESP32 ボード定義 | **未インストール**（2.1 で入れる） |
| シリアルモニター | `arduino-cli monitor`、または VS Code の Serial Monitor 拡張機能 |
| ポート | `/dev/cu.usbmodemXXXX`（挿し直しで変わる。毎回 `arduino-cli board list` で確認） |
| Unity | 本プロジェクト（`HardWare-Study`） |

### 1.3 ボードごとの FQBN（書き込み時に指定するボード名）
| ボード | FQBN |
|---|---|
| ESP32-C3 SuperMini（ドングル） | `esp32:esp32:esp32c3:CDCOnBoot=cdc` |
| XIAO ESP32C3（銃） | `esp32:esp32:XIAO_ESP32C3` |

- SuperMini は「USB CDC On Boot」を有効にしないと、`Serial` の出力が USB に出てこない
- 2.1 の後に `arduino-cli board listall esp32c3` で名前が合っているか確認する

### 1.4 フォルダ構成（予定）
    Arduino/
      Dongle/Dongle.ino          … ドングル
      GunTest/GunTest.ino        … 銃（通信確認用）
      Gun/Gun.ino                … 銃（本番）
      common/packet.h            … パケット定義（ドングルと銃で共有）
    Tracker/                     … Python + OpenCV（ステップ6以降）
    Assets/Scripts/Gun/          … Unity 側

---

## 2. ステップ一覧

| # | 内容 | 必要なもの | 状態 |
|---|---|---|---|
| 1 | ESP32 ボード定義のインストール | — | ✅ 3.3.12（GitHubが遅いため tools/esp32_mirror_download.py でミラーから取得） |
| 2 | ドングル：書き込みとシリアル出力の確認 | SuperMini | ✅ |
| 3 | 銃：XIAO の書き込み確認（GunTest：LED・ボタン・GY-521） | XIAO | ✅ |
| 4 | 無線：XIAO → SuperMini で ESP-NOW（GunNowTest / DongleNowTest） | 両方 | ✅ 100回/秒・欠落0・RSSI −22dBm |
| 5 | 銃にトリガーボタンを付け、ON/OFF を無線で送る | タクトスイッチ、ブレッドボード | ✅（開発者が目視確認） |
| 6 | Unity でシリアル受信、トリガーで画面が反応する（GunReceiver / GunReceiverDebugView） | — | ✅ |
| 7 | カメラ確認：解像度・fps・露出の手動設定 | Webカメラ | 未 |
| 8A / 8B | 方式ごとの作業（4章） | — | 未 |

---

## 3. 共通ステップの手順

### ステップ1：ESP32 ボード定義のインストール
```bash
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
```
```bash
arduino-cli core install esp32:esp32 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
```
- ダウンロードは数百MB。毎回 URL を付けるのが面倒なら、`arduino-cli config add board_manager.additional_urls <URL>` で登録しておく

**完了条件**：`arduino-cli core list` に `esp32:esp32` が出る

**切り分け**
- ダウンロードが途中で失敗 → ネットワークを確認して同じコマンドを再実行
- 権限エラー → game1 と同じく `arduino-cli config set directories.user ~/Arduino` を確認

### ステップ2：ドングルの書き込みとシリアル出力
配線なし。SuperMini を USB で Mac に挿すだけ。

1. 動作確認用スケッチ `Arduino/Dongle/Dongle.ino` を作る（最初は「1秒ごとに自分の MAC アドレスと `alive` を出力する」だけ）
2. 書き込む（スケッチのフォルダ内で実行）
   ```bash
   arduino-cli compile -u -p /dev/cu.usbmodem101 --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc .
   ```
3. シリアルを確認する
   ```bash
   arduino-cli monitor -p /dev/cu.usbmodem101 -c baudrate=115200
   ```

**完了条件**：`alive` と MAC アドレス（`XX:XX:XX:XX:XX:XX`）が1秒ごとに表示される。MAC アドレスはこの文書の 5章にメモする

**切り分け**
1. `arduino-cli board list` にポートが出ない → USB ケーブルが**充電専用**でないか（データ通信できるケーブルに替える）
2. 書き込みで `Failed to connect` → **BOOT ボタンを押したまま USB を挿し直し**、離してから再度書き込む（書き込み後は RESET ボタンを押す）
3. 書き込みは成功するが何も表示されない → FQBN に `CDCOnBoot=cdc` が付いているか。RESET ボタンを押して再起動してみる
4. 文字化け → モニターの baudrate がスケッチの `Serial.begin` と同じか
5. ポートが使用中 → Arduino IDE のシリアルモニタや別の monitor を閉じる

### ステップ3：XIAO の書き込み確認
配線なし。**付属のアンテナを XIAO に取り付けてから** USB で挿す。SuperMini は挿したままでよい（ポート名で区別する）。

1. ステップ2と同じ内容のスケッチ `Arduino/GunTest/GunTest.ino` を作る
2. `arduino-cli board list` で XIAO のポート名を確認して書き込む
   ```bash
   arduino-cli compile -u -p /dev/cu.usbmodemXXXX --fqbn esp32:esp32:XIAO_ESP32C3 .
   ```

**完了条件**：XIAO の MAC アドレスと `alive` が表示される

**切り分け**：ステップ2と同じ。XIAO の BOOT ボタンは基板の「B」、RESET ボタンは「R」

### ステップ4：ESP-NOW で XIAO → SuperMini
配線なし。両方を USB で Mac に挿す（XIAO はモバイルバッテリーでもよい）。

1. `Arduino/common/packet.h` に仕様書 6.1 のパケット構造体を定義する（最初は seq と gunId だけ使う）
2. XIAO：10Hz でブロードキャスト送信
3. SuperMini：受信したら `rx seq=123 gun=0 rssi=-45` のように**テキストで**出力（まだ仕様書 6.2 のバイナリ形式にはしない）
4. 両者の Wi-Fi チャンネルを同じ値（例：1）に固定する

**完了条件**：SuperMini のモニターに seq が1ずつ増えながら表示され、欠落がほぼない

**切り分け**
1. 何も受信しない → 両方のチャンネルが同じか。送信側で `esp_now_send` の戻り値と送信コールバックの結果を出力して、送信自体が成功しているか
2. 送信は成功するが受信しない → 受信側で `esp_now_register_recv_cb` を呼んでいるか。ESP32 ボード定義 3.x では受信コールバックの引数の形が変わっているので、コンパイルエラーになっていないか
3. ときどき欠落する → XIAO のアンテナが付いているか。2台を 1m ほど離してみる（近すぎても不安定になることがある）

### ステップ5：トリガーボタン
**追加で必要**：タクトスイッチ 1個、ブレッドボード、ジャンパー線（オス-オス）

配線（XIAO はブレッドボードの中央の溝をまたいで挿す。実際の行・列は挿した位置に合わせて読み替える）

| # | 接続元 | 接続先 | 備考 |
|---|---|---|---|
| 1 | XIAO `D2` | タクトスイッチの片側の足 | |
| 2 | タクトスイッチの対角の足 | XIAO `GND` | |

- `INPUT_PULLUP` を使うので抵抗も 3V3 も不要。押すと LOW
- タクトスイッチは**対角の足どうしを使う**と、向きを間違えても常時ONにならない

1. XIAO：D2 を読み、仕様書 6.1 の buttons bit0 に入れて 100Hz で送信
2. SuperMini：`rx seq=... btn=1` のように表示

**完了条件**：ボタンを押している間だけ `btn=1` になる

**切り分け**
1. 常に `btn=1` → スイッチの向き（同じ側の2本の足は内部でつながっている）。対角の足を使っているか
2. 常に `btn=0` → XIAO 単体で D2 の値をシリアル出力し、D2 の線を GND に直接触れさせて 0/1 が変わるか（変われば配線かスイッチ、変わらなければピン指定かスケッチ）

### ステップ6：Unity でシリアル受信
1. SuperMini を仕様書 6.2 のバイナリ形式（`0xAA 0x55 | len | payload | XOR`）に切り替える
2. Unity：Player Settings の Api Compatibility Level を **.NET Framework** にする
3. 受信スクリプト（別スレッドで読み、最新値だけをメインスレッドへ）を作る。ポートは `/dev/cu.usbmodem*` から自動で探す
4. トリガーで画面の色が変わる・音が鳴るなどの簡単な反応を付ける
5. デバッグ表示：受信数/秒、欠落数、チェックサムエラー数

**完了条件**：トリガーを押すと Unity の画面が反応する。受信数が約 100/秒、欠落・エラーがほぼ 0

**切り分け**
1. ポートが開けない → `arduino-cli monitor` などほかのアプリでポートを開いていないか
2. 受信数 0 → ステップ4のテキスト版に戻して、SuperMini が受信しているか確認
3. チェックサムエラーが多い → 送信側と受信側で構造体のサイズ（`#pragma pack(1)`）とエンディアンが合っているか

### ステップ7：カメラの確認
1. `system_profiler SPCameraDataType` でカメラが認識されているか
2. Python + OpenCV で 1280×720 を開き、実際の fps を測る
3. 露出の手動設定ができるか確認（OpenCV から効かなければ CameraController アプリ／uvc-util）
4. 赤LEDと緑（または青）LEDを1個ずつ点灯させる（赤：USB 5V → 150Ω → LED → GND、緑・青：100Ω）
5. 露出を下げた映像で、LEDだけが光って見え、**縁に色が残る**か確認する。2個を5cm離して、1〜2m離れたところから映し、光点の直径（px）を測る
6. 部屋の照明をつけた状態でも、照明や服の色を誤検出しないか確認する

**完了条件**：解像度・fps・露出の可否・色の判別・光点の大きさを仕様書の未確定事項に記入できた

---

## 4. 方式ごとのステップ

### 方式A（[spec_A_LED2_IMU.md](spec_A_LED2_IMU.md) 8章）
| # | 内容 |
|---|---|
| 8A-1 | GY-521 を接続し、WHO_AM_I を確認。DMP でクォータニオンをシリアル出力 |
| 8A-2 | クォータニオンを無線で送り、Unity 上の3Dモデルを回す |
| 8A-3 | LED 2個（赤＋緑、5cm間隔、PN2222 経由で D1）を付け、トラッカーで光点と色を検出 |
| 8A-4 | 照準計算、キャリブレーション、ドリフト量の測定 |

GY-521 が届くまでは 8A-3（LED と検出）を先に進めてよい。

### 方式B（[spec_B_LED4_PnP.md](spec_B_LED4_PnP.md) 8章）
| # | 内容 |
|---|---|
| 8B-1 | マイコンなしの簡易マーカー（USB 5V → 抵抗 → LED×4、色は仕様書B 4.3 の緑・赤・青・赤）で `solvePnP` の精度を測る |
| 8B-2 | 精度が実用的なら、XIAO から LED を制御し、照準を Unity に表示 |
| 8B-3 | キャリブレーション |

### 比較と判断
- 両方で同じテスト（画面の9点を狙う、固定時のブレ、素早く振ったときの追従、LEDを手で隠したとき）を行い、結果をこの文書に記録する
- 3人プレイの見込み（カメラ 30fps の制約）も含めて、どちらの方式で進めるか決める

---

## 5. 記録

| 項目 | 値 |
|---|---|
| SuperMini の MAC アドレス | 88:56:A6:7B:B0:64 |
| XIAO の MAC アドレス | 80:F1:B2:61:86:C8 |
| ESP-NOW チャンネル | 1（予定） |
| カメラ実測：解像度 / fps / 露出手動 / 色の判別 / 光点の直径 | （ステップ7で記入） |

### 5.1 SuperMini の発熱（2026-11-20 測定、HeatCheck）
| 条件 | チップ温度 |
|---|---|
| 無線 OFF・80MHz | 約35℃ |
| ESP-NOW 受信・80MHz・TX最小（Dongle と同じ） | 約59℃で安定 |
| ESP-NOW 受信・160MHz・TX標準 | 約63℃で安定 |

- 発熱の原因は無線の受信（常時 ON が必要）。ボードの故障ではない
- Dongle は 80MHz・TX最小・75℃で無線停止（LED高速点滅）
- 使用中は触らない。USB延長ケーブルで Mac 本体から離すとよい

### 5.2 GY-521 が応答しない問題（2026-11-20 解決）
- 症状：WHO_AM_I=0x00 と 0x72 を行き来する。ブレッドボードを外して直接配線しても再発
- 切り分け：無線 OFF のテストビルド（`--build-property "compiler.cpp.extra_flags=-DNO_RADIO"`）では安定 → **無線送信が原因**
- 対策：銃の送信出力を `WiFi.setTxPower(WIFI_POWER_5dBm)` に下げたところ、無線 ON でも安定（imu=OK が継続）
- 補足：GY-521 は互換チップ（WHO_AM_I=0x72）。ライブラリのオフセット補正は終わらないため省略。起動後 約15秒はヨーが流れる（DMP の自動補正）ので静止させる
- 調査中の注意：XIAO と SuperMini は同じポート名になるため、書き込み前に MAC を確認する（XIAO 80:F1:B2:61:86:C8 / SuperMini 88:56:A6:7B:B0:64）
- **2026-11-20 追記（訂正）**：ベンチテスト（bench_test.md 2.1）で、真の原因は **XIAO とブレッドボードの接触不良** と判明。ブレッドボードなしの直接配線では、無線 20dBm でも I2C は 100% 成功した。上の「無線送信が原因」は誤り

### 5.3 Unity の動きが極端に遅い問題（2026-11-23 解決）
- 症状：Unity は 280FPS 出ているのに packets/s がほぼ 0。Cube がカクカク動く
- 原因：**銃（XIAO）の USB シリアルを誰も読んでいないと、`Serial.printf` が詰まって銃の loop がほぼ止まる**（送信が約1回/秒になる）。銃のポートを読んでいると正常なので、確認のときは気づきにくい
- 対策：Gun.ino / Dongle.ino の `Serial.begin` の直後に `Serial.setTxTimeoutMs(0)` を追加（Dongle は1フレームを1回の write で送るようにも変更）。修正後、銃のポートを読まなくても約134パケット/秒

### 5.4 試作銃の設定（2026-11-26 確定。この状態で正常に動くことを確認）
基板（GY-521 の取り付け向き）は今後変えないので、**以下を基準に開発する**。値はシーン（`Assets/Scenes/SampleScene.unity`）に保存済みで、スクリプトの初期値も同じ値に揃えてある。

#### 機材
| もの | 内容 |
|---|---|
| 銃 | XIAO-C（MAC `1C:DB:D4:EC:E1:BC`）、試作基板（76×36）、GY-521（WHO_AM_I＝0x68）、ファーム `Arduino/Gun` |
| ドングル | ESP32-C3 SuperMini（MAC `88:56:A6:7B:B0:64`）、ファーム `Arduino/Dongle`（送信元の MAC を付けて PC へ送る、PC からの LED 命令を銃へ送る） |
| 銃の電源 | **USB（モバイルバッテリー・充電器・Mac）**。電池（単3×3、1N4007 経由）は 2026-11-28 にファームを CPU 80MHz・TX 2dBm に下げてから使えるようになった（5.6）。電池が減ると再発しうる |

#### GunReceiver（GameObject (1)）
| 設定 | 値 | 意味 |
|---|---|---|
| Axis：Unity X | **Minus Y** | センサー → Unity の軸の組み合わせ。`ToUnity(q) = (-q.y, -q.x, -q.z, q.w)` |
| Axis：Unity Y | **Minus X** | |
| Axis：Unity Z | **Minus Z** | |
| Port Name | **空欄** | 空欄なら `/dev/cu.usbmodem*` を全部試し、ドングルの信号が来るポートを自動で選ぶ（銃を USB でつないでいても間違えない） |
| Baud Rate | 921600 | |
| Dtr Enable | ON | |
| Use Fake Data | OFF | |
| Disconnect Seconds | 1 | この秒数データが来なければ「切れた」 |
| Blink On Connect | ON | 銃とつながったら LED を 3 回点滅 |

#### GunShooterGame（GameObject）
| 設定 | 値 | 意味 |
|---|---|---|
| Barrel Axis | **(1, 0, 0)** | 銃口は Unity 変換後の +X 方向 |
| Invert Yaw | **ON** | 左右を反転 |
| Invert Pitch | OFF | 上下はそのまま |
| Invert Roll | OFF | ひねりはそのまま |
| Sensitivity | 1.5 | 銃の角度 × 1.5 で照準が動く |
| Smoothing | 15 | |
| Deadzone | 0.3° | |
| Roll Camera | OFF | |
| Recenter Hold Time | 1 秒 | トリガー長押しで正面リセット（キャリブレーションボタン / R キーでも可） |
| Time Limit / Max Targets / Bullet Speed | 60 / 4 / 80 | ゲームの調整値 |

#### テスト用画面（GunTestHud）
- Play すると GunReceiver に自動で付く。右側のパネルで、接続の状態・ポート・XIAO の呼び名と MAC・IMU・LED の状態を表示する
- LED：点灯／消灯／点滅（1 秒あたりの回数を入力）／1 回光らせる。トリガーを押すと LED を 1 回光らせる（ON）
- 「再接続」ボタン（ポート名の欄が空なら自動で探す）、「ログをコピー」ボタン
- ボタンの押した・離したは全部ログに残る。スクリプトからは `GunReceiver.ButtonEvent`、`GunConnected`、`GunDisconnected` で受け取れる

#### メモ
- 2026-11-26 に軸の組み合わせを何度か入れ替えて試した結果、上の組み合わせ（Axis＝-Y, -X, -Z と Invert Yaw ON）で正常に動いた。以前の変換 `new Quaternion(-x, -z, -y, w)`（〜11-23）は使わない
- 照準は**銃口の向きベクトルだけ**から計算する（オイラー角に分解すると、ひねりが上下に混ざる）
- 正面は「キャリブレーションボタンを押したときの向き」。起動後 約3秒で自動設定されるが、ヨーが流れるので黄色い柱に向けて押し直す
- 書き込み前は MAC でボードを確認する（銃とドングルを両方 Mac につなぐと、ポートが `usbmodem101` と `usbmodem1101` のように分かれる。番号は挿す場所で変わる）
- シーン構成：GameObject（GunShooterGame ON / SerialInput OFF / TiltShooterGame OFF）、GameObject (1)（GunReceiver ON / GunReceiverDebugView OFF）、Cube
- 未解決：引き金のボタンが反応しないことがある（D2 側の接触）、電池で動かすと落ちる（5.6 でファーム側の対策済み。ダイオードは 1N5819 に替える予定）

### 5.5 ICM-42670（Conta 6軸センサー）の検証（2026-11-24〜25、故障と判断）
- 検証スケッチ：`Arduino/IMUCheck`（MPU6050系 / ICM-42670 / BMI160 / LSM6 を判定し、静止テストで合否）
- 最初は I2C で応答（0x68、WHO_AM_I=0x67）したが、計測モード（PWR_MGMT0）をオンにするとセンサーがリセットされ、値は -32768 のまま。当時は残量 10% 未満の PC から給電しており、XIAO の 3V3 が 2.6V まで下がっていた
- 1回目のはんだ付けやり直し後も同じ症状（応答はするが計測できない）。その後、テスターで電圧・導通・抵抗を測り、モバイルバッテリー給電も試した後から、I2C にまったく応答しなくなった。XIAO 2台（1c:db:d4:ec:e1:f4 / 1c:db:d4:ec:e1:bc）、ユニバーサル基板・ブレッドボードのどちらでも、全ピン総当たり（I2CPinFind）で応答なし
- モジュール単体はテスターで正常（3.3V-GND 1.7MΩ、SDA/SCL プルアップ 3.2V、XIAO D4/D5 ↔ SDA/SCL 導通あり）。IO4 を抵抗経由で 3.3V にしても変化なし
- オシロ（AckProbe、XIAO の D4 で観測）：センサーをつなぐと SDA が 0V に張り付く。このとき IMUCheck のスキャンで 40 以上のアドレスに偽の ACK が出る
- はんだを全部外したモジュール単体で SDA↔GND ≒ 0Ω（SCL↔GND は約 12MΩ）。モジュールにプルアップ抵抗はない（SCL↔3.3V は MΩ）
- 結論：チップ内部で SDA が GND とショートしている。故障確定。次に試すときは、十分な電源（充電済みの PC かモバイルバッテリー）から給電し、はんだごては 2〜3 秒で離す
- テスター（FNIRSI 2C53T）の注意：⏯ キーで HOLD がかかると表示が固まり、導通の音も鳴らない

### 5.6 電池で LED が点滅し、トリガーが効かなくなる問題（2026-11-28 解決）
- 症状：電池で動かしてしばらくすると、銃の LED が 1 秒ぐらいの間隔で点滅し、Unity でトリガーが反応しなくなる。センサーの値は Unity に届き続ける。リセットボタンを押すと一時的に直る。点滅中は USB を挿しても Mac から銃が見えない
- 調べ方：Gun.ino に計測を追加（毎秒の `diag` 行、50ms 以上止まると `STALL` 行、起動回数とリセットの理由を NVS に記録する `boot=` 行）。電池で点滅させたあと、**電池のスイッチを切ってから** USB を挿して読んだ（点滅中は USB が認識されない）。ログは `tools/gun_log.py <MAC> <ファイル>`（MAC でポートを探すので、ドングルを開いてしまわない）
- 結果：電池で約 9 分の間に **ブラウンアウト 359 回**（`boot=#362 brownouts=359 crashes=0`）。`stalls=0` で、ファームは止まっていなかった
- 原因：単3×3 → **1N4007**（約 0.8〜1V 下がる）→ 5V ピンでは電圧の余裕が小さく、無線を送る瞬間の電流で電圧が下がってリセットしていた。リセットのたびに LED が一瞬消え（点滅に見える）、起動に 1 秒以上かかるのでトリガーを取りこぼす。チップがリセットを繰り返すので USB も認識されない
- 対策：Gun.ino を **CPU 80MHz**（`setCpuFrequencyMhz(80)`）、**送信出力 2dBm**（`WIFI_POWER_2dBm`）に変更（ドングルと同じ）。電池で約 6 分動かしてブラウンアウト 0 回（362 → 362）。USB では送信 約 130 回/秒、loop 約 730 回/秒で問題なし
- 残っていること：1N4007 での電圧の下がりはそのまま。電池が減ると再発しうるので、**1N5819 に交換する**（D1、帯を (22,5) 側）。必要なら 5V–GND に 470〜1000µF のコンデンサを足す。LED を減らしたり抵抗を変えたりしても効果は小さい（2 個で約 15mA、無線のピークは数百 mA）
- XIAO-A・XIAO-C に書き込み済み（XIAO-C は gap の計測の修正後のもの。XIAO-A はその前の版）。XIAO-C は GY-521 が読めないまま（WHO_AM_I が 0x62 など不定、I2C 復旧後の SDA が LOW＝D4 にプルアップが届いていない。D4/D5 の接触不良を疑う）
- `brownouts` などの累計は NVS に残る（2026-11-28 時点で XIAO-A は boot #371、brownouts 362）。再発したかは、この数が増えたかで分かる

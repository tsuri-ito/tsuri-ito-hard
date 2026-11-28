# tsuri-ito-hard

マグロ銃コントローラーのハードウェア一式（ファーム・資料・検証用 Unity プロジェクト）。

- マグロ銃：Seeed XIAO ESP32C3 + GY-521（MPU-6050）+ 引き金（D2）+ キャリブボタン（D3）+ LED
- ドングル：ESP32-C3 SuperMini（銃から ESP-NOW で受け取り、USB シリアルで PC へ送る）
- ゲーム本体は別リポジトリ [tsuri-ito/tsuri-ito-unity](https://github.com/tsuri-ito/tsuri-ito-unity)

## フォルダ構成

| 場所 | 中身 |
|---|---|
| `Arduino/Gun/` | 銃のファーム |
| `Arduino/Dongle/` | ドングルのファーム |
| `Arduino/libraries/GunPacket/` | 銃とドングルで共有するパケット定義 |
| `Arduino/*Test*` `*Check*` ほか | 検証用スケッチ（BenchTest, PinCheck, IMUCheck, I2CScan など） |
| `docs/` | 仕様（`spec_A_LED2_IMU.md` が採用中）、手順・記録（`procedure.md`）、配線・基板・はんだ付け資料、`bench_logs/`、段ボール筐体（`cardboard/`） |
| `tools/` | Python スクリプト（`bench_log.py`、資料の生成など） |
| `wokwi/` | Wokwi の配線図 |
| `Tracker/` | カメラ確認スクリプト |
| `Assets/` `Packages/` `ProjectSettings/` | 検証用 Unity プロジェクト（Unity 6000.3.28f1）。`Assets/Scripts/Gun/GunReceiver.cs` が受信クラスの元 |

3D モデル（`Models/`）はこのリポジトリには入れていない。

## ファームの書き込み

### 必要なもの
- [arduino-cli](https://arduino.github.io/arduino-cli/)
- ESP32 コア `esp32:esp32` **3.3.12**
  ```bash
  arduino-cli core install esp32:esp32@3.3.12 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
  ```
- MPU6050 ライブラリ **1.4.5**（銃のみ）
  ```bash
  arduino-cli lib install "MPU6050@1.4.5"
  ```

### 書き込む前に：どのボードか MAC で確かめる
XIAO と SuperMini は同じようなポート名（`/dev/cu.usbmodem*`）になるので、必ず MAC で確認する。
```bash
ioreg -p IOUSB -l -w0 | grep "USB Serial Number"
```

### 書き込みコマンド（`Arduino/` で実行）
銃：
```bash
arduino-cli compile --upload -p <port> --fqbn esp32:esp32:XIAO_ESP32C3 --libraries libraries Gun
```
ドングル：
```bash
arduino-cli compile --upload -p <port> --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc --libraries libraries Dongle
```

## ボードと GUN_ID

`Gun.ino` は自分の MAC から GUN_ID を決める（`KNOWN_GUNS` の表）。同じ機種の新しい XIAO を使うときは、この表に MAC を足す（足さなければ ID 3 になる）。

| ボード | MAC | GUN_ID |
|---|---|---|
| XIAO-C（試作銃） | `1C:DB:D4:EC:E1:BC` | 0 |
| XIAO-A | `80:F1:B2:61:86:C8` | 1 |
| XIAO-B | `1C:DB:D4:EC:E1:F4` | 2 |
| 表にない XIAO | — | 3 |

ドングルの MAC は `88:56:A6:7B:B0:64`。ドングルは送信元の MAC を付けて PC へ送るので、ドングル側の書き換えは不要。

## 検証用 Unity プロジェクト

Unity 6000.3.28f1 で開く（`Library/` は初回に自動生成される）。`Assets/Scenes/SampleScene.unity` に試作銃の設定（軸の組み合わせなど）が保存してある。詳細は `docs/procedure.md` 5.4。
GunReceiver はポート名が空欄なら `/dev/cu.usbmodem*` を全部試してドングルを自動で探すので、別の Mac でもそのまま動く。

## 現状（2026-11-28）

### `Gun.ino` に最近足したもの
- `pickGunId()`：MAC から GUN_ID を決める
- `pkt.gunId` の設定を `setupRadio()` の後ろに移した（全部の銃が ID 3 で送っていたバグの修正）
- `i2cRecover()`：起動時に SDA が LOW で固まっていたら SCL を叩いて戻す
- 引き金を引いた瞬間に LED が 120ms 消える
- シリアルに `TRIGGER pressed` を出す

### 書き込み状況
| ボード | ファーム |
|---|---|
| XIAO-A | 最新（上の変更が全部入り） |
| XIAO-C | ID の修正まで。`i2cRecover` と LED の変更は入っていないかもしれない |

### 未解決のハードの問題
- **XIAO-A**：センサーと無線は正常。引き金（D2）もキャリブボタン（D3）も XIAO に届いていない。ボタン処理を外したファームでも同じなので配線の問題。2 つのボタンに共通の GND 線を疑っている
- **XIAO-C**：センサーが応答しない（`WHO_AM_I=0x00`）。ボタンも反応しない。LED だけ動く。D2〜D5 のコネクターかはんだがまとめて浮いている可能性
- 切り分け：ジャンパー線で D2・D3 を GND に直接ふれさせ、シリアル（115200）に `TRIGGER pressed` か `trig=1` / `calib=1` が出るかを見る

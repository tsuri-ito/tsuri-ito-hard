using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace GunController
{
    /// <summary>
    /// 銃のテスト用 HUD（uGUI）。Play すると、シーンにある GunReceiver に自動で付いて画面の右側に出る。
    /// - 接続の状態、開いているポート、再接続ボタン（ポート名を空にすると自動で探す）
    /// - つながっている XIAO の呼び名と MAC、gunId、IMU、LED の状態
    /// - 銃とつながったら LED を 3 回点滅（GunReceiver.blinkOnConnect）
    /// - LED：点灯・消灯・点滅（1 秒に何回かを入力）・1 回光らせる
    /// - トリガー・キャリブレーションの「押した／離した」を全部通知して、ログに残す
    /// - 「トリガーで光らせる」が ON なら、トリガーを押した瞬間に LED を 1 回光らせる
    /// スクリプトからは GunReceiver.ButtonEvent を購読すれば同じイベントが取れる。
    /// </summary>
    [RequireComponent(typeof(GunReceiver))]
    public class GunTestHud : MonoBehaviour
    {
        public int gunId = 0;
        public bool pulseOnTrigger = true;
        public int pulseOnMs = 100, pulseOffMs = 50;
        public int logLines = 14;

        GunReceiver rx;
        Font font;
        Text infoText, logText, toastText;
        InputField blinkField, portField;
        Image toastBg;
        float toastTimer;
        readonly List<string> log = new List<string>();
        readonly List<string> fullLog = new List<string>();   // コピー用（古い順、最大 500 行）
        int trigCount, calibCount;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoAttach()
        {
            foreach (var r in Object.FindObjectsByType<GunReceiver>(FindObjectsSortMode.None))
                if (r.GetComponent<GunTestHud>() == null) r.gameObject.AddComponent<GunTestHud>();
        }

        void Start()
        {
            rx = GetComponent<GunReceiver>();
            rx.ButtonEvent += OnButton;
            rx.GunConnected += OnConnected;
            rx.GunDisconnected += OnDisconnected;
            font = Font.CreateDynamicFontFromOSFont(new[] { "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Meiryo", "Arial" }, 18);
            BuildUi();
        }

        void OnDestroy()
        {
            if (rx != null)
            {
                rx.ButtonEvent -= OnButton;
                rx.GunConnected -= OnConnected;
                rx.GunDisconnected -= OnDisconnected;
            }
        }

        // ================= イベント =================
        void OnButton(GunButtonEvent e)
        {
            if (e.GunId != gunId) return;
            string name = e.Button == GunButton.Trigger ? "トリガー" : "キャリブレーション";
            string act = e.Pressed ? "押した" : "離した";
            if (e.Pressed) { if (e.Button == GunButton.Trigger) trigCount++; else calibCount++; }
            AddLog($"{e.Time:HH:mm:ss.fff}  {name} {act}  (seq {e.Seq})");

            if (e.Pressed)
            {
                ShowToast($"{name} を押した", e.Button == GunButton.Trigger ? new Color(0.85f, 0.25f, 0.2f, 0.9f) : new Color(0.2f, 0.5f, 0.85f, 0.9f));
                if (e.Button == GunButton.Trigger && pulseOnTrigger) rx.LedPulse(pulseOnMs, pulseOffMs, gunId);
            }
        }

        void OnConnected(int id)
        {
            if (id != gunId) return;
            var g = rx.GetGun(id);
            AddLog($"{System.DateTime.Now:HH:mm:ss.fff}  銃とつながった：{g.BoardName}" + (rx.blinkOnConnect ? "（LED 3 回点滅）" : ""));
            ShowToast($"接続：{g.BoardName}", new Color(0.2f, 0.65f, 0.3f, 0.9f));
        }

        void OnDisconnected(int id)
        {
            if (id != gunId) return;
            AddLog($"{System.DateTime.Now:HH:mm:ss.fff}  銃から届かなくなった");
            ShowToast("銃との接続が切れた", new Color(0.4f, 0.4f, 0.4f, 0.9f));
        }

        void OnReconnect()
        {
            rx.portName = GunReceiver.NormalizePortName(portField.text);
            portField.text = rx.portName;
            AddLog("再接続：" + (rx.portName == "" ? "ポートを自動で探す" : rx.portName));
            rx.Reconnect();
            AddLog(rx.Status);
            if (rx.OpenPortName != null && rx.portName == "") portField.text = "";
        }

        void AddLog(string line)
        {
            fullLog.Add(line);
            if (fullLog.Count > 500) fullLog.RemoveAt(0);
            Debug.Log("[GunTestHud] " + line);   // Console からもコピーできる
            log.Insert(0, line);
            while (log.Count > logLines) log.RemoveAt(log.Count - 1);
            logText.text = string.Join("\n", log);
        }

        void ShowToast(string msg, Color c)
        {
            toastText.text = msg;
            toastBg.color = c;
            toastBg.gameObject.SetActive(true);
            toastTimer = 0.8f;
        }

        void Update()
        {
            if (toastTimer > 0f)
            {
                toastTimer -= Time.unscaledDeltaTime;
                if (toastTimer <= 0f) toastBg.gameObject.SetActive(false);
            }

            var g = rx.GetGun(gunId);
            string board = rx.HasGun(gunId)
                ? (string.IsNullOrEmpty(g.Mac) ? (rx.IsFake ? "仮データ" : "?（ドングルのファームが古い）") : $"{g.BoardName}  ({g.Mac})")
                : "（まだ受信していない）";
            string link = rx.IsFake ? "仮データ（キーボード）"
                : rx.OpenPortName == null ? "ポートを開いていない（再接続を押す）"
                : rx.IsConnected(gunId) ? "● 銃とつながっている"
                : rx.Status.StartsWith("Wrong port") ? "× このポートはドングルではない（銃の USB かも）。欄を空にして再接続"
                : "○ ドングルは開いた。銃からの受信を待っている";
            infoText.text =
                $"接続: {link}\n" +
                $"ポート: {rx.OpenPortName ?? "-"}\n" +
                $"XIAO: {board}\n" +
                $"gunId: {gunId}    受信: {rx.PacketsPerSecond} 回/秒\n" +
                (rx.HasGun(gunId)
                    ? $"IMU: {(g.ImuOk ? "OK" : "NG（GY-521 が応答しない）")}    LED: {LedName(g.LedMode)}\n" +
                      $"トリガー: {(g.Trigger ? "■ 押している" : "□")}  ({trigCount} 回)\n" +
                      $"キャリブレーション: {(g.Calib ? "■ 押している" : "□")}  ({calibCount} 回)"
                    : "");
        }

        static string LedName(GunLedMode m) => m switch
        {
            GunLedMode.On => "点灯",
            GunLedMode.Off => "消灯",
            GunLedMode.Blink => "点滅",
            _ => "1 回光る",
        };

        // ================= ボタン =================
        void OnBlink()
        {
            if (!float.TryParse(blinkField.text, out float n) || n <= 0f || n > 50f)
            {
                AddLog("点滅の回数は 0.1〜50（回/秒）で入力してください");
                return;
            }
            rx.LedBlinkPerSecond(n, gunId);
            int half = Mathf.Max(1, Mathf.RoundToInt(500f / n));
            AddLog($"LED 点滅：1 秒に {n} 回（{half} ms 点灯 / {half} ms 消灯）");
        }

        /// <summary>ログ全部（古い順）と今の状態をクリップボードに入れる。エラー文を貼り付けて送れるように</summary>
        void CopyLog()
        {
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("Status: " + rx.Status);
            sb.AppendLine(infoText.text);
            sb.AppendLine("---- log ----");
            foreach (var l in fullLog) sb.AppendLine(l);
            GUIUtility.systemCopyBuffer = sb.ToString();
            ShowToast("ログをコピーした", new Color(0.3f, 0.3f, 0.5f, 0.9f));
        }

        // ================= UI を作る =================
        void BuildUi()
        {
            if (FindFirstObjectByType<EventSystem>() == null)
            {
                var es = new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
                DontDestroyOnLoad(es);
            }

            var canvasGo = new GameObject("GunTestHud", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 100;
            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1600, 900);
            scaler.matchWidthOrHeight = 0.5f;

            // 右側のパネル
            var panel = MakeRect("Panel", canvasGo.transform, new Vector2(1, 0), new Vector2(1, 1), new Vector2(1, 0.5f));
            panel.sizeDelta = new Vector2(460, -20);
            panel.anchoredPosition = new Vector2(-10, 0);
            panel.gameObject.AddComponent<Image>().color = new Color(0, 0, 0, 0.6f);
            var v = panel.gameObject.AddComponent<VerticalLayoutGroup>();
            v.padding = new RectOffset(14, 14, 14, 14);
            v.spacing = 8;
            v.childForceExpandHeight = false;
            v.childControlHeight = true;
            v.childControlWidth = true;

            MakeText(panel, "銃のテスト", 24, FontStyle.Bold, 32);
            infoText = MakeText(panel, "", 17, FontStyle.Normal, 180);

            var row0 = MakeRow(panel, 40);
            portField = MakeInput(row0, rx.portName);
            portField.contentType = InputField.ContentType.Standard;
            portField.GetComponent<LayoutElement>().preferredWidth = 260;
            portField.textComponent.fontSize = 15;
            MakeButton(row0, "再接続", OnReconnect);
            MakeText(panel, "ポート名を空にすると自動で探す", 13, FontStyle.Normal, 18);

            MakeText(panel, "LED", 20, FontStyle.Bold, 28);
            var row1 = MakeRow(panel, 44);
            MakeButton(row1, "点灯", () => { rx.LedOn(gunId); AddLog("LED 点灯"); });
            MakeButton(row1, "消灯", () => { rx.LedOff(gunId); AddLog("LED 消灯"); });
            MakeButton(row1, "1 回光らせる", () => { rx.LedPulse(pulseOnMs, pulseOffMs, gunId); AddLog("LED 1 回光らせる"); });

            var row2 = MakeRow(panel, 44);
            blinkField = MakeInput(row2, "2");
            MakeText(row2, "回/秒", 17, FontStyle.Normal, 44).GetComponent<LayoutElement>().preferredWidth = 60;
            MakeButton(row2, "点滅", OnBlink);

            var row3 = MakeRow(panel, 32);
            var toggle = MakeToggle(row3, "トリガーを押したら LED を 1 回光らせる", pulseOnTrigger);
            toggle.onValueChanged.AddListener(b => pulseOnTrigger = b);

            var rowLog = MakeRow(panel, 34);
            MakeText(rowLog, "ログ（新しい順）", 20, FontStyle.Bold, 34);
            MakeButton(rowLog, "ログをコピー", CopyLog);
            logText = MakeText(panel, "", 15, FontStyle.Normal, 230);
            logText.alignment = TextAnchor.UpperLeft;

            // 押したときの通知（画面の上の中央）
            var toast = MakeRect("Toast", canvasGo.transform, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0.5f, 1));
            toast.sizeDelta = new Vector2(520, 70);
            toast.anchoredPosition = new Vector2(-230, -20);
            toastBg = toast.gameObject.AddComponent<Image>();
            toastText = MakeText(toast, "", 30, FontStyle.Bold, 70);
            var tr = toastText.rectTransform;
            tr.anchorMin = Vector2.zero; tr.anchorMax = Vector2.one; tr.offsetMin = tr.offsetMax = Vector2.zero;
            toastText.alignment = TextAnchor.MiddleCenter;
            toast.gameObject.SetActive(false);
        }

        RectTransform MakeRect(string name, Transform parent, Vector2 aMin, Vector2 aMax, Vector2 pivot)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var r = (RectTransform)go.transform;
            r.anchorMin = aMin; r.anchorMax = aMax; r.pivot = pivot;
            return r;
        }

        Text MakeText(Transform parent, string s, int size, FontStyle style, float height)
        {
            var go = new GameObject("Text", typeof(RectTransform), typeof(Text), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            var t = go.GetComponent<Text>();
            t.font = font; t.fontSize = size; t.fontStyle = style; t.text = s;
            t.color = Color.white;
            t.alignment = TextAnchor.MiddleLeft;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            go.GetComponent<LayoutElement>().preferredHeight = height;
            return t;
        }

        Transform MakeRow(Transform parent, float height)
        {
            var go = new GameObject("Row", typeof(RectTransform), typeof(HorizontalLayoutGroup), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            var h = go.GetComponent<HorizontalLayoutGroup>();
            h.spacing = 8;
            h.childControlWidth = h.childControlHeight = true;
            h.childForceExpandWidth = true;
            go.GetComponent<LayoutElement>().preferredHeight = height;
            return go.transform;
        }

        void MakeButton(Transform parent, string label, UnityEngine.Events.UnityAction onClick)
        {
            var go = new GameObject("Button", typeof(RectTransform), typeof(Image), typeof(Button), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            go.GetComponent<Image>().color = new Color(0.3f, 0.32f, 0.38f);
            go.GetComponent<Button>().onClick.AddListener(onClick);
            var t = MakeText(go.transform, label, 17, FontStyle.Bold, 0);
            t.alignment = TextAnchor.MiddleCenter;
            var r = t.rectTransform;
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = r.offsetMax = Vector2.zero;
        }

        InputField MakeInput(Transform parent, string initial)
        {
            var go = new GameObject("InputField", typeof(RectTransform), typeof(Image), typeof(InputField), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            go.GetComponent<Image>().color = Color.white;
            go.GetComponent<LayoutElement>().preferredWidth = 90;
            var t = MakeText(go.transform, "", 20, FontStyle.Normal, 0);
            t.color = Color.black;
            t.alignment = TextAnchor.MiddleCenter;
            var r = t.rectTransform;
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = new Vector2(6, 2); r.offsetMax = new Vector2(-6, -2);
            t.supportRichText = false;
            var f = go.GetComponent<InputField>();
            f.textComponent = t;
            f.contentType = InputField.ContentType.DecimalNumber;
            f.text = initial;
            return f;
        }

        Toggle MakeToggle(Transform parent, string label, bool on)
        {
            var go = new GameObject("Toggle", typeof(RectTransform), typeof(Toggle), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            var box = MakeRect("Box", go.transform, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(0, 0.5f));
            box.sizeDelta = new Vector2(24, 24);
            var bg = box.gameObject.AddComponent<Image>();
            bg.color = Color.white;
            var check = MakeRect("Check", box, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f));
            check.offsetMin = new Vector2(4, 4); check.offsetMax = new Vector2(-4, -4);
            var ck = check.gameObject.AddComponent<Image>();
            ck.color = new Color(0.2f, 0.7f, 0.3f);
            var t = MakeText(go.transform, label, 16, FontStyle.Normal, 0);
            var r = t.rectTransform;
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = new Vector2(32, 0); r.offsetMax = Vector2.zero;
            var tg = go.GetComponent<Toggle>();
            tg.targetGraphic = bg;
            tg.graphic = ck;
            tg.isOn = on;
            return tg;
        }
    }
}

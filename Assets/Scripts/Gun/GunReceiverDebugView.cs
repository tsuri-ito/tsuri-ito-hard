using UnityEngine;

namespace GunController
{
    /// <summary>
    /// GunReceiver の動作確認用。受信状態を画面左上に表示し、トリガーで背景色を変える。
    /// 使い方: 空の GameObject に GunReceiver と一緒に付けて Play。
    /// LED のテスト: 1 = 点灯、2 = 消灯、3 = 点滅（0.2 秒点灯 / 0.3 秒消灯）、4 = 速い点滅（0.05 / 0.05）。
    /// target に Cube などを入れると、届いたクォータニオンで回転する（向きの補正は 8A-2 で行う）。
    /// </summary>
    [RequireComponent(typeof(GunReceiver))]
    public class GunReceiverDebugView : MonoBehaviour
    {
        public int gunId = 0;
        public Transform target;
        public Color idleColor = new Color(0.15f, 0.15f, 0.18f);
        public Color triggerColor = new Color(0.9f, 0.3f, 0.2f);

        GunReceiver rx;
        Camera cam;
        float flash;
        int shots;
        GUIStyle style;

        void Awake()
        {
            rx = GetComponent<GunReceiver>();
            cam = Camera.main;
            if (cam != null) cam.clearFlags = CameraClearFlags.SolidColor;
        }

        void Update()
        {
            if (rx.TriggerDown(gunId)) { flash = 1f; shots++; }

            var keys = UnityEngine.InputSystem.Keyboard.current;
            if (keys != null)
            {
                if (keys.digit1Key.wasPressedThisFrame) rx.LedOn(gunId);
                if (keys.digit2Key.wasPressedThisFrame) rx.LedOff(gunId);
                if (keys.digit3Key.wasPressedThisFrame) rx.LedBlink(200, 300, gunId);
                if (keys.digit4Key.wasPressedThisFrame) rx.LedBlink(50, 50, gunId);
            }
            flash = Mathf.MoveTowards(flash, 0f, Time.deltaTime * 4f);

            if (cam != null)
            {
                bool held = rx.HasGun(gunId) && rx.GetGun(gunId).Trigger;
                cam.backgroundColor = Color.Lerp(idleColor, triggerColor, held ? 1f : flash);
            }
            if (target != null && rx.HasGun(gunId))
            {
                var g = rx.GetGun(gunId);
                Quaternion q = rx.ToUnity(g.RawQuat);
                // キャリブレーションボタン（または R キー）を押した瞬間の向きを「正面」にする
                bool calibNow = g.Calib;
                var kb = UnityEngine.InputSystem.Keyboard.current;
                if ((calibNow && !calibPrev) || (kb != null && kb.rKey.wasPressedThisFrame) || !hasReference)
                {
                    reference = Quaternion.Inverse(q);
                    hasReference = true;
                }
                calibPrev = calibNow;
                target.rotation = reference * q;
            }
        }

        bool calibPrev, hasReference;
        Quaternion reference = Quaternion.identity;

        void OnGUI()
        {
            style ??= new GUIStyle(GUI.skin.label) { fontSize = 20, normal = { textColor = Color.white } };
            var g = rx.GetGun(gunId);
            string text =
                $"{rx.Status}\n" +
                $"packets/s: {rx.PacketsPerSecond}   total: {rx.TotalPackets}\n" +
                $"lost: {rx.LostPackets}   checksum errors: {rx.ChecksumErrors}\n" +
                (rx.HasGun(gunId)
                    ? $"gun {gunId}: seq {g.Seq}  trigger {(g.Trigger ? "ON" : "-")}  calib {(g.Calib ? "ON" : "-")}  IMU {(g.ImuOk ? "OK" : "NG (GY-521 no response)")}  LED {g.LedMode}  shots {shots}\n" +
                      $"quat (w,x,y,z): {g.RawQuat.w:F3}, {g.RawQuat.x:F3}, {g.RawQuat.y:F3}, {g.RawQuat.z:F3}"
                    : $"gun {gunId}: no data") +
                "\nLED test: 1 = on, 2 = off, 3 = blink 200/300 ms, 4 = fast blink 50/50 ms";
            GUI.Label(new Rect(16, 16, 1000, 240), text, style);
        }
    }
}

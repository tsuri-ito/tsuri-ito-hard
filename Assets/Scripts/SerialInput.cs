using System;
using System.IO;
using System.IO.Ports;
using System.Threading;
using UnityEngine;

/// <summary>
/// Arduino から "ax,ay,az,pitch,roll,yaw,btn" 形式の行を受け取り、傾きとボタンを公開する。
/// 受信は別スレッドで行うのでゲームが止まらない。
/// 必要設定: Project Settings > Player > Api Compatibility Level = .NET Framework
/// </summary>
public class SerialInput : MonoBehaviour
{
    [Tooltip("空欄なら /dev/cu.usbmodem* を自動で探す")]
    public string portName = "";
    public int baudRate = 115200;

    /// <summary>傾き（-1〜1 程度。1 = 1g）</summary>
    public Vector2 Tilt { get; private set; }
    /// <summary>Z軸（平らに置くと約 1）</summary>
    public float TiltZ { get; private set; }
    /// <summary>角度（度）。x = pitch（上下）, y = roll（ひねり）, z = yaw（左右）</summary>
    public Vector3 Angles { get; private set; }
    /// <summary>ボタンを押している間 true</summary>
    public bool ButtonHeld { get; private set; }
    /// <summary>ボタンを押した瞬間のフレームだけ true</summary>
    public bool ButtonDown { get; private set; }
    public bool IsConnected => port != null && port.IsOpen;
    public string Status { get; private set; } = "Not connected";

    SerialPort port;
    Thread thread;
    volatile bool running;
    readonly object lockObj = new object();
    float rawX, rawY, rawZ, rawPitch, rawRoll, rawYaw;
    bool rawBtn;
    int pressCount;      // スレッド側で数えた「押した回数」
    int consumedPress;

    void Start()
    {
        string name = string.IsNullOrEmpty(portName) ? FindPort() : portName;
        if (name == null) { Status = "Arduino not found (keyboard mode)"; return; }
        try
        {
            port = new SerialPort(name, baudRate) { ReadTimeout = 500, NewLine = "\n", DtrEnable = true };
            port.Open();
            running = true;
            thread = new Thread(ReadLoop) { IsBackground = true };
            thread.Start();
            Status = "Connected: " + name;
        }
        catch (Exception e)
        {
            Status = "Open failed: " + e.Message;
            Debug.LogWarning(Status);
        }
    }

    static string FindPort()
    {
        try
        {
            var files = Directory.GetFiles("/dev", "cu.usbmodem*");
            if (files.Length > 0) return files[0];
            files = Directory.GetFiles("/dev", "cu.usbserial*");
            if (files.Length > 0) return files[0];
        }
        catch { }
        var names = SerialPort.GetPortNames();   // Windows 用
        return names.Length > 0 ? names[names.Length - 1] : null;
    }

    void ReadLoop()
    {
        while (running)
        {
            try
            {
                string line = port.ReadLine().Trim();
                var p = line.Split(',');
                if (p.Length != 7) continue;          // "ERROR:..." などは無視
                var v = new int[7];
                bool ok = true;
                for (int i = 0; i < 7; i++) ok &= int.TryParse(p[i], out v[i]);
                if (!ok) continue;
                int x = v[0], y = v[1], z = v[2], b = v[6];
                lock (lockObj)
                {
                    rawX = x / 100f;
                    rawY = y / 100f;
                    rawZ = z / 100f;
                    rawPitch = v[3] / 10f;
                    rawRoll = v[4] / 10f;
                    rawYaw = v[5] / 10f;
                    bool now = b == 1;
                    if (now && !rawBtn) pressCount++;
                    rawBtn = now;
                }
            }
            catch (TimeoutException) { }
            catch (Exception) { if (!running) break; }
        }
    }

    void Update()
    {
        lock (lockObj)
        {
            Tilt = new Vector2(rawX, rawY);
            TiltZ = rawZ;
            Angles = new Vector3(rawPitch, rawRoll, rawYaw);
            ButtonHeld = rawBtn;
            ButtonDown = pressCount != consumedPress;
            consumedPress = pressCount;
        }
    }

    void OnDestroy()
    {
        running = false;
        try { thread?.Join(1000); } catch { }
        try { if (port != null && port.IsOpen) port.Close(); } catch { }
    }
}

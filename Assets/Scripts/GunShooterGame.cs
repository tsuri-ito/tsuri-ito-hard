using System.Collections;
using System.Collections.Generic;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// 銃型コントローラー（XIAO の銃 + SuperMini のドングル）で的を撃つゲーム（1人称視点）。
/// 銃を左右・上下に向けて照準、トリガーで発射、キャリブレーションボタン（または R）で「今の向き = 正面」。
/// シーン内の GunReceiver を自動で見つけて使う（同じ GameObject でなくてよい）。ステージ・銃・的は自動で作る。
/// 銃がつながっていないときはマウス＋左クリック（または Space）で遊べる。
/// </summary>
public class GunShooterGame : MonoBehaviour
{
    [Header("コントローラー")]
    public int gunId = 0;
    [Tooltip("センサーから見た銃口の向き（Unity 座標に変換後）。試作銃は GY-521 が横向きなので +X（右）。\n" +
             "ひねると視点が上下する → 銃口の軸が違う。(1,0,0) / (-1,0,0) / (0,0,1) を試す")]
    public Vector3 barrelAxis = Vector3.right;
    [Tooltip("照準の向きが合わないときに切り替える")]
    public bool invertYaw = true;     // 試作銃の確定値（docs/procedure.md 5.4、2026-11-26）
    public bool invertPitch = false;
    public bool invertRoll = false;   // 試作銃の確定値（docs/procedure.md 5.4、2026-11-26）

    [Header("操作")]
    [Tooltip("1 = 銃の角度そのまま。1.5 なら少し振るだけで大きく動く")]
    public float sensitivity = 1.5f;
    [Tooltip("照準の滑らかさ（大きいほど機敏、小さいほどブレにくい）。試作銃では 15 で確認済み")]
    public float smoothing = 15f;
    [Tooltip("この角度（度）より小さい手ブレは照準を動かさない")]
    public float deadzone = 0.3f;
    [Tooltip("ひねり（roll）を画面にも反映する")]
    public bool rollCamera = false;
    [Tooltip("トリガーをこの秒数長押しすると正面をリセット（キャリブレーションボタンが無いとき用）")]
    public float recenterHoldTime = 1f;

    [Header("ゲーム")]
    public float timeLimit = 60f;
    public int maxTargets = 4;
    public float bulletSpeed = 80f;

    GunController.GunReceiver rx;
    bool calibPrev;
    bool Connected => rx != null && !rx.IsFake && rx.HasGun(gunId);
    Camera cam;
    Transform gun, muzzle;
    readonly List<Transform> targets = new List<Transform>();

    bool centered;
    float connectTime;
    Vector3 smoothAim;         // x = pitch, y = yaw, z = roll（度）
    Vector2 mouseAim;
    float holdTimer;
    bool recenteredThisHold;

    int score, shots;
    float timeLeft;
    bool playing;
    float recoil;
    string message = "";
    float messageTimer;

    // ------------------------------------------------------------ setup
    void Start()
    {
        rx = GetComponent<GunController.GunReceiver>();
        if (rx == null) rx = FindAnyObjectByType<GunController.GunReceiver>();
        if (rx == null) rx = gameObject.AddComponent<GunController.GunReceiver>();   // 無ければ自動で追加（ポートは自動検出）

        cam = Camera.main;
        if (cam == null) cam = new GameObject("Main Camera").AddComponent<Camera>();
        cam.orthographic = false;
        cam.fieldOfView = 60;
        cam.transform.SetPositionAndRotation(new Vector3(0, 1.6f, 0), Quaternion.identity);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.55f, 0.75f, 0.95f);

        BuildStage();
        BuildGun();
        StartGame();
    }

    Material Mat(Color c)
    {
        var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
        var m = new Material(shader) { color = c };
        return m;
    }

    GameObject Make(PrimitiveType type, string name, Vector3 pos, Vector3 scale, Color color, Transform parent = null, bool keepCollider = false)
    {
        var go = GameObject.CreatePrimitive(type);
        go.name = name;
        if (!keepCollider) Destroy(go.GetComponent<Collider>());
        go.transform.SetParent(parent, false);
        go.transform.localPosition = pos;
        go.transform.localScale = scale;
        go.GetComponent<Renderer>().material = Mat(color);
        return go;
    }

    void BuildStage()
    {
        if (FindAnyObjectByType<Light>() == null)
        {
            var l = new GameObject("Sun").AddComponent<Light>();
            l.type = LightType.Directional;
            l.transform.rotation = Quaternion.Euler(50, -30, 0);
        }
        Make(PrimitiveType.Plane, "Ground", Vector3.zero, new Vector3(10, 1, 10), new Color(0.35f, 0.6f, 0.3f));
        // 方向が分かるように周りに柱を並べる
        for (int i = 0; i < 16; i++)
        {
            float a = i * Mathf.PI * 2 / 16;
            var p = new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a)) * 35f;
            Make(PrimitiveType.Cube, "Pillar", p + Vector3.up * 3, new Vector3(1.5f, 6, 1.5f),
                 i == 0 ? new Color(1f, 0.85f, 0.2f) : new Color(0.75f, 0.72f, 0.68f));   // 正面だけ黄色
        }
    }

    void BuildGun()
    {
        gun = new GameObject("Gun").transform;
        gun.SetParent(cam.transform, false);
        gun.localPosition = new Vector3(0.28f, -0.25f, 0.6f);
        var dark = new Color(0.15f, 0.15f, 0.18f);
        Make(PrimitiveType.Cube, "Body", new Vector3(0, 0, 0), new Vector3(0.08f, 0.1f, 0.3f), dark, gun);
        Make(PrimitiveType.Cube, "Barrel", new Vector3(0, 0.02f, 0.25f), new Vector3(0.04f, 0.04f, 0.25f), new Color(0.3f, 0.3f, 0.35f), gun);
        var grip = Make(PrimitiveType.Cube, "Grip", new Vector3(0, -0.1f, -0.08f), new Vector3(0.06f, 0.16f, 0.07f), new Color(0.4f, 0.25f, 0.15f), gun);
        grip.transform.localRotation = Quaternion.Euler(-15, 0, 0);
        muzzle = new GameObject("Muzzle").transform;
        muzzle.SetParent(gun, false);
        muzzle.localPosition = new Vector3(0, 0.02f, 0.4f);
    }

    // ------------------------------------------------------------ game flow
    void StartGame()
    {
        foreach (var t in targets) if (t) Destroy(t.gameObject);
        targets.Clear();
        score = 0; shots = 0;
        timeLeft = timeLimit;
        playing = true;
        for (int i = 0; i < maxTargets; i++) SpawnTarget();
    }

    void SpawnTarget()
    {
        // 正面から左右 ±60°、上下 -5〜25° の範囲に出す
        float yaw = Random.Range(-60f, 60f);
        float pitch = Random.Range(-5f, 25f);
        float dist = Random.Range(12f, 22f);
        var dir = Quaternion.Euler(-pitch, yaw, 0) * Vector3.forward;
        var pos = cam.transform.position + dir * dist;

        var root = new GameObject("Target").transform;
        root.position = pos;
        root.LookAt(cam.transform.position);
        // 的（円盤3枚、+Z がカメラ側）。一番外側だけ当たり判定を持つ
        var outer = Make(PrimitiveType.Cylinder, "Ring1", Vector3.zero, new Vector3(1.6f, 0.05f, 1.6f), Color.white, root, true);
        Make(PrimitiveType.Cylinder, "Ring2", new Vector3(0, 0, 0.03f), new Vector3(1.1f, 0.05f, 1.1f), new Color(0.9f, 0.15f, 0.15f), root);
        Make(PrimitiveType.Cylinder, "Ring3", new Vector3(0, 0, 0.06f), new Vector3(0.5f, 0.05f, 0.5f), Color.white, root);
        foreach (Transform c in root) c.localRotation = Quaternion.Euler(90, 0, 0);
        outer.GetComponent<Collider>().isTrigger = false;
        root.gameObject.AddComponent<TargetMover>().Init(Random.value < 0.5f ? 0 : Random.Range(1.5f, 4f));
        targets.Add(root);
    }

    // ------------------------------------------------------------ update
    void Update()
    {
        UpdateAim();
        HandleButtons();

        if (playing)
        {
            timeLeft -= Time.deltaTime;
            if (timeLeft <= 0) { timeLeft = 0; playing = false; }
        }
        recoil = Mathf.MoveTowards(recoil, 0, Time.deltaTime * 8);
        if (messageTimer > 0) messageTimer -= Time.deltaTime;
    }

    /// <summary>銃の向き（Unity の回転）。センサー → Unity の軸の組み合わせは GunReceiver.ToUnity で決める</summary>
    Quaternion SensorRot() => rx.ToUnity(rx.GetGun(gunId).RawQuat);   // 軸の設定は GunReceiver の Inspector

    Vector3 SensorAim()   // 戻り値: x = pitch, y = yaw, z = roll（度、正面からの差）
    {
        // 起動直後はヨーが流れる（DMP の自動補正）ので、少し待ってから自動で正面を決める
        if (!centered && Time.time - connectTime > 3f) Recenter();

        // 照準は「銃口の向き（ワールド座標のベクトル）」だけから決める。
        //  - オイラー角に分解すると、ひねり（roll）が上下（pitch）に混ざる
        //  - DMP のヨーの基準（0°）は電源を入れたときの銃の向きで毎回変わるので、
        //    ヨーは「正面リセット時の銃口の向き」からの差で測る。上下は重力基準なのでそのまま使える
        var (pitchNow, yawNow, rollNow) = BarrelAngles(SensorRot());
        float pitch = pitchNow - centerPitch;                        // 上向きが +
        float yaw = Mathf.DeltaAngle(centerYaw, yawNow);             // 右向きが +
        float roll = Mathf.DeltaAngle(centerRoll, rollNow);          // 画面の銃を傾ける表示用のみ

        if (invertPitch) pitch = -pitch;
        if (invertYaw) yaw = -yaw;
        if (invertRoll) roll = -roll;
        return new Vector3(pitch * sensitivity, yaw * sensitivity, roll);
    }

    /// <summary>センサーの姿勢から、銃口の 上下角・水平方位・ひねり（度、ワールド基準）を求める</summary>
    (float pitch, float yaw, float roll) BarrelAngles(Quaternion q)
    {
        Vector3 axis = barrelAxis.sqrMagnitude > 0 ? barrelAxis.normalized : Vector3.right;
        Vector3 d = q * axis;                                        // 銃口の向き
        float pitch = Mathf.Asin(Mathf.Clamp(d.y, -1f, 1f)) * Mathf.Rad2Deg;
        float yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        // ひねり：銃の上方向（銃口に垂直な軸）が、真上からどれだけ回っているか
        Vector3 bodyUp = Mathf.Abs(Vector3.Dot(axis, Vector3.up)) < 0.9f ? Vector3.up : Vector3.forward;
        Vector3 u = Vector3.ProjectOnPlane(q * bodyUp, d);
        Vector3 worldUp = Vector3.ProjectOnPlane(Vector3.up, d);
        float roll = (u.sqrMagnitude > 1e-6f && worldUp.sqrMagnitude > 1e-6f) ? Vector3.SignedAngle(worldUp, u, d) : 0f;
        return (pitch, yaw, roll);
    }

    float centerPitch, centerYaw, centerRoll;

    void Recenter()
    {
        if (Connected)
        {
            var (p, y, r) = BarrelAngles(SensorRot());
            centerPitch = 0f;        // 上下は重力基準なので、水平 = 0° のまま（正面の高さは常に水平）
            centerYaw = y;           // 左右だけ「今向いている方向 = 正面」
            centerRoll = r;
        }
        else mouseAim = Vector2.zero;
        centered = true;
        smoothAim = Vector3.zero;
        Flash("CENTER RESET");
    }

    void UpdateAim()
    {
        Vector3 target;
        if (Connected)
        {
            if (connectTime == 0) connectTime = Time.time;
            target = SensorAim();
        }
        else
        {
            target = MouseAim();
        }
        target.x = Mathf.Clamp(target.x, -40, 70);
        if ((target - smoothAim).magnitude < deadzone) target = smoothAim;   // 細かい手ブレを無視

        smoothAim = Vector3.Lerp(smoothAim, target, 1 - Mathf.Exp(-smoothing * Time.deltaTime));
        float camRoll = rollCamera ? -smoothAim.z : 0;
        cam.transform.rotation = Quaternion.Euler(-smoothAim.x, smoothAim.y, camRoll);
        gun.localRotation = Quaternion.Euler(-recoil * 15, 0, rollCamera ? 0 : -smoothAim.z);
        gun.localPosition = new Vector3(0.28f, -0.25f, 0.6f - recoil * 0.08f);
    }

    Vector3 MouseAim()
    {
#if ENABLE_INPUT_SYSTEM
        if (Mouse.current != null) mouseAim += Mouse.current.delta.ReadValue() * 0.1f;
#endif
        return new Vector3(mouseAim.y, mouseAim.x, 0);
    }

    void HandleButtons()
    {
        bool fire = rx.TriggerDown(gunId);
        bool held = Connected && rx.GetGun(gunId).Trigger;
        bool calib = Connected && rx.GetGun(gunId).Calib;
        if (calib && !calibPrev) Recenter();               // キャリブレーションボタン = 正面リセット
        calibPrev = calib;
#if ENABLE_INPUT_SYSTEM
        if (Keyboard.current != null)
        {
            if (Keyboard.current.spaceKey.wasPressedThisFrame) fire = true;
            if (Keyboard.current.rKey.wasPressedThisFrame) Recenter();
        }
        if (Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame) fire = true;
#endif
        // 長押しで正面リセット
        if (held)
        {
            holdTimer += Time.deltaTime;
            if (holdTimer > recenterHoldTime && !recenteredThisHold) { Recenter(); recenteredThisHold = true; }
        }
        else { holdTimer = 0; recenteredThisHold = false; }

        if (!fire) return;
        if (!playing) { StartGame(); return; }
        Shoot();
    }

    // ------------------------------------------------------------ shooting
    void Shoot()
    {
        shots++;
        recoil = 1;
        var ray = new Ray(cam.transform.position, cam.transform.forward);
        Transform hitTarget = null;
        Vector3 end = ray.origin + ray.direction * 60;
        float bullseyeDist = 99;
        if (Physics.Raycast(ray, out var hit, 100))
        {
            end = hit.point;
            var t = hit.collider.transform.parent;
            if (t != null && targets.Contains(t))
            {
                hitTarget = t;
                bullseyeDist = Vector3.Distance(hit.point, t.position);
            }
        }
        StartCoroutine(BulletRoutine(muzzle.position, end, hitTarget, bullseyeDist));
    }

    IEnumerator BulletRoutine(Vector3 from, Vector3 to, Transform hitTarget, float bullseyeDist)
    {
        var b = Make(PrimitiveType.Sphere, "Bullet", from, Vector3.one * 0.08f, new Color(1f, 0.9f, 0.2f)).transform;
        float dist = Vector3.Distance(from, to);
        float t = 0;
        while (t < 1)
        {
            t += Time.deltaTime * bulletSpeed / Mathf.Max(dist, 0.01f);
            b.position = Vector3.Lerp(from, to, t);
            yield return null;
        }
        Destroy(b.gameObject);

        if (hitTarget != null && targets.Contains(hitTarget) && playing)
        {
            int pts = bullseyeDist < 0.25f ? 3 : bullseyeDist < 0.55f ? 2 : 1;   // 中心ほど高得点
            score += pts;
            Flash(pts == 3 ? "BULLSEYE! +3" : "+" + pts);
            StartCoroutine(PopAndRespawn(hitTarget));
        }
    }

    IEnumerator PopAndRespawn(Transform t)
    {
        targets.Remove(t);
        float s = 1;
        while (s > 0)
        {
            s -= Time.deltaTime * 6;
            t.localScale = Vector3.one * Mathf.Max(s, 0);
            yield return null;
        }
        Destroy(t.gameObject);
        yield return new WaitForSeconds(0.3f);
        if (playing) SpawnTarget();
    }

    void Flash(string msg) { message = msg; messageTimer = 1f; }

    // ------------------------------------------------------------ UI
    void OnGUI()
    {
        var s = new GUIStyle(GUI.skin.label) { fontSize = 24, fontStyle = FontStyle.Bold };
        s.normal.textColor = Color.white;

        // 照準
        float cx = Screen.width / 2f, cy = Screen.height / 2f;
        var tex = Texture2D.whiteTexture;
        GUI.color = Color.red;
        GUI.DrawTexture(new Rect(cx - 12, cy - 1, 9, 2), tex);
        GUI.DrawTexture(new Rect(cx + 3, cy - 1, 9, 2), tex);
        GUI.DrawTexture(new Rect(cx - 1, cy - 12, 2, 9), tex);
        GUI.DrawTexture(new Rect(cx - 1, cy + 3, 2, 9), tex);
        GUI.color = Color.white;

        GUI.Label(new Rect(20, 10, 400, 34), $"SCORE {score}", s);
        GUI.Label(new Rect(20, 42, 400, 34), $"TIME  {Mathf.CeilToInt(timeLeft)}", s);
        var small = new GUIStyle(s) { fontSize = 14, fontStyle = FontStyle.Normal };
        GUI.Label(new Rect(20, 80, 900, 22), $"{rx.Status}   packets/s {rx.PacketsPerSecond}   aim pitch {smoothAim.x:F0}  yaw {smoothAim.y:F0}", small);
        GUI.Label(new Rect(20, 100, 900, 22), "Trigger: fire  |  Calib button / R / hold trigger: recenter (point at the yellow pillar)", small);

        var big = new GUIStyle(s) { fontSize = 40, alignment = TextAnchor.MiddleCenter };
        if (messageTimer > 0) GUI.Label(new Rect(0, cy - 120, Screen.width, 50), message, big);
        if (Connected && !centered)
            GUI.Label(new Rect(0, cy + 60, Screen.width, 50), "Hold the gun still...", big);
        if (!playing)
        {
            GUI.Label(new Rect(0, cy - 60, Screen.width, 140),
                $"TIME UP!\nSCORE {score}   SHOTS {shots}\nPress button to restart", big);
        }
    }
}

/// <summary>的を左右にゆっくり往復させる（speed 0 なら止まったまま）</summary>
public class TargetMover : MonoBehaviour
{
    float speed, phase;
    Vector3 basePos;

    public void Init(float speed)
    {
        this.speed = speed;
        basePos = transform.position;
        phase = Random.value * 10;
    }

    void Update()
    {
        if (speed <= 0) return;
        transform.position = basePos + transform.right * Mathf.Sin(Time.time * speed * 0.5f + phase) * 3f;
    }
}

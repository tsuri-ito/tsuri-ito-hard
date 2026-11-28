using System.Collections.Generic;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// 傾きで左右移動、ボタンで弾を撃つシンプルなシューティング。
/// 空の GameObject にこのスクリプトを付けるだけで、プレイヤー・敵・カメラを自動で作る。
/// Arduino が無いときはキーボード（←→ / Space）でも遊べる。
/// </summary>
[RequireComponent(typeof(SerialInput))]
public class TiltShooterGame : MonoBehaviour
{
    [Header("操作")]
    public float moveSpeed = 12f;
    [Tooltip("この傾き(g)未満は無視（手ぶれ対策）")]
    public float deadZone = 0.08f;
    [Tooltip("向きが逆なら ON")]
    public bool invertX = false;
    [Tooltip("左右に使う軸。前後に傾けて動くなら ON にして Y 軸を使う")]
    public bool useYAxis = false;

    [Header("ゲーム")]
    public float bulletSpeed = 15f;
    public float enemySpeed = 2.5f;
    public float spawnInterval = 1.0f;

    const float HalfWidth = 8f, Top = 6f, Bottom = -5f;

    SerialInput input;
    Transform player;
    readonly List<Transform> bullets = new List<Transform>();
    readonly List<Transform> enemies = new List<Transform>();
    float spawnTimer;
    int score;
    bool gameOver;

    void Start()
    {
        input = GetComponent<SerialInput>();

        var cam = Camera.main;
        if (cam == null) cam = new GameObject("Main Camera").AddComponent<Camera>();
        cam.orthographic = true;
        cam.orthographicSize = 6.5f;
        cam.transform.SetPositionAndRotation(new Vector3(0, 0, -10), Quaternion.identity);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.05f, 0.05f, 0.12f);

        player = MakeBlock("Player", new Vector3(0, Bottom, 0), new Vector3(1.2f, 0.5f, 1), Color.cyan);
    }

    Transform MakeBlock(string name, Vector3 pos, Vector3 scale, Color color)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        Destroy(go.GetComponent<Collider>());   // 当たり判定は距離で自前計算
        go.transform.position = pos;
        go.transform.localScale = scale;
        var r = go.GetComponent<Renderer>();
        r.material = new Material(Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color"));
        r.material.color = color;
        return go.transform;
    }

    void Update()
    {
        if (gameOver)
        {
            if (FirePressed()) Restart();
            return;
        }

        // --- 移動 ---
        float h = GetHorizontal();
        var p = player.position;
        p.x = Mathf.Clamp(p.x + h * moveSpeed * Time.deltaTime, -HalfWidth, HalfWidth);
        player.position = p;

        // --- 発射 ---
        if (FirePressed())
            bullets.Add(MakeBlock("Bullet", player.position + Vector3.up * 0.5f, new Vector3(0.2f, 0.5f, 1), Color.yellow));

        // --- 敵の出現 ---
        spawnTimer -= Time.deltaTime;
        if (spawnTimer <= 0)
        {
            spawnTimer = Mathf.Max(0.3f, spawnInterval - score * 0.02f);   // だんだん速く
            enemies.Add(MakeBlock("Enemy", new Vector3(Random.Range(-HalfWidth, HalfWidth), Top, 0), Vector3.one * 0.9f, new Color(1f, 0.3f, 0.3f)));
        }

        // --- 弾の移動 ---
        for (int i = bullets.Count - 1; i >= 0; i--)
        {
            bullets[i].position += Vector3.up * bulletSpeed * Time.deltaTime;
            if (bullets[i].position.y > Top + 1) Remove(bullets, i);
        }

        // --- 敵の移動と当たり判定 ---
        for (int i = enemies.Count - 1; i >= 0; i--)
        {
            var e = enemies[i];
            e.position += Vector3.down * enemySpeed * Time.deltaTime;

            bool hit = false;
            for (int j = bullets.Count - 1; j >= 0; j--)
            {
                if (Vector2.Distance(e.position, bullets[j].position) < 0.7f)
                {
                    Remove(bullets, j);
                    hit = true;
                    break;
                }
            }
            if (hit) { Remove(enemies, i); score++; continue; }

            if (e.position.y < Bottom - 0.5f || Vector2.Distance(e.position, player.position) < 0.8f)
            {
                gameOver = true;
                return;
            }
        }
    }

    float GetHorizontal()
    {
        float h = 0;
        if (input.IsConnected)
        {
            h = useYAxis ? input.Tilt.y : input.Tilt.x;
            if (invertX) h = -h;
            if (Mathf.Abs(h) < deadZone) h = 0;
            h = Mathf.Clamp(h * 2f, -1f, 1f);   // 30度くらい傾けると最高速
        }
#if ENABLE_INPUT_SYSTEM
        var kb = Keyboard.current;
        if (kb != null)
        {
            if (kb.leftArrowKey.isPressed || kb.aKey.isPressed) h = -1;
            if (kb.rightArrowKey.isPressed || kb.dKey.isPressed) h = 1;
        }
#endif
        return h;
    }

    bool FirePressed()
    {
        bool fire = input.ButtonDown;
#if ENABLE_INPUT_SYSTEM
        if (Keyboard.current != null && Keyboard.current.spaceKey.wasPressedThisFrame) fire = true;
#endif
        return fire;
    }

    void Remove(List<Transform> list, int i)
    {
        Destroy(list[i].gameObject);
        list.RemoveAt(i);
    }

    void Restart()
    {
        foreach (var b in bullets) Destroy(b.gameObject);
        foreach (var e in enemies) Destroy(e.gameObject);
        bullets.Clear();
        enemies.Clear();
        score = 0;
        spawnTimer = 1f;
        player.position = new Vector3(0, Bottom, 0);
        gameOver = false;
    }

    void OnGUI()
    {
        var style = new GUIStyle(GUI.skin.label) { fontSize = 24 };
        style.normal.textColor = Color.white;
        GUI.Label(new Rect(20, 10, 600, 40), "SCORE: " + score, style);
        GUI.Label(new Rect(20, 45, 900, 30), input.Status + "  Tilt: " + input.Tilt.ToString("F2"), new GUIStyle(style) { fontSize = 16 });
        if (gameOver)
        {
            var big = new GUIStyle(style) { fontSize = 48, alignment = TextAnchor.MiddleCenter };
            GUI.Label(new Rect(0, Screen.height / 2 - 60, Screen.width, 120), "GAME OVER\nボタンでリスタート", big);
        }
    }
}

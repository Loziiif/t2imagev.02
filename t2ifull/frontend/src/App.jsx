import { useEffect, useRef, useState } from "react";
import AdminPanel from "./pages/AdminPanel";
import Login from "./pages/Login";
import Profile from "./pages/Profile";
import Register from "./pages/Register";
import "./style.css";

const API_URL = "http://127.0.0.1:8000/api/generate/";

const PROMPT_EXAMPLES = [
  "Цаст уулын оройд зогсож буй чоно, маш бодит",
  "Сарны гэрэлд улаан үстэй охин, аниме хэв маяг",
  "Ууланд байрлах ирээдүйн байшин, өндөр деталтай концепт арт",
  "Инди рок хамтлагийн тоглолтын постер, хүчтэй драматик өнгө аястай",
];

const SIZES = [
  { label: "512 x 512 (Хурдан)", width: 512, height: 512 },
  { label: "768 x 768", width: 768, height: 768 },
  { label: "768 x 1024", width: 768, height: 1024 },
];

const STORAGE_KEYS = {
  history: "generation-history",
  user: "user",
  knownUsers: "known-users",
};

const MAX_HISTORY_ITEMS = 15;
const MAX_KNOWN_USERS = 40;
const ACCOUNT_STATUSES = new Set(["active", "suspended", "archived"]);
const LOCAL_ROLE_OVERRIDES = new Set([
  "",
  "user",
  "staff",
  "admin",
  "superuser",
]);

const ADMIN_ROLE_NAMES = new Set([
  "admin",
  "administrator",
  "owner",
  "superadmin",
  "superuser",
]);

const ROLE_LABELS = {
  admin: "Админ",
  administrator: "Админ",
  owner: "Эзэмшигч",
  superadmin: "Супер админ",
  superuser: "Супер админ",
  staff: "Ажилтан",
  user: "Хэрэглэгч",
  guest: "Зочин",
};

const SIZE_LABELS = {
  "512 x 512 (Fast)": "512 x 512 (Хурдан)",
  "512 x 512 (Хурдан)": "512 x 512 (Хурдан)",
  "768 x 768": "768 x 768",
  "768 x 1024": "768 x 1024",
};

const readStoredJson = (key, fallback) => {
  try {
    const savedValue = localStorage.getItem(key);
    return savedValue ? JSON.parse(savedValue) : fallback;
  } catch {
    return fallback;
  }
};

const translateRoleLabel = (role) => {
  if (typeof role !== "string") return "Хэрэглэгч";
  const normalizedRole = role.trim().toLowerCase();
  return ROLE_LABELS[normalizedRole] || role;
};

const translateSizeLabel = (label) => SIZE_LABELS[label] || label;

const sanitizeAccountStatus = (status) =>
  ACCOUNT_STATUSES.has(status) ? status : "active";

const sanitizeRoleOverride = (roleOverride) =>
  LOCAL_ROLE_OVERRIDES.has(roleOverride) ? roleOverride : "";

const getUserCacheKey = (user) => {
  if (!user || typeof user !== "object") return "";
  if (user.id !== undefined && user.id !== null && user.id !== "") {
    return `id:${user.id}`;
  }
  if (typeof user.email === "string" && user.email.trim()) {
    return `email:${user.email.trim().toLowerCase()}`;
  }
  if (typeof user.username === "string" && user.username.trim()) {
    return `username:${user.username.trim().toLowerCase()}`;
  }
  return "";
};

const findSizeOption = (label) =>
  SIZES.find(
    (item) => translateSizeLabel(item.label) === translateSizeLabel(label)
  ) || SIZES[0];

const sanitizeHistory = (items) => {
  if (!Array.isArray(items)) return [];

  return items
    .map((item, index) => ({
      id: item?.id ?? `${Date.now()}-${index}`,
      prompt: typeof item?.prompt === "string" ? item.prompt : "",
      size: typeof item?.size === "string" ? item.size : SIZES[0].label,
      steps: Number(item?.steps) || 12,
      count: Number(item?.count) || 1,
      cfgScale: Number(item?.cfgScale) || 7,
      negativePrompt:
        typeof item?.negativePrompt === "string"
          ? item.negativePrompt
          : "бүдгэрсэн, чанар муу, хэлбэр алдагдсан, буруу анатоми, усан тэмдэг, текст",
      actor:
        item?.actor && typeof item.actor === "object"
          ? {
              id: item.actor.id ?? null,
              username:
                typeof item.actor.username === "string" ? item.actor.username : "",
              email: typeof item.actor.email === "string" ? item.actor.email : "",
              role: typeof item.actor.role === "string" ? item.actor.role : "",
            }
          : null,
      createdAt:
        typeof item?.createdAt === "string" ? item.createdAt : new Date().toLocaleString(),
    }))
    .filter((item) => item.prompt.trim())
    .slice(0, MAX_HISTORY_ITEMS);
};

const sanitizeKnownUsers = (items) => {
  if (!Array.isArray(items)) return [];

  return items
    .map((item) => {
      const cacheKey = getUserCacheKey(item);
      if (!cacheKey) return null;

      return {
        cacheKey,
        id: item?.id ?? null,
        username: typeof item?.username === "string" ? item.username : "",
        email: typeof item?.email === "string" ? item.email : "",
        role: typeof item?.role === "string" ? item.role : "",
        is_admin: Boolean(item?.is_admin),
        is_staff: Boolean(item?.is_staff),
        is_superuser: Boolean(item?.is_superuser),
        status: sanitizeAccountStatus(item?.status),
        roleOverride: sanitizeRoleOverride(item?.roleOverride),
        note: typeof item?.note === "string" ? item.note : "",
        source:
          typeof item?.source === "string" && item.source ? item.source : "login",
        firstSeenAt:
          typeof item?.firstSeenAt === "string" && item.firstSeenAt
            ? item.firstSeenAt
            : "Тодорхойгүй",
        lastSeenAt:
          typeof item?.lastSeenAt === "string" && item.lastSeenAt
            ? item.lastSeenAt
            : "Тодорхойгүй",
        firstSeenTimestamp: Number(item?.firstSeenTimestamp) || 0,
        lastSeenTimestamp: Number(item?.lastSeenTimestamp) || 0,
        updatedAt:
          typeof item?.updatedAt === "string" && item.updatedAt
            ? item.updatedAt
            : "Тодорхойгүй",
        updatedTimestamp: Number(item?.updatedTimestamp) || 0,
      };
    })
    .filter(Boolean)
    .sort((left, right) => right.lastSeenTimestamp - left.lastSeenTimestamp)
    .slice(0, MAX_KNOWN_USERS);
};

const applyRoleOverrideToUser = (user, roleOverride) => {
  if (!user || !roleOverride) return user;

  const nextUser = { ...user, role: roleOverride };

  if (roleOverride === "user") {
    nextUser.is_admin = false;
    nextUser.is_staff = false;
    nextUser.is_superuser = false;
    return nextUser;
  }

  if (roleOverride === "staff") {
    nextUser.is_admin = false;
    nextUser.is_staff = true;
    nextUser.is_superuser = false;
    return nextUser;
  }

  if (roleOverride === "admin") {
    nextUser.is_admin = true;
    nextUser.is_staff = true;
    nextUser.is_superuser = false;
    return nextUser;
  }

  if (roleOverride === "superuser") {
    nextUser.is_admin = true;
    nextUser.is_staff = true;
    nextUser.is_superuser = true;
  }

  return nextUser;
};

const applyLocalUserControl = (user, knownUsers) => {
  if (!user) return null;

  const cacheKey = getUserCacheKey(user);
  if (!cacheKey) return user;

  const knownUser = sanitizeKnownUsers(knownUsers).find(
    (item) => item.cacheKey === cacheKey
  );

  if (!knownUser) return user;

  const roleControlledUser = applyRoleOverrideToUser(
    { ...user },
    knownUser.roleOverride
  );

  return {
    ...roleControlledUser,
    accountStatus: knownUser.status,
    adminNote: knownUser.note,
  };
};

const mergeKnownUser = (items, user, options = {}) => {
  const cacheKey = getUserCacheKey(user);

  if (!cacheKey) {
    return sanitizeKnownUsers(items);
  }

  const { source = "login" } = options;
  const now = Date.now();
  const nowLabel = new Date(now).toLocaleString();
  const existingItems = sanitizeKnownUsers(items);
  const existingUser = existingItems.find((item) => item.cacheKey === cacheKey);

  const mergedUser = {
    cacheKey,
    id: user?.id ?? existingUser?.id ?? null,
    username:
      (typeof user?.username === "string" && user.username.trim()) ||
      existingUser?.username ||
      "",
    email:
      (typeof user?.email === "string" && user.email.trim()) ||
      existingUser?.email ||
      "",
    role:
      (typeof user?.role === "string" && user.role.trim()) ||
      existingUser?.role ||
      "",
    is_admin: user?.is_admin ?? existingUser?.is_admin ?? false,
    is_staff: user?.is_staff ?? existingUser?.is_staff ?? false,
    is_superuser: user?.is_superuser ?? existingUser?.is_superuser ?? false,
    status: existingUser?.status || "active",
    roleOverride: existingUser?.roleOverride || "",
    note: existingUser?.note || "",
    source: existingUser?.source || source,
    firstSeenAt: existingUser?.firstSeenAt || nowLabel,
    lastSeenAt: nowLabel,
    firstSeenTimestamp: existingUser?.firstSeenTimestamp || now,
    lastSeenTimestamp: now,
    updatedAt: existingUser?.updatedAt || nowLabel,
    updatedTimestamp: existingUser?.updatedTimestamp || now,
  };

  return sanitizeKnownUsers([
    mergedUser,
    ...existingItems.filter((item) => item.cacheKey !== cacheKey),
  ]);
};

const updateKnownUserEntry = (items, cacheKey, updates) => {
  const now = Date.now();
  const nowLabel = new Date(now).toLocaleString();

  return sanitizeKnownUsers(
    items.map((item) => {
      if (item.cacheKey !== cacheKey) return item;

      return {
        ...item,
        status:
          updates?.status !== undefined
            ? sanitizeAccountStatus(updates.status)
            : item.status,
        roleOverride:
          updates?.roleOverride !== undefined
            ? sanitizeRoleOverride(updates.roleOverride)
            : item.roleOverride,
        note:
          updates?.note !== undefined && typeof updates.note === "string"
            ? updates.note
            : item.note,
        updatedAt: nowLabel,
        updatedTimestamp: now,
      };
    })
  );
};

const isAdminUser = (user) => {
  if (!user) return false;

  const role = typeof user.role === "string" ? user.role.toLowerCase() : "";
  const username =
    typeof user.username === "string" ? user.username.toLowerCase() : "";
  const email = typeof user.email === "string" ? user.email.toLowerCase() : "";

  return Boolean(
    user.is_admin ||
      user.is_staff ||
      user.is_superuser ||
      ADMIN_ROLE_NAMES.has(role) ||
      username === "admin" ||
      email.startsWith("admin@")
  );
};

const getUserRoleLabel = (user) => {
  if (!user) return "Зочин";
  if (typeof user.role === "string" && user.role.trim()) {
    return translateRoleLabel(user.role);
  }
  if (user.is_superuser) return "Супер админ";
  if (user.is_admin) return "Админ";
  if (user.is_staff) return "Ажилтан";
  return "Хэрэглэгч";
};

export default function App() {
  const [authPage, setAuthPage] = useState(null);
  const [currentView, setCurrentView] = useState("studio");
  const [user, setUser] = useState(() => readStoredJson(STORAGE_KEYS.user, null));
  const [knownUsers, setKnownUsers] = useState(() =>
    sanitizeKnownUsers(readStoredJson(STORAGE_KEYS.knownUsers, []))
  );
  const [prompt, setPrompt] = useState("");
  const [negativePrompt, setNegativePrompt] = useState(
    "бүдгэрсэн, чанар муу, хэлбэр алдагдсан, буруу анатоми, усан тэмдэг, текст"
  );
  const [images, setImages] = useState([]);
  const [history, setHistory] = useState(() =>
    sanitizeHistory(readStoredJson(STORAGE_KEYS.history, []))
  );
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [size, setSize] = useState(SIZES[0]);
  const [steps, setSteps] = useState(12);
  const [count, setCount] = useState(1);
  const [cfgScale, setCfgScale] = useState(7);

  const controllerRef = useRef(null);
  const isAdmin = isAdminUser(user);
  const isProfileView = currentView === "profile" && Boolean(user);
  const userRoleLabel = getUserRoleLabel(user);
  const userDisplayName = user?.username || user?.email || "Зочин";
  const userAvatarLetter = userDisplayName.trim().charAt(0).toUpperCase();

  useEffect(() => {
    let timer;

    if (loading) {
      setProgress(5);
      timer = setInterval(() => {
        setProgress((prev) => {
          if (prev >= 92) return prev;
          return prev + Math.floor(Math.random() * 8) + 3;
        });
      }, 700);
    } else {
      setProgress(0);
    }

    return () => clearInterval(timer);
  }, [loading]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.history, JSON.stringify(history));
    } catch (storageError) {
      console.error("History storage failed:", storageError);
    }
  }, [history]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.knownUsers, JSON.stringify(knownUsers));
    } catch (storageError) {
      console.error("Known user storage failed:", storageError);
    }
  }, [knownUsers]);

  useEffect(() => {
    if (!user) return;
    setKnownUsers((prev) => mergeKnownUser(prev, user));
  }, [user]);

  useEffect(() => {
    if (!user) return;

    const controlledUser = applyLocalUserControl(user, knownUsers);
    if (JSON.stringify(controlledUser) === JSON.stringify(user)) return;

    localStorage.setItem(STORAGE_KEYS.user, JSON.stringify(controlledUser));
    setUser(controlledUser);
  }, [knownUsers, user]);

  useEffect(() => {
    if (currentView === "admin" && !isAdmin) {
      setCurrentView("studio");
      return;
    }

    if (currentView === "profile" && !user) {
      setCurrentView("studio");
    }
  }, [currentView, isAdmin, user]);

  const logout = () => {
    localStorage.removeItem(STORAGE_KEYS.user);
    setUser(null);
    setCurrentView("studio");
  };

  if (authPage === "login") {
    return (
      <Login
        goHome={() => setAuthPage(null)}
        goRegister={() => setAuthPage("register")}
        onLogin={(loggedUser) => {
          const nextKnownUsers = mergeKnownUser(knownUsers, loggedUser, {
            source: "login",
          });
          const controlledUser = applyLocalUserControl(
            loggedUser,
            nextKnownUsers
          );

          setKnownUsers(nextKnownUsers);

          if (controlledUser?.accountStatus === "suspended") {
            alert("Энэ бүртгэл түр хаагдсан байна.");
            return;
          }

          if (controlledUser?.accountStatus === "archived") {
            alert("Энэ бүртгэл архивлагдсан тул нэвтрэх боломжгүй.");
            return;
          }

          localStorage.setItem(STORAGE_KEYS.user, JSON.stringify(controlledUser));
          setUser(controlledUser);
          setAuthPage(null);
        }}
      />
    );
  }

  if (authPage === "register") {
    return (
      <Register
        goHome={() => setAuthPage(null)}
        goLogin={() => setAuthPage("login")}
        onRegisterAccount={(registeredUser) =>
          setKnownUsers((prev) =>
            mergeKnownUser(prev, registeredUser, { source: "register" })
          )
        }
      />
    );
  }

  const setFastMode = () => {
    setSize(SIZES[0]);
    setCount(1);
    setSteps(12);
    setCfgScale(7);
  };

  const setQualityMode = () => {
    setSize(SIZES[1]);
    setCount(1);
    setSteps(24);
    setCfgScale(7.5);
  };

  const handleGenerate = async () => {
    if (user?.accountStatus === "suspended") {
      setError("Таны бүртгэл түр хаагдсан тул зураг үүсгэх боломжгүй.");
      return;
    }

    if (user?.accountStatus === "archived") {
      setError("Таны бүртгэл архивлагдсан тул зураг үүсгэх боломжгүй.");
      return;
    }

    if (!prompt.trim()) {
      setError("Промптоо оруулна уу.");
      return;
    }

    if (controllerRef.current) controllerRef.current.abort();

    const controller = new AbortController();
    controllerRef.current = controller;

    setLoading(true);
    setError("");
    setImages([]);

    try {
      const requestBody = {
        prompt,
        negative_prompt: negativePrompt,
        width: size.width,
        height: size.height,
        steps,
        count,
        cfg_scale: cfgScale,
        ...(user?.id ? { user_id: user.id } : {}),
      };

      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
        body: JSON.stringify(requestBody),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.details || data.error || "Алдаа гарлаа.");
        return;
      }

      const generatedImages = (data.images || []).map((img) =>
        img.startsWith("data:image") ? img : `data:image/png;base64,${img}`
      );

      setProgress(100);
      setImages(generatedImages);

      setHistory((prev) => [
        {
          id: Date.now(),
          prompt,
          size: size.label,
          steps,
          count,
          cfgScale,
          negativePrompt,
          actor: user
            ? {
                id: user.id ?? null,
                username: user.username || "",
                email: user.email || "",
                role:
                  user.role ||
                  (user.is_superuser
                    ? "superuser"
                    : user.is_admin
                      ? "admin"
                      : user.is_staff
                        ? "staff"
                        : "user"),
              }
            : {
                id: null,
                username: "",
                email: "",
                role: "guest",
              },
          createdAt: new Date().toLocaleString(),
        },
        ...prev.slice(0, MAX_HISTORY_ITEMS - 1),
      ]);
    } catch (err) {
      if (err.name === "AbortError") {
        setError("Үүсгэх ажиллагааг цуцаллаа.");
      } else {
        setError("Сервертэй холбогдож чадсангүй.");
      }
    } finally {
      setTimeout(() => setLoading(false), 400);
    }
  };

  const cancelGenerate = () => {
    if (controllerRef.current) controllerRef.current.abort();
  };

  const downloadImage = (img, index) => {
    const anchor = document.createElement("a");
    anchor.href = img;
    anchor.download = `generated-${index + 1}.png`;
    anchor.click();
  };

  const loadHistory = (item) => {
    setCurrentView("studio");
    setPrompt(item.prompt);
    setNegativePrompt(item.negativePrompt);
    setSize(findSizeOption(item.size));
    setSteps(item.steps);
    setCount(item.count);
    setCfgScale(item.cfgScale);
    setImages([]);
    setError("");
  };

  const renderStudio = () => (
    <div className="layout">
      <aside className="sidebar left-sidebar">
        <div className="card-header">
          <h2>Түүх</h2>
          <button className="danger-btn" onClick={() => setHistory([])}>
            Цэвэрлэх
          </button>
        </div>

        {history.length === 0 ? (
          <div className="empty-mini">Одоогоор түүх алга.</div>
        ) : (
          <div className="history-list">
            {history.map((item) => (
              <button
                key={item.id}
                className="history-item"
                onClick={() => loadHistory(item)}
              >
                <span className="history-prompt">{item.prompt}</span>
                <span className="history-meta">
                  {translateSizeLabel(item.size)} | {item.count} зураг | {item.steps} алхам
                </span>
                <span className="history-date">{item.createdAt}</span>
              </button>
            ))}
          </div>
        )}
      </aside>

      <main className="main">
        <section className="card">
          <div className="card-header">
            <h2>Зураг үүсгэх</h2>
          </div>

          <div className="mode-row">
            <button className="mode-btn" onClick={setFastMode}>
              Хурдан горим
            </button>
            <button className="mode-btn" onClick={setQualityMode}>
              Чанартай горим
            </button>
          </div>

          <label className="label">Промпт</label>
          <textarea
            className="textarea"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Жишээ: нар жаргах үед уулын орой дээр зогсож буй чоно, маш бодит"
          />

          <div className="examples">
            {PROMPT_EXAMPLES.map((example, index) => (
              <button
                key={index}
                className="example-btn"
                onClick={() => setPrompt(example)}
              >
                Жишээ {index + 1}
              </button>
            ))}
          </div>

          <label className="label">Сөрөг промпт</label>
          <textarea
            className="textarea textarea-small"
            value={negativePrompt}
            onChange={(e) => setNegativePrompt(e.target.value)}
          />

          <div className="actions">
            <button
              className="primary-btn"
              onClick={handleGenerate}
              disabled={loading}
            >
              {loading ? "Үүсгэж байна..." : "Зураг үүсгэх"}
            </button>

            <button
              className="secondary-btn"
              onClick={cancelGenerate}
              disabled={!loading}
            >
              Цуцлах
            </button>
          </div>

          {error && <div className="error">{error}</div>}
        </section>

        <section className="card result-card">
          <div className="card-header">
            <h2>Үр дүн</h2>
          </div>

          {loading ? (
            <div className="generating-box">
              <div className="magic-loader">
                <span></span>
                <span></span>
                <span></span>
              </div>

              <h3>Таны зургуудыг үүсгэж байна...</h3>
              <p>AI таны промптыг боловсруулж, зургийг бэлдэж байна.</p>

              <div className="progress-wrap">
                <div
                  className="progress-bar"
                  style={{ width: `${progress}%` }}
                ></div>
              </div>

              <div className="progress-text">{progress}%</div>

              <div className="image-grid">
                {Array.from({ length: count }).map((_, index) => (
                  <div className="skeleton-card" key={index}>
                    <div className="skeleton-image">
                      <div className="sparkle">*</div>
                    </div>
                    <div className="skeleton-line"></div>
                  </div>
                ))}
              </div>
            </div>
          ) : images.length > 0 ? (
            <div className="image-grid">
              {images.map((img, index) => (
                <div className="image-card" key={index}>
                  <img src={img} alt="Үүсгэсэн зураг" loading="lazy" />
                  <div className="image-footer">
                    <span>Зураг {index + 1}</span>
                    <button onClick={() => downloadImage(img, index)}>
                      Татах
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-icon">*</div>
              <h3>Одоогоор зураг алга</h3>
              <p>Промпт бичээд "Зураг үүсгэх" товчийг дарна уу.</p>
            </div>
          )}
        </section>
      </main>

      <aside className="sidebar right-sidebar">
        <div className="card-header">
          <h2>Тохиргоо</h2>
        </div>

        <label className="label">Хэмжээ</label>
        <select
          className="select"
          value={size.label}
          onChange={(e) =>
            setSize(SIZES.find((item) => item.label === e.target.value))
          }
        >
          {SIZES.map((item) => (
            <option key={item.label} value={item.label}>
              {item.label}
            </option>
          ))}
        </select>

        <label className="label">Тоо</label>
        <select
          className="select"
          value={count}
          onChange={(e) => setCount(Number(e.target.value))}
        >
          <option value={1}>1 зураг</option>
          <option value={2}>2 зураг</option>
          <option value={3}>3 зураг</option>
          <option value={4}>4 зураг</option>
        </select>

        <label className="label">Алхам</label>
        <select
          className="select"
          value={steps}
          onChange={(e) => setSteps(Number(e.target.value))}
        >
          <option value={8}>8 Маш хурдан</option>
          <option value={12}>12 Хурдан</option>
          <option value={20}>20 Сайн</option>
          <option value={24}>24 Чанартай</option>
        </select>

        <label className="label">CFG хэмжээ</label>
        <select
          className="select"
          value={cfgScale}
          onChange={(e) => setCfgScale(Number(e.target.value))}
        >
          <option value={6}>6</option>
          <option value={7}>7</option>
          <option value={7.5}>7.5</option>
          <option value={8}>8</option>
        </select>

        <div className="tip-box">Хурдан тохиргоо: 512x512, 1 зураг, 12 алхам</div>
      </aside>
    </div>
  );

  const headerBadge =
    currentView === "admin"
      ? "Админы самбар"
      : isProfileView
        ? "Миний профайл"
        : "AI Зургийн Студи";

  const headerTitle =
    currentView === "admin"
      ? "Студийн админ самбар"
      : isProfileView
        ? "Хэрэглэгчийн профайл"
        : "Хурдан зураг үүсгэгч";

  const headerSubtitle =
    currentView === "admin"
      ? "Сүүлийн идэвх, эрхийн мэдээлэл, одоогийн үүсгэх тохиргоог эндээс хянаарай."
      : isProfileView
        ? "Өөрийн бүртгэлийн мэдээлэл, энэ төхөөрөмж дээрх идэвх, студийн одоогийн тохиргоогоо нэг дороос хараарай."
        : user
          ? "Өөрийн бүртгэлээр нэвтэрч зураг үүсгэж, үргэлжлүүлэн ашиглаарай."
          : "Зочиноороо шууд зураг үүсгэх эсвэл баруун дээд хэсгээс нэвтэрч орно уу.";

  return (
    <div className="page">
      <div className="glow glow-one"></div>
      <div className="glow glow-two"></div>

      <div className="container">
        <header className="topbar">
          <div className="topbar-copy">
            <div className="badge">{headerBadge}</div>
            <h1 className="title">{headerTitle}</h1>
            <p className="subtitle">{headerSubtitle}</p>
          </div>

          {user ? (
            <div className="topbar-actions">
              {isAdmin && (
                <button
                  className={`auth-btn ${
                    currentView === "admin"
                      ? "auth-btn-primary"
                      : "auth-btn-secondary"
                  }`}
                  onClick={() =>
                    setCurrentView((prev) =>
                      prev === "admin" ? "studio" : "admin"
                    )
                  }
                >
                  {currentView === "admin"
                    ? "Студи руу буцах"
                    : "Админ самбар"}
                </button>
              )}

              <button
                type="button"
                className={`topbar-user ${isProfileView ? "topbar-user-active" : ""}`}
                onClick={() =>
                  setCurrentView((prev) =>
                    prev === "profile" ? "studio" : "profile"
                  )
                }
              >
                <div className="topbar-user-avatar" aria-hidden="true">
                  {userAvatarLetter}
                </div>
                <div className="topbar-user-info">
                  <span className="topbar-user-label">{userRoleLabel}</span>
                  <strong>{userDisplayName}</strong>
                </div>
                <span className="topbar-user-hint">
                  {isProfileView ? "Студи" : "Профайл"}
                </span>
              </button>

              <button className="auth-btn auth-btn-secondary" onClick={logout}>
                Гарах
              </button>
            </div>
          ) : (
            <div className="topbar-actions">
              <button
                className="auth-btn auth-btn-secondary"
                onClick={() => setAuthPage("login")}
              >
                Нэвтрэх
              </button>
              <button
                className="auth-btn auth-btn-primary"
                onClick={() => setAuthPage("register")}
              >
                Бүртгүүлэх
              </button>
            </div>
          )}
        </header>

        {currentView === "admin" && isAdmin ? (
          <AdminPanel
            user={user}
            history={history}
            knownUsers={knownUsers}
            currentUserKey={getUserCacheKey(user)}
            apiUrl={API_URL}
            settings={{
              size: translateSizeLabel(size.label),
              steps,
              count,
              cfgScale,
              negativePrompt,
            }}
            onClearHistory={() => setHistory([])}
            onUpdateUser={(cacheKey, updates) =>
              setKnownUsers((prev) => updateKnownUserEntry(prev, cacheKey, updates))
            }
            onForgetUser={(cacheKey) =>
              setKnownUsers((prev) =>
                prev.filter((knownUser) => knownUser.cacheKey !== cacheKey)
              )
            }
            onBackToStudio={() => setCurrentView("studio")}
          />
        ) : isProfileView ? (
          <Profile
            user={user}
            history={history}
            settings={{
              size: translateSizeLabel(size.label),
              steps,
              count,
              cfgScale,
              negativePrompt,
            }}
            roleLabel={userRoleLabel}
            displayName={userDisplayName}
            avatarLetter={userAvatarLetter}
            isAdmin={isAdmin}
            onBackToStudio={() => setCurrentView("studio")}
            onOpenAdmin={isAdmin ? () => setCurrentView("admin") : undefined}
          />
        ) : (
          renderStudio()
        )}
      </div>
    </div>
  );
}

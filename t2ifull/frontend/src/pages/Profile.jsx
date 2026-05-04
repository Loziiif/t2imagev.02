const SIZE_LABELS = {
  "512 x 512 (Fast)": "512 x 512 (Хурдан)",
  "512 x 512 (Хурдан)": "512 x 512 (Хурдан)",
  "768 x 768": "768 x 768",
  "768 x 1024": "768 x 1024",
};

const translateSizeLabel = (label) => SIZE_LABELS[label] || label;

const getLastActivity = (history) =>
  history[0] ? history[0].createdAt : "Идэвх алга";

const getTotalImages = (history) =>
  history.reduce((sum, item) => sum + (Number(item.count) || 0), 0);

const getAverageSteps = (history) =>
  history.length > 0
    ? Math.round(
        history.reduce((sum, item) => sum + (Number(item.steps) || 0), 0) /
          history.length
      )
    : 0;

const getPreferredSize = (history, fallbackSize) => {
  if (history.length === 0) return fallbackSize;

  const sizeCounts = history.reduce((counts, item) => {
    const key = translateSizeLabel(item.size);
    counts[key] = (counts[key] || 0) + 1;
    return counts;
  }, {});

  const [topSize] =
    Object.entries(sizeCounts).sort((left, right) => right[1] - left[1])[0] ||
    [];

  return topSize || fallbackSize;
};

const getAccessState = (user, isAdmin) => {
  if (isAdmin && user?.is_superuser) return "Супер админы эрхтэй";
  if (isAdmin && user?.is_admin) return "Админ эрхтэй";
  if (user?.is_staff) return "Ажилтны эрхтэй";
  return "Энгийн хэрэглэгч";
};

const getJoinedAt = (user) =>
  user?.date_joined || user?.created_at || user?.createdAt || "Байхгүй";

export default function Profile({
  user,
  history,
  settings,
  roleLabel,
  displayName,
  avatarLetter,
  isAdmin,
  onBackToStudio,
  onOpenAdmin,
}) {
  const recentHistory = history.slice(0, 6);
  const totalImages = getTotalImages(history);
  const averageSteps = getAverageSteps(history);
  const preferredSize = getPreferredSize(history, settings.size);
  const lastActivity = getLastActivity(history);

  const summaryCards = [
    { label: "Түүхийн бичлэг", value: history.length },
    { label: "Үүсгэсэн зураг", value: totalImages },
    { label: "Их ашигласан хэмжээ", value: preferredSize },
    { label: "Сүүлийн идэвх", value: lastActivity },
  ];

  return (
    <div className="profile-shell">
      <section className="card profile-hero">
        <div className="profile-hero-main">
          <div className="profile-avatar" aria-hidden="true">
            {avatarLetter}
          </div>

          <div className="profile-copy">
            <div className="badge">Миний профайл</div>
            <h2 className="admin-title">{displayName}</h2>
            <p className="admin-subtitle">
              Эндээс өөрийн бүртгэлийн мэдээлэл, энэ төхөөрөмж дээрх сүүлийн
              идэвх, студийн одоогийн тохиргоогоо нэг дороос харах боломжтой.
            </p>

            <div className="admin-chip-row">
              <span className="admin-chip">Эрх: {roleLabel}</span>
              <span className="admin-chip">
                Имэйл: {user?.email || "Байхгүй"}
              </span>
              <span className="admin-chip">
                Одоогийн тохиргоо: {settings.size}
              </span>
            </div>
          </div>
        </div>

        <div className="admin-hero-actions">
          <button className="primary-btn admin-action-btn" onClick={onBackToStudio}>
            Студи руу буцах
          </button>
          {isAdmin && onOpenAdmin && (
            <button
              className="secondary-btn admin-action-btn"
              onClick={onOpenAdmin}
            >
              Админ самбар
            </button>
          )}
        </div>
      </section>

      <section className="admin-summary-grid">
        {summaryCards.map((card) => (
          <div className="admin-stat-card" key={card.label}>
            <span className="admin-stat-label">{card.label}</span>
            <strong className="admin-stat-value">{card.value}</strong>
          </div>
        ))}
      </section>

      <div className="admin-grid">
        <div className="admin-stack">
          <section className="card">
            <div className="card-header">
              <h2>Бүртгэлийн мэдээлэл</h2>
            </div>

            <div className="admin-list">
              <div className="admin-row">
                <span className="admin-row-label">Хэрэглэгчийн нэр</span>
                <span className="admin-row-value">
                  {user?.username || "Байхгүй"}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Дэлгэцийн нэр</span>
                <span className="admin-row-value">{displayName}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Имэйл</span>
                <span className="admin-row-value">
                  {user?.email || "Байхгүй"}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Хэрэглэгчийн ID</span>
                <span className="admin-row-value">{user?.id ?? "Байхгүй"}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Эрхийн төлөв</span>
                <span className="admin-row-value">
                  {getAccessState(user, isAdmin)}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Бүртгэгдсэн огноо</span>
                <span className="admin-row-value">{getJoinedAt(user)}</span>
              </div>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Сүүлийн идэвх</h2>
            </div>

            {recentHistory.length === 0 ? (
              <div className="admin-empty">
                Одоогоор энэ хөтөч дээр хадгалсан үүсгэлтийн түүх алга. Студи
                хэсэг рүү орж анхны зургаа үүсгээд буцаад эндээс хараарай.
              </div>
            ) : (
              <div className="admin-history-list">
                {recentHistory.map((item) => (
                  <article className="admin-history-item" key={item.id}>
                    <div className="admin-history-header">
                      <strong className="admin-history-title">
                        {item.prompt}
                      </strong>
                      <span className="admin-history-date">
                        {item.createdAt}
                      </span>
                    </div>
                    <div className="admin-history-meta">
                      {translateSizeLabel(item.size)} | {item.count} зураг |{" "}
                      {item.steps} алхам
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </div>

        <div className="admin-stack">
          <section className="card">
            <div className="card-header">
              <h2>Одоогийн студийн тохиргоо</h2>
            </div>

            <div className="admin-list">
              <div className="admin-row">
                <span className="admin-row-label">Зургийн хэмжээ</span>
                <span className="admin-row-value">{settings.size}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Зургийн тоо</span>
                <span className="admin-row-value">{settings.count}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Алхам</span>
                <span className="admin-row-value">{settings.steps}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">CFG хэмжээ</span>
                <span className="admin-row-value">{settings.cfgScale}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Дундаж алхам</span>
                <span className="admin-row-value">
                  {history.length > 0 ? averageSteps : "Байхгүй"}
                </span>
              </div>
            </div>

            <div className="admin-note">
              <strong>Сөрөг промпт</strong>
              <p>{settings.negativePrompt}</p>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Профайлын тэмдэглэл</h2>
            </div>

            <div className="admin-note">
              <strong>Түүхийн харагдац</strong>
              <p>
                Энд харагдаж буй идэвх нь энэ хөтөч дээр локал байдлаар
                хадгалагдсан мэдээлэл юм. Өөр төхөөрөмж эсвэл өөр хөтөч дээр
                тусдаа түүхтэй харагдаж болно.
              </p>
            </div>

            <div className="admin-note">
              <strong>Хурдан буцах</strong>
              <p>
                Дээд баруун талын дугуй profile товчийг дарж профайл болон
                студийн хооронд хурдан шилжих боломжтой.
              </p>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

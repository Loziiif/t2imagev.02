import { useEffect, useMemo, useState } from "react";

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

const ACCOUNT_STATUS_LABELS = {
  active: "Идэвхтэй",
  suspended: "Түр хаасан",
  archived: "Архивласан",
};

const SOURCE_LABELS = {
  login: "Нэвтрэлтээр орсон",
  register: "Бүртгэлээс орсон",
};

const SIZE_LABELS = {
  "512 x 512 (Fast)": "512 x 512 (Хурдан)",
  "512 x 512 (Хурдан)": "512 x 512 (Хурдан)",
  "768 x 768": "768 x 768",
  "768 x 1024": "768 x 1024",
};

const translateRoleLabel = (role) => {
  if (typeof role !== "string") return "Хэрэглэгч";
  const normalizedRole = role.trim().toLowerCase();
  return ROLE_LABELS[normalizedRole] || role;
};

const translateSizeLabel = (label) => SIZE_LABELS[label] || label;
const translateAccountStatus = (status) =>
  ACCOUNT_STATUS_LABELS[status] || ACCOUNT_STATUS_LABELS.active;
const translateSourceLabel = (source) =>
  SOURCE_LABELS[source] || "Локал бүртгэл";

const getLastActivity = (history) =>
  history[0] ? history[0].createdAt : "Идэвх алга";

const getUserDisplayName = (user) =>
  user?.username || user?.email || "Тодорхойгүй";

const getUserAvatarLetter = (user) =>
  getUserDisplayName(user).trim().charAt(0).toUpperCase() || "?";

const isAdminEntry = (user) => {
  if (!user) return false;

  const role = typeof user.role === "string" ? user.role.toLowerCase() : "";

  return Boolean(
    user.is_admin || user.is_superuser || ADMIN_ROLE_NAMES.has(role)
  );
};

const getUserRoleLabel = (user) => {
  if (!user) return "Хэрэглэгч";
  if (typeof user.role === "string" && user.role.trim()) {
    return translateRoleLabel(user.role);
  }
  if (user.is_superuser) return "Супер админ";
  if (user.is_admin) return "Админ";
  if (user.is_staff) return "Ажилтан";
  return "Хэрэглэгч";
};

const getAccessFlags = (user) => {
  if (!user) return "Зөвхөн зочин";

  const flags = [];

  if (user.is_admin) flags.push("Админ эрх");
  if (user.is_staff) flags.push("Ажилтны эрх");
  if (user.is_superuser) flags.push("Супер админы эрх");
  if (typeof user.role === "string" && user.role.trim()) {
    flags.push(translateRoleLabel(user.role));
  }

  return flags.length > 0 ? flags.join(", ") : "Энгийн хэрэглэгч";
};

const getHistoryActorLabel = (item) => {
  if (!item?.actor) return "Тодорхойгүй";

  if (item.actor.role === "guest") {
    return "Зочин";
  }

  return item.actor.username || item.actor.email || "Тодорхойгүй";
};

export default function AdminPanel({
  user,
  history,
  knownUsers = [],
  currentUserKey = "",
  apiUrl,
  settings,
  onClearHistory,
  onUpdateUser,
  onForgetUser,
  onBackToStudio,
}) {
  const [userQuery, setUserQuery] = useState("");
  const [userFilter, setUserFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selectedUserKey, setSelectedUserKey] = useState(currentUserKey || "");
  const [draftStatus, setDraftStatus] = useState("active");
  const [draftRoleOverride, setDraftRoleOverride] = useState("");
  const [draftNote, setDraftNote] = useState("");

  const totalImages = history.reduce(
    (sum, item) =>
      sum + (Array.isArray(item.images) ? item.images.length : item.count || 0),
    0
  );

  const averageSteps =
    history.length > 0
      ? Math.round(
          history.reduce((sum, item) => sum + (Number(item.steps) || 0), 0) /
            history.length
        )
      : 0;

  const adminCount = knownUsers.filter(isAdminEntry).length;
  const staffCount = knownUsers.filter((item) => item.is_staff).length;
  const activeCount = knownUsers.filter((item) => item.status === "active").length;
  const suspendedCount = knownUsers.filter(
    (item) => item.status === "suspended"
  ).length;

  const filteredUsers = useMemo(() => {
    const normalizedQuery = userQuery.trim().toLowerCase();

    return knownUsers.filter((knownUser) => {
      const roleLabel = getUserRoleLabel(knownUser).toLowerCase();
      const searchText = [
        knownUser.username,
        knownUser.email,
        knownUser.role,
        roleLabel,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      const matchesQuery =
        !normalizedQuery || searchText.includes(normalizedQuery);

      const matchesFilter =
        userFilter === "all" ||
        (userFilter === "admin" && isAdminEntry(knownUser)) ||
        (userFilter === "staff" && knownUser.is_staff) ||
        (userFilter === "user" &&
          !isAdminEntry(knownUser) &&
          !knownUser.is_staff);

      const matchesStatus =
        statusFilter === "all" || knownUser.status === statusFilter;

      return matchesQuery && matchesFilter && matchesStatus;
    });
  }, [knownUsers, statusFilter, userFilter, userQuery]);

  useEffect(() => {
    if (filteredUsers.length === 0) {
      setSelectedUserKey("");
      return;
    }

    const hasSelectedUser = filteredUsers.some(
      (knownUser) => knownUser.cacheKey === selectedUserKey
    );

    if (!hasSelectedUser) {
      setSelectedUserKey(filteredUsers[0].cacheKey);
    }
  }, [filteredUsers, selectedUserKey]);

  const selectedUser =
    filteredUsers.find((knownUser) => knownUser.cacheKey === selectedUserKey) ||
    null;

  useEffect(() => {
    if (!selectedUser) {
      setDraftStatus("active");
      setDraftRoleOverride("");
      setDraftNote("");
      return;
    }

    setDraftStatus(selectedUser.status || "active");
    setDraftRoleOverride(selectedUser.roleOverride || "");
    setDraftNote(selectedUser.note || "");
  }, [selectedUser]);

  const hasDraftChanges = Boolean(
    selectedUser &&
      (draftStatus !== selectedUser.status ||
        draftRoleOverride !== (selectedUser.roleOverride || "") ||
        draftNote !== (selectedUser.note || ""))
  );

  const hasCurrentUserSecurityChange = Boolean(
    selectedUser &&
      selectedUser.cacheKey === currentUserKey &&
      (draftStatus !== selectedUser.status ||
        draftRoleOverride !== (selectedUser.roleOverride || ""))
  );

  const summaryCards = [
    { label: "Хадгалсан оролдлого", value: history.length },
    { label: "Үүсгэсэн зураг", value: totalImages },
    { label: "Локал хэрэглэгч", value: knownUsers.length },
    { label: "Админ эрхтэй", value: adminCount },
    { label: "Идэвхтэй account", value: activeCount },
    { label: "Түр хаасан", value: suspendedCount },
    {
      label: "Дундаж алхам",
      value: history.length > 0 ? averageSteps : "Байхгүй",
    },
    { label: "Сүүлийн идэвх", value: getLastActivity(history) },
  ];

  return (
    <div className="admin-shell">
      <section className="card admin-hero">
        <div>
          <div className="badge">Хязгаартай</div>
          <h2 className="admin-title">Админы тойм</h2>
          <p className="admin-subtitle">
            Энэ хэсгээс студийн локал хэрэглээ, хэрэглэгчийн эрхийн мэдээлэл,
            мөн одоогийн зураг үүсгэх тохиргоог хурдан харах боломжтой.
          </p>

          <div className="admin-chip-row">
            <span className="admin-chip">
              Хэрэглэгч: {user?.username || user?.email || "Тодорхойгүй"}
            </span>
            <span className="admin-chip">API хаяг: {apiUrl}</span>
            <span className="admin-chip">
              Хадгалалт: Хөтчийн дотоод түүх
            </span>
          </div>
        </div>

        <div className="admin-hero-actions">
          <button
            className="secondary-btn admin-action-btn"
            onClick={onBackToStudio}
          >
            Студи руу буцах
          </button>
          <button
            className="danger-btn admin-action-btn"
            onClick={onClearHistory}
          >
            Түүх цэвэрлэх
          </button>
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
              <h2>Сүүлийн үүсгэлтүүд</h2>
            </div>

            {history.length === 0 ? (
              <div className="admin-empty">
                Одоогоор хадгалсан үүсгэлт алга. Студи хэсэгт зураг үүсгэвэл
                энд түүх нь харагдана.
              </div>
            ) : (
              <div className="admin-history-list">
                {history.map((item) => (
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
                    <div className="admin-history-meta">
                      Хэрэглэгч: {getHistoryActorLabel(item)}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header admin-card-header">
              <h2>Хэрэглэгчийн хяналт</h2>
              <span className="admin-mini-stat">
                Нийт {knownUsers.length} | Ажилтан {staffCount}
              </span>
            </div>

            <div className="admin-user-toolbar">
              <input
                className="admin-search-input"
                type="text"
                placeholder="Нэр эсвэл имэйлээр хайх"
                value={userQuery}
                onChange={(event) => setUserQuery(event.target.value)}
              />

              <select
                className="select admin-filter-select"
                value={userFilter}
                onChange={(event) => setUserFilter(event.target.value)}
              >
                <option value="all">Бүх хэрэглэгч</option>
                <option value="admin">Зөвхөн админ</option>
                <option value="staff">Зөвхөн ажилтан</option>
                <option value="user">Энгийн хэрэглэгч</option>
              </select>

              <select
                className="select admin-filter-select"
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
              >
                <option value="all">Бүх төлөв</option>
                <option value="active">Идэвхтэй</option>
                <option value="suspended">Түр хаасан</option>
                <option value="archived">Архивласан</option>
              </select>
            </div>

            {filteredUsers.length === 0 ? (
              <div className="admin-empty">
                Шүүлтэд тохирох хэрэглэгч олдсонгүй. Login хийсэн хэрэглэгчид
                эсвэл энд бүртгүүлсэн account-ууд энд локал байдлаар харагдана.
              </div>
            ) : (
              <div className="admin-user-list">
                {filteredUsers.map((knownUser) => {
                  const isCurrentUser = knownUser.cacheKey === currentUserKey;
                  const isSelectedUser =
                    knownUser.cacheKey === selectedUserKey;

                  return (
                    <button
                      key={knownUser.cacheKey}
                      type="button"
                      className={`admin-user-item ${
                        isSelectedUser ? "admin-user-item-active" : ""
                      }`}
                      onClick={() => setSelectedUserKey(knownUser.cacheKey)}
                    >
                      <div className="admin-user-avatar" aria-hidden="true">
                        {getUserAvatarLetter(knownUser)}
                      </div>

                      <div className="admin-user-copy">
                        <strong>{getUserDisplayName(knownUser)}</strong>
                        <span className="admin-user-email">
                          {knownUser.email || "Имэйл байхгүй"}
                        </span>

                        <div className="admin-user-chip-row">
                          <span className="admin-user-chip">
                            {getUserRoleLabel(knownUser)}
                          </span>
                          <span className="admin-user-chip">
                            {translateAccountStatus(knownUser.status)}
                          </span>
                          {isCurrentUser && (
                            <span className="admin-user-chip admin-user-chip-accent">
                              Одоогийн
                            </span>
                          )}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}

            <div className="admin-note">
              <strong>Локал хэрэглэгчийн жагсаалт</strong>
              <p>
                Энэ хэсэг нь энэ төхөөрөмж дээр нэвтэрч байсан хэрэглэгчдийг
                болон бүртгүүлсэн account-уудыг хөтчийн санах ойгоос харуулж
                байна. Серверийн user management API холбогдоогүй байгаа тул
                эндээс хийсэн өөрчлөлт зөвхөн frontend талдаа хэрэгжинэ.
              </p>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Системийн тэмдэглэл</h2>
            </div>

            <div className="admin-list">
              <div className="admin-row">
                <span className="admin-row-label">Админ холболт</span>
                <span className="admin-row-value">
                  Урд талын самбар идэвхтэй
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Серверийн admin API</span>
                <span className="admin-row-value">
                  Энэ repo дотроос олдсонгүй
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Зочин үүсгэх эрх</span>
                <span className="admin-row-value">Идэвхтэй</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Бүртгэлээр нэвтрэх</span>
                <span className="admin-row-value">Идэвхтэй</span>
              </div>
            </div>
          </section>
        </div>

        <div className="admin-stack">
          <section className="card">
            <div className="card-header">
              <h2>Сонгосон хэрэглэгч</h2>
            </div>

            {selectedUser ? (
              <>
                <div className="admin-list">
                  <div className="admin-row">
                    <span className="admin-row-label">Хэрэглэгчийн нэр</span>
                    <span className="admin-row-value">
                      {selectedUser.username || "Байхгүй"}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Имэйл</span>
                    <span className="admin-row-value">
                      {selectedUser.email || "Байхгүй"}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Хэрэглэгчийн ID</span>
                    <span className="admin-row-value">
                      {selectedUser.id ?? "Байхгүй"}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Эрхийн төлөв</span>
                    <span className="admin-row-value">
                      {getAccessFlags(selectedUser)}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Account төлөв</span>
                    <span className="admin-row-value">
                      {translateAccountStatus(selectedUser.status)}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Эх сурвалж</span>
                    <span className="admin-row-value">
                      {translateSourceLabel(selectedUser.source)}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Анх бүртгэгдсэн</span>
                    <span className="admin-row-value">
                      {selectedUser.firstSeenAt}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Сүүлд харагдсан</span>
                    <span className="admin-row-value">
                      {selectedUser.lastSeenAt}
                    </span>
                  </div>
                  <div className="admin-row">
                    <span className="admin-row-label">Сүүлд зассан</span>
                    <span className="admin-row-value">
                      {selectedUser.updatedAt}
                    </span>
                  </div>
                </div>

                <div className="admin-editor-grid">
                  <label className="admin-editor-field">
                    <span className="label">Local эрх</span>
                    <select
                      className="select admin-editor-select"
                      value={draftRoleOverride}
                      onChange={(event) => setDraftRoleOverride(event.target.value)}
                    >
                      <option value="">Серверийн эрхээр нь үлдээх</option>
                      <option value="user">Энгийн хэрэглэгч</option>
                      <option value="staff">Ажилтан</option>
                      <option value="admin">Админ</option>
                      <option value="superuser">Супер админ</option>
                    </select>
                  </label>

                  <label className="admin-editor-field">
                    <span className="label">Account төлөв</span>
                    <select
                      className="select admin-editor-select"
                      value={draftStatus}
                      onChange={(event) => setDraftStatus(event.target.value)}
                    >
                      <option value="active">Идэвхтэй</option>
                      <option value="suspended">Түр хаах</option>
                      <option value="archived">Архивлах</option>
                    </select>
                  </label>
                </div>

                <label className="admin-editor-field">
                  <span className="label">Админы тэмдэглэл</span>
                  <textarea
                    className="textarea textarea-small admin-editor-textarea"
                    value={draftNote}
                    onChange={(event) => setDraftNote(event.target.value)}
                    placeholder="Жишээ: VIP хэрэглэгч, түр хаасан шалтгаан, дотоод тэмдэглэл"
                  />
                </label>

                <div className="admin-detail-actions">
                  <button
                    className="primary-btn admin-action-btn"
                    onClick={() =>
                      onUpdateUser?.(selectedUser.cacheKey, {
                        status: draftStatus,
                        roleOverride: draftRoleOverride,
                        note: draftNote,
                      })
                    }
                    disabled={!hasDraftChanges || hasCurrentUserSecurityChange}
                  >
                    Хадгалах
                  </button>
                  <button
                    className="secondary-btn admin-action-btn"
                    onClick={() => {
                      setDraftStatus(selectedUser.status || "active");
                      setDraftRoleOverride(selectedUser.roleOverride || "");
                      setDraftNote(selectedUser.note || "");
                      setUserFilter("all");
                      setStatusFilter("all");
                    }}
                  >
                    Буцаах
                  </button>
                  <button
                    className="danger-btn admin-action-btn"
                    onClick={() => onForgetUser?.(selectedUser.cacheKey)}
                    disabled={selectedUser.cacheKey === currentUserKey}
                  >
                    {selectedUser.cacheKey === currentUserKey
                      ? "Одоогийн хэрэглэгч"
                      : "Кэшээс хасах"}
                  </button>
                </div>

                {hasCurrentUserSecurityChange && (
                  <div className="admin-note admin-inline-note">
                    <strong>Одоогийн account хамгаалагдсан</strong>
                    <p>
                      Өөрийгөө санамсаргүйгээр эрхгүй болгохгүйн тулд одоогийн
                      нэвтэрсэн account-ийн role эсвэл төлөвийг эндээс шууд
                      солихыг түр хорьсон.
                    </p>
                  </div>
                )}
              </>
            ) : (
              <div className="admin-empty">
                Жагсаалтаас хэрэглэгч сонговол дэлгэрэнгүй мэдээлэл энд
                харагдана.
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Одоогийн админ</h2>
            </div>

            <div className="admin-list">
              <div className="admin-row">
                <span className="admin-row-label">Хэрэглэгчийн нэр</span>
                <span className="admin-row-value">
                  {user?.username || "Байхгүй"}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Имэйл</span>
                <span className="admin-row-value">
                  {user?.email || "Байхгүй"}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Хэрэглэгчийн ID</span>
                <span className="admin-row-value">
                  {user?.id ?? "Байхгүй"}
                </span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Эрхийн төлөв</span>
                <span className="admin-row-value">{getAccessFlags(user)}</span>
              </div>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Одоогийн үүсгэх тохиргоо</h2>
            </div>

            <div className="admin-list">
              <div className="admin-row">
                <span className="admin-row-label">Зургийн хэмжээ</span>
                <span className="admin-row-value">{settings.size}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Алхам</span>
                <span className="admin-row-value">{settings.steps}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">Зургийн тоо</span>
                <span className="admin-row-value">{settings.count}</span>
              </div>
              <div className="admin-row">
                <span className="admin-row-label">CFG хэмжээ</span>
                <span className="admin-row-value">{settings.cfgScale}</span>
              </div>
            </div>

            <div className="admin-note">
              <strong>Сөрөг промпт</strong>
              <p>{settings.negativePrompt}</p>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

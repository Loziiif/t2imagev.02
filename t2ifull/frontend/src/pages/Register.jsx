import { useState } from "react";

const API_URL = "http://127.0.0.1:8000/api/register/";

export default function Register({ goLogin, goHome, onRegisterAccount }) {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const register = async () => {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, password }),
    });

    const data = await res.json();

    if (data.success) {
      onRegisterAccount?.(
        data.user || {
          username,
          email,
          role: "user",
          is_admin: false,
          is_staff: false,
          is_superuser: false,
        }
      );
      alert("Бүртгэл амжилттай үүслээ");
      goLogin();
    } else {
      alert(data.error || "Бүртгэл амжилтгүй боллоо");
    }
  };

  return (
    <div className="auth-page">
      <div className="glow glow-one"></div>
      <div className="glow glow-two"></div>

      <div className="auth-card">
        <div className="auth-nav">
          <button className="auth-back-btn" onClick={goHome} type="button">
            Студи руу буцах
          </button>
        </div>

        <div className="badge">AI Зургийн Студи</div>
        <h1>Бүртгүүлэх</h1>
        <p>Бүртгэл үүсгээд хүссэн үедээ эргэж орж зураг үүсгээрэй.</p>

        <input
          placeholder="Хэрэглэгчийн нэр"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />

        <input
          type="email"
          placeholder="Имэйл"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        <input
          type="password"
          placeholder="Нууц үг"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        <button onClick={register} type="button">
          Бүртгүүлэх
        </button>

        <span>
          Бүртгэлтэй юу? <b onClick={goLogin}>Нэвтрэх</b>
        </span>
      </div>
    </div>
  );
}

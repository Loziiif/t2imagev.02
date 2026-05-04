import { useState } from "react";

const API_URL = "http://127.0.0.1:8000/api/login/";

export default function Login({ goRegister, onLogin, goHome }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const login = async () => {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    const data = await res.json();

    if (data.success) {
      onLogin(data.user);
    } else {
      alert(data.error || "Нэвтрэхэд алдаа гарлаа");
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
        <h1>Нэвтрэх</h1>
        <p>Өөрийн явцыг хадгалж, үргэлжлүүлэн зураг үүсгэхийн тулд нэвтэрнэ үү.</p>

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

        <button onClick={login} type="button">
          Нэвтрэх
        </button>

        <span>
          Бүртгэлгүй юу? <b onClick={goRegister}>Бүртгүүлэх</b>
        </span>
      </div>
    </div>
  );
}

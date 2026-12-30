import { BrowserRouter, Routes, Route, Link, Navigate } from "react-router-dom";
import { useState, useEffect } from "react";
import api from "./services/api";
import "./App.css";

function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post("token/", { username, password });
      localStorage.setItem("token", data.token);
      window.location.href = "/courses";
    } catch {
      setError("اسم المستخدم أو كلمة المرور غير صحيحة");
    }
  }

  return <main className="panel">
    <h1>NEXUS Academy</h1>
    <p>سجّل الدخول وابدأ رحلة التعلم</p>
    <form onSubmit={submit}>
      <input placeholder="Username" value={username} onChange={e => setUsername(e.target.value)} required />
      <input type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} required />
      <button>Login</button>
    </form>
    {error && <p className="error">{error}</p>}
  </main>;
}

function Courses() {
  const [courses, setCourses] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("courses/").then(r => {
      setCourses(Array.isArray(r.data) ? r.data : r.data.results || []);
    }).catch(() => setError("تعذر تحميل الكورسات. تأكد من تشغيل Backend."));
  }, []);

  return <main className="container">
    <h1>Available Courses</h1>
    {error && <p className="error">{error}</p>}
    <div className="grid">
      {courses.map(course => <article className="course" key={course.id}>
        <h2>{course.title}</h2>
        <p>{course.description}</p>
        <p>{Number(course.price) === 0 ? "Free" : `${course.price} EGP`}</p>
      </article>)}
    </div>
  </main>;
}

function Dashboard() {
  return <main className="container">
    <h1>Welcome to NEXUS Academy</h1>
    <p>منصة تعليمية متكاملة للتعلم والتطوير.</p>
    <Link to="/courses">Browse Courses</Link>
  </main>;
}

function App() {
  const loggedIn = Boolean(localStorage.getItem("token"));
  return <BrowserRouter>
    <nav><Link to="/">NEXUS Academy</Link><Link to="/courses">Courses</Link>
      {loggedIn ? <button onClick={() => {localStorage.removeItem("token"); window.location.href="/login";}}>Logout</button> : <Link to="/login">Login</Link>}
    </nav>
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/login" element={<Login />} />
      <Route path="/courses" element={<Courses />} />
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
  </BrowserRouter>;
}

export default App;

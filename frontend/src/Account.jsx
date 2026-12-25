import { useEffect, useState } from "react";

export default function Account({ user, setUser, refresh }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [history, setHistory] = useState([]);

  useEffect(() => {
    if (!user) return setHistory([]);
    fetch("/api/history", { headers: { Authorization: `Bearer ${user.token}` } })
      .then((response) => (response.ok ? response.json() : setUser(null)))
      .then((rows) => rows && setHistory(rows));
  }, [user, refresh]);

  async function send(action) {
    const response = await fetch(`/api/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await response.json().catch(() => ({}));
    if (response.ok) {
      setUser(data);
      setPassword("");
      setMessage("");
    } else {
      setMessage(typeof data.detail === "string" ? data.detail : "Username needs 3+ characters, password 8+.");
    }
  }

  if (!user)
    return (
      <p>
        <input placeholder="username" value={username} onChange={(e) => setUsername(e.target.value)} />{" "}
        <input type="password" placeholder="password" value={password} onChange={(e) => setPassword(e.target.value)} />{" "}
        <button onClick={() => send("login")}>Log in</button>{" "}
        <button onClick={() => send("register")}>Register</button> {message}
      </p>
    );

  return (
    <div>
      <p>Logged in as {user.username} <button onClick={() => setUser(null)}>Log out</button></p>
      <h2>Scan History</h2>
      <table style={{ width: "100%" }}>
        <thead><tr><th>Date</th><th>Website</th><th>Score</th><th>Change</th></tr></thead>
        <tbody>
          {history.map((row, i) => (
            <tr key={i}>
              <td>{new Date(row.date.replace(" ", "T") + "Z").toLocaleString()}</td>
              <td>{row.website}</td>
              <td>{row.score} ({row.grade})</td>
              <td>{row.change === null ? "-" : row.change > 0 ? `+${row.change}` : row.change}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

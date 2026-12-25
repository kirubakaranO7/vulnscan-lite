import { useState } from "react";
import Account from "./Account.jsx";

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function Results({ report }) {
  if (report.error) return <p>{report.error}</p>;
  const { score, grade, checks } = report;
  const color = score >= 75 ? "#3ccf6e" : score >= 45 ? "#f0b429" : "#ef5350";
  const arc = "M 20 110 A 90 90 0 0 1 200 110";

  return (
    <section>
      <svg viewBox="0 0 220 130" style={{ width: 260, display: "block", margin: "0 auto" }}>
        <path d={arc} fill="none" stroke="#777" strokeWidth="18" />
        <path d={arc} fill="none" stroke={color} strokeWidth="18"
          pathLength="100" strokeDasharray={`${score} 100`} />
        <text x="110" y="92" textAnchor="middle" fontSize="30" fill={color}>Grade: {grade}</text>
        <text x="110" y="118" textAnchor="middle" fontSize="16" fill="currentColor">{score}/100</text>
      </svg>
      {[true, false].map((passed) => {
        const rows = checks.filter((check) => check.passed === passed);
        return (
          <div key={String(passed)}>
            <h2>{passed ? "Passed Checks" : "Failed Checks"} ({rows.length})</h2>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <tbody>
                {rows.map((check) => (
                  <tr key={check.name} style={{ borderBottom: "1px solid #777" }}>
                    <td style={{ padding: 8 }}>
                      {passed ? "✅" : "❌"} {check.name}
                      {check.fix && <p><b>How to fix:</b> <code>{check.fix}</code></p>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </section>
  );
}

export default function App() {
  const [website, setWebsite] = useState("");
  const [message, setMessage] = useState("");
  const [report, setReport] = useState(null);
  const [scanId, setScanId] = useState("");
  const [busy, setBusy] = useState(false);
  const [user, saveUser] = useState(() => JSON.parse(localStorage.getItem("user") || "null"));

  function setUser(value) {
    localStorage.setItem("user", JSON.stringify(value));
    saveUser(value);
  }

  async function getJson(url, options) {
    const response = await fetch(url, options);
    if (response.status === 429) throw new Error((await response.json()).detail);
    if (!response.ok) throw new Error("Server error");
    return response.json();
  }

  async function startScan() {
    if (!website.trim()) return;
    setBusy(true);
    setReport(null);
    setMessage("Scanning...");
    try {
      // 1. Ask the server to queue the scan
      const { id } = await getJson("/api/scan", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(user && { Authorization: `Bearer ${user.token}` }),
        },
        body: JSON.stringify({ website: website.trim() }),
      });

      // 2. Check the status every 2 seconds, for up to 1 minute
      for (let attempt = 0; attempt < 30; attempt++) {
        await wait(2000);
        const data = await getJson(`/api/scan/${id}/status`);
        if (data.status === "complete") {
          setReport(data.report);
          setScanId(id);
          setMessage("Scan complete");
          return;
        }
        if (data.status === "failed") throw new Error("Scan failed");
      }
      setMessage("Still waiting. Is the worker running?");
    } catch (error) {
      setMessage(error.message.startsWith("Too many")
        ? error.message
        : "Something went wrong. Are the server and worker running?");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 700, margin: "0 auto", padding: 20, textAlign: "left" }}>
      <p style={{ background: "#ffe08a", color: "#000", padding: 12, fontWeight: "bold" }}>
        Only scan websites you own. This tool performs passive analysis only.
      </p>
      <h1>VulnScan Lite</h1>
      <input
        value={website}
        onChange={(event) => setWebsite(event.target.value)}
        placeholder="example.com"
        style={{ padding: 10, width: "60%" }}
      />{" "}
      <button onClick={startScan} disabled={busy} style={{ padding: 10 }}>
        Scan
      </button>
      <p>{message}</p>
      {report && (
        <>
          <p><a href={`/api/scan/${scanId}/pdf`}>Download PDF report</a></p>
          <Results report={report.report} />
        </>
      )}
      <Account user={user} setUser={setUser} refresh={report} />
    </main>
  );
}

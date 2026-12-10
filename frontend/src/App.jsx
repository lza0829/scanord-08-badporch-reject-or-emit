import React, { useCallback, useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";

async function api(path, opts) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.summary || data.detail || res.statusText);
  return data;
}

// 右侧索引：避开纹深左栏 / 热格顶栏步骤条句式
const NAV = [
  ["/", "时序总册"],
  ["/hline", "行距刻度"],
  ["/vline", "场距刻度"],
  ["/sync", "同步脉宽"],
  ["/porch", "消隐肩宽"],
  ["/window", "有效窗格"],
  ["/coords", "坐标校尺"],
  ["/synth", "综合净室"],
  ["/dual", "双册对读"],
  ["/neighbor", "邻签禁串"],
  ["/shoulder", "肩宽口径"],
  ["/suite", "通关总页"],
  ["/guide", "使用须知"],
];

function Panel({ title, data, err, busy, onRefresh, extra }) {
  return (
    <section className="panel">
      <div className="panel-tools">
        {onRefresh && (
          <button type="button" disabled={busy} onClick={onRefresh}>
            {busy ? "处理中…" : "刷新"}
          </button>
        )}
        {extra}
      </div>
      {err && <p className="err">{err}</p>}
      {data?.ok === true && <span className="chip ok">本项过关</span>}
      {data?.ok === false && <span className="chip bad">本项未过</span>}
      {data?.delivery_pass === true && <span className="chip ok">货物放行：绿</span>}
      {data?.delivery_pass === false && <span className="chip bad">货物放行：灭</span>}
      <h2>{data?.title || title}</h2>
      <p className="summary">{data?.summary || (busy ? "读取中…" : "暂无数据")}</p>
      {!!data?.lines?.length && (
        <ol className="facts">
          {data.lines.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ol>
      )}
      {data?.report && <pre className="memo">{data.report}</pre>}
      {data?.table?.headers && (
        <table>
          <thead>
            <tr>
              {data.table.headers.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(data.table.rows || []).map((row, i) => (
              <tr key={i}>
                {row.map((cell, j) => (
                  <td key={j}>{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

function useUi(path, method = "GET") {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      const d = await api(path, method === "POST" ? { method: "POST", body: "{}" } : undefined);
      setData(d);
    } catch (e) {
      setErr(String(e.message || e));
    } finally {
      setBusy(false);
    }
  }, [path, method]);
  useEffect(() => {
    if (method === "GET") load();
  }, [load, method]);
  return { data, err, busy, load };
}

function Page({ title, path, method = "GET", runLabel }) {
  const { data, err, busy, load } = useUi(path, method);
  return (
    <Panel
      title={title}
      data={data}
      err={err}
      busy={busy}
      onRefresh={method === "GET" ? load : undefined}
      extra={
        method === "POST" ? (
          <button type="button" disabled={busy} onClick={load}>
            {busy ? "执行中…" : runLabel || "执行"}
          </button>
        ) : null
      }
    />
  );
}

function ShoulderPage() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      const d = await api("/api/shoulder");
      setData(d);
    } catch (e) {
      setErr(String(e.message || e));
    } finally {
      setBusy(false);
    }
  }, []);

  const switchMode = useCallback(
    async (mode) => {
      setBusy(true);
      setErr("");
      try {
        const d = await api("/api/shoulder/mode", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode }),
        });
        setData(d);
      } catch (e) {
        setErr(String(e.message || e));
      } finally {
        setBusy(false);
      }
    },
    []
  );

  useEffect(() => {
    load();
  }, [load]);

  const isReject = (data?.summary || "").includes("拒收无成品");
  return (
    <section className="panel">
      <div className="panel-tools">
        <button type="button" disabled={busy} onClick={() => switchMode("reject")}>
          切到拒收无成品
        </button>
        <button type="button" disabled={busy} onClick={() => switchMode("deliver")}>
          切到仍交节拍
        </button>
        <button type="button" disabled={busy} onClick={load}>
          刷新
        </button>
      </div>
      {err && <p className="err">{err}</p>}
      {data?.ok === true && <span className="chip ok">机制健康</span>}
      {data?.ok === false && <span className="chip bad">机制错位</span>}
      {data?.delivery_pass === true && <span className="chip ok">货物放行灯：绿</span>}
      {data?.delivery_pass === false && <span className="chip bad">货物放行灯：灭</span>}
      <h2>{data?.title || "肩宽口径"}</h2>
      <p className="summary">{data?.summary || (busy ? "读取中…" : "暂无数据")}</p>
      <div className="mode-cards">
        <div className={`mode-card ${isReject ? "on" : ""}`}>
          <span className="dot red" />
          <div>
            <strong>拒收无成品</strong>
            <p>非法肩零成品节拍，行距成品灯灭，通关判灭；提示灯标红。</p>
          </div>
        </div>
        <div className={`mode-card ${!isReject ? "on" : ""}`}>
          <span className="dot green" />
          <div>
            <strong>仍交节拍</strong>
            <p>非法肩照产整帧成品，通关不因肩宽空过；提示灯依旧标红。</p>
          </div>
        </div>
      </div>
      {!!data?.lines?.length && (
        <ol className="facts">
          {data.lines.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ol>
      )}
      {data?.table?.headers && (
        <table>
          <thead>
            <tr>
              {data.table.headers.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(data.table.rows || []).map((row, i) => (
              <tr key={i} className={row[2] === "非法" ? "row-bad" : "row-ok"}>
                {row.map((cell, j) => (
                  <td key={j} className={cell === "红" ? "lamp-red" : cell === "绿" ? "lamp-green" : ""}>
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

function Shell({ children }) {  return (
    <div className="frame">
      <header className="mast">
        <div>
          <p className="eyebrow">扫描线时序工作台</p>
          <h1>场序</h1>
        </div>
        <p className="blurb">
          把行场同步、消隐肩、有效窗和综合净室摊在可核对的杂志栏里。不是队列水位台，也不是温度格网台。
        </p>
      </header>
      <div className="body">
        <main className="stage">{children}</main>
        <aside className="index">
          <p className="index-label">索引</p>
          <nav>
            {NAV.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "on" : "")}>
                {label}
              </NavLink>
            ))}
          </nav>
        </aside>
      </div>
      <footer className="chrono">
        <span>行拍</span>
        <i />
        <span>场拍</span>
        <i />
        <span>有效窗</span>
        <i />
        <span>综合</span>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Page title="时序总册" path="/api/catalog" />} />
        <Route path="/hline" element={<Page title="行距刻度" path="/api/hline" method="POST" runLabel="跑行距" />} />
        <Route path="/vline" element={<Page title="场距刻度" path="/api/vline" />} />
        <Route path="/sync" element={<Page title="同步脉宽" path="/api/sync" />} />
        <Route path="/porch" element={<Page title="消隐肩宽" path="/api/porch" method="POST" runLabel="跑肩宽" />} />
        <Route path="/window" element={<Page title="有效窗格" path="/api/window" />} />
        <Route path="/coords" element={<Page title="坐标校尺" path="/api/coords" />} />
        <Route path="/synth" element={<Page title="综合净室" path="/api/synth" method="POST" runLabel="跑综合" />} />
        <Route path="/dual" element={<Page title="双册对读" path="/api/dual" />} />
        <Route path="/neighbor" element={<Page title="邻签禁串" path="/api/neighbor" method="POST" runLabel="跑邻签" />} />
        <Route path="/shoulder" element={<ShoulderPage />} />
        <Route path="/suite" element={<Page title="通关总页" path="/api/suite" method="POST" runLabel="跑通关" />} />
        <Route path="/guide" element={<Page title="使用须知" path="/api/guide" />} />
      </Routes>
    </Shell>
  );
}

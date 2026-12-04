"use client";
import { useEffect, useId, useRef } from "react";

export function Constellation() {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const node = canvas.current;
    const ctx = node?.getContext("2d");
    if (!node || !ctx) return;
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let animation = 0, pointer = 0;
    let visible = true;
    const particles = Array.from({ length: 132 }, (_, i) => ({
      angle: i * 2.399963, depth: Math.acos(1 - 2 * (i + .5) / 132), size: i % 13 === 0 ? 2.5 : 1.2,
    }));
    const draw = (time: number) => {
      const w = node.clientWidth, h = node.clientHeight;
      const scale = Math.min(devicePixelRatio, 2);
      const pixelWidth = Math.round(w * scale), pixelHeight = Math.round(h * scale);
      if (node.width !== pixelWidth || node.height !== pixelHeight) {
        node.width = pixelWidth;
        node.height = pixelHeight;
      }
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const cx = w * .55, cy = h * .5, radius = Math.min(w, h) * .36;
      const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius * 1.6);
      glow.addColorStop(0, "#99703245");
      glow.addColorStop(1, "#99703200");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 5; i++) {
        const wave = reduced.matches ? 0 : (1 + Math.sin(time * .001 + i)) * .025;
        ctx.strokeStyle = "#c8a06345";
        ctx.beginPath();
        ctx.ellipse(cx, cy, radius * (1.12 + i * .12 + wave), radius * (.24 + i * .045), -.4 - i * .07, 0, Math.PI * 2);
        ctx.stroke();
      }
      const points = particles.map(p => {
        const a = p.angle + (reduced.matches ? 0 : time * .00012 + pointer * .3);
        return { x: cx + Math.sin(a) * Math.sin(p.depth) * radius, y: cy + Math.cos(p.depth) * radius,
          z: Math.cos(a) * Math.sin(p.depth), size: p.size };
      });
      points.forEach((p, i) => {
        for (const neighbor of points.slice(i + 1, i + 17)) {
          if (Math.hypot(p.x - neighbor.x, p.y - neighbor.y) >= radius * .31 || Math.abs(p.z - neighbor.z) >= .49) continue;
          ctx.strokeStyle = p.z > 0 ? "#e6c58c76" : "#c8a06338";
          ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(neighbor.x, neighbor.y); ctx.stroke();
        }
        ctx.fillStyle = p.z > 0 ? "#f5dba6" : "#947244";
        ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2); ctx.fill();
      });
      ctx.font = "11px monospace";
      for (let i = 0; i < 23; i++) {
        const y = (i * 91 + (reduced.matches ? 0 : time * (.012 + i % 3 * .009))) % Math.max(1, h);
        ctx.fillStyle = i % 7 ? "#c8a06352" : "#e6c58ca0";
        ctx.fillText((i * 31 % 256).toString(16).padStart(2, "0"), i * 83 % Math.max(1, w), y);
      }
      if (visible && !reduced.matches) animation = requestAnimationFrame(draw);
    };
    function refresh() { cancelAnimationFrame(animation); draw(performance.now()); }
    function move(event: PointerEvent) { pointer = event.clientX / innerWidth - .5; }
    const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; refresh(); });
    observer.observe(node);
    window.addEventListener("pointermove", move);
    window.addEventListener("resize", refresh);
    reduced.addEventListener("change", refresh);
    refresh();
    return () => {
      cancelAnimationFrame(animation); observer.disconnect();
      window.removeEventListener("pointermove", move); window.removeEventListener("resize", refresh);
      reduced.removeEventListener("change", refresh);
    };
  }, []);
  return <canvas ref={canvas} className="constellation" aria-hidden="true" />;
}

export type Point = { date: string; value: number };
export function Chart({ points, label, bounds, comparison }: { points: Point[]; label: string; comparison?: Point[]; bounds?: { date: string; lower: number; upper: number }[] }) {
  const id = useId();
  if (!points.length) return <p>No chart data available.</p>;
  const max = Math.max(1, ...points.map(p => p.value), ...(bounds?.map(p => p.upper) ?? []), ...(comparison?.map(p => p.value) ?? []));
  const coords = points.map((row, i) => [32 + i * 756 / Math.max(1, points.length - 1), 218 - row.value * 174 / max]);
  const band = bounds?.length === coords.length ? [
    ...bounds.map((point, i) => [coords[i][0], 218 - point.upper * 174 / max]),
    ...bounds.map((point, i) => [coords[i][0], 218 - point.lower * 174 / max]).reverse(),
  ].map(pair => pair.join(",")).join(" ") : undefined;
  const comparisonLine = comparison?.length === points.length ? comparison.map((point, index) => (index ? "L" : "M") + coords[index][0] + "," + (218 - point.value * 174 / max)).join(" ") : undefined;
  const line = coords.map(([x, y], i) => `${i ? "L" : "M"}${x},${y}`).join(" ");
  return <figure className="chart">
    <svg viewBox="0 0 820 250" role="img" aria-label={`${label}. Peak ${max}.`}>
      <defs><linearGradient id={id} x2="0" y2="1"><stop stopColor="#c8a063" stopOpacity=".43"/><stop offset="100%" stopColor="#c8a063" stopOpacity="0"/></linearGradient></defs>
      {[0, 1, 2, 3].map(tick => {
        const y = 218 - tick * 58;
        const value = Math.round(tick * max / 3);
        return <g key={tick} aria-hidden="true"><line x1="32" x2="788" y1={y} y2={y} stroke="#393225"/>
          <text x="26" y={y + 4} textAnchor="end" fill="#d8d3c5" fontSize="10">{value}</text></g>;
      })}
      <path d={`${line} L${coords.at(-1)?.[0]},218 L32,218 Z`} fill={`url(#${id})`}/>
      {band && <polygon points={band} fill="#e6c58c" fillOpacity=".22" />}
      <path className="plot" d={line} fill="none" stroke="#e6c58c" strokeWidth="2" pathLength="1"/>
      {comparisonLine && <path d={comparisonLine} fill="none" stroke="#d8d3c5" strokeWidth="2" strokeDasharray="6 4" />}
      {coords.map(([x, y], i) => <circle key={points[i].date} cx={x} cy={y} r="4" fill="transparent"><title>{points[i].date} · {points[i].value}</title></circle>)}
    </svg>
    <figcaption>{points[0].date} · {label} · {points.at(-1)?.date}</figcaption>
    <details><summary>Chart values</summary><ul>{points.map(p => <li key={p.date}>{p.date} · {p.value}</li>)}</ul></details>
  </figure>;
}

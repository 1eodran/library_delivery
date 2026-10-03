// 배달도서관 게임 요소 공통 스크립트
// - 티어·배지·도서관 건물 아이콘(SVG)
// - 포인트 알림(+50P)과 티어 상승·배지 획득 축하 팝업
// - 페이지를 이동해도 알림이 이어지도록 sessionStorage에 잠시 보관
const Game = (() => {
  const TIERS = {
    bronze: { name: "브론즈", colors: ["#e3a878", "#9c5f34"] },
    silver: { name: "실버", colors: ["#eef2f6", "#94a1ae"] },
    gold: { name: "골드", colors: ["#ffe27a", "#d9980f"] },
    platinum: { name: "플래티넘", colors: ["#a8f0e9", "#22a39c"] },
    diamond: { name: "다이아", colors: ["#d4c7ff", "#6a45e6"] },
  };

  const LEVEL_COLORS = ["#9aa5b1", "#2ac1bc", "#4d8af0", "#8b5cf6", "#f5a524"];

  // 배지: 분류(아이콘·색)와 같은 분류 안에서의 단계(테두리 색)
  const BADGE_GROUPS = [
    { codes: ["first_record", "reader_10", "reader_30", "reader_50"], glyph: "book", color: "#2ac1bc" },
    { codes: ["explorer_3", "explorer_7", "explorer_all"], glyph: "pin", color: "#4d8af0" },
    { codes: ["streak_3", "streak_7", "streak_30"], glyph: "flame", color: "#f2683c" },
    { codes: ["liked_10", "liked_50"], glyph: "heart", color: "#ec4f86" },
    { codes: ["early_bird"], glyph: "sun", color: "#f5a524" },
    { codes: ["night_owl"], glyph: "moon", color: "#5b5fd6" },
    { codes: ["first_delivery"], glyph: "truck", color: "#22a39c" },
  ];
  const RING_COLORS = ["#d08b57", "#a9b4bf", "#e8b120", "#8b5cf6"];

  const GLYPHS = {
    book: '<path d="M5 6.5c2.3-1 4.7-1 7 .3v11c-2.3-1.3-4.7-1.3-7-.3zM19 6.5c-2.3-1-4.7-1-7 .3v11c2.3-1.3 4.7-1.3 7-.3z" fill="#fff"/>',
    pin: '<path d="M12 3.5a5.8 5.8 0 0 0-5.8 5.8c0 4.4 5.8 11.2 5.8 11.2s5.8-6.8 5.8-11.2A5.8 5.8 0 0 0 12 3.5zm0 8.2a2.4 2.4 0 1 1 0-4.8 2.4 2.4 0 0 1 0 4.8z" fill="#fff"/>',
    flame: '<path d="M12.4 3c.6 3 3.9 4.9 3.9 9.2a4.3 4.3 0 0 1-8.6 0c0-2 .9-3.3 2-4.3.1 1.6.8 2.7 1.9 3 0-3-.8-5.1.8-7.9z" fill="#fff"/>',
    heart: '<path d="M12 19.5s-7-4.4-7-9.6A3.9 3.9 0 0 1 12 7.6a3.9 3.9 0 0 1 7 2.3c0 5.2-7 9.6-7 9.6z" fill="#fff"/>',
    sun: '<circle cx="12" cy="12" r="3.6" fill="#fff"/><g stroke="#fff" stroke-width="1.8" stroke-linecap="round"><path d="M12 4v2M12 18v2M4 12h2M18 12h2M6.3 6.3l1.4 1.4M16.3 16.3l1.4 1.4M6.3 17.7l1.4-1.4M16.3 7.7l1.4-1.4"/></g>',
    moon: '<path d="M14.5 4.5a7.5 7.5 0 1 0 5 12.6 6.3 6.3 0 0 1-5-12.6z" fill="#fff"/>',
    truck: '<path d="M3.5 7h10v8h-10zM13.5 10h3.6l2.4 2.6V15h-6z" fill="#fff"/><circle cx="7" cy="16.3" r="1.7" fill="#fff"/><circle cx="16.5" cy="16.3" r="1.7" fill="#fff"/>',
    lock: '<path d="M8.5 11V9a3.5 3.5 0 0 1 7 0v2" fill="none" stroke="#fff" stroke-width="1.8"/><rect x="7" y="11" width="10" height="7.5" rx="1.6" fill="#fff"/>',
  };

  let uid = 0;
  const nextId = (prefix) => `${prefix}${++uid}`;

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }

  // ---------- 아이콘 ----------
  function tierIcon(code, size = 24) {
    const tier = TIERS[code] || TIERS.bronze;
    const g = nextId("tg");
    const sparkle = code === "diamond"
      ? '<path d="M19.5 3.5l.7 1.6 1.6.7-1.6.7-.7 1.6-.7-1.6-1.6-.7 1.6-.7z" fill="#fff"/>'
      : "";
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" role="img" aria-label="${tier.name}">
      <defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${tier.colors[0]}"/><stop offset="1" stop-color="${tier.colors[1]}"/>
      </linearGradient></defs>
      <path d="M12 1.8l8.2 3.1v6.3c0 5.1-3.5 9.2-8.2 11-4.7-1.8-8.2-5.9-8.2-11V4.9z" fill="url(#${g})" stroke="rgba(0,0,0,.18)" stroke-width=".8"/>
      <path d="M7.2 8.6c1.6-.7 3.2-.7 4.8.2v7c-1.6-.9-3.2-.9-4.8-.2zM16.8 8.6c-1.6-.7-3.2-.7-4.8.2v7c1.6-.9 3.2-.9 4.8-.2z" fill="#fff" opacity=".95"/>
      ${sparkle}
    </svg>`;
  }

  function badgeIcon(code, earned = true, size = 48) {
    const group = BADGE_GROUPS.find((g) => g.codes.includes(code)) || BADGE_GROUPS[0];
    const stage = group.codes.length === 1 ? 1 : group.codes.indexOf(code);
    const ring = earned ? RING_COLORS[Math.min(stage, RING_COLORS.length - 1)] : "#c9ced4";
    const fill = earned ? group.color : "#dfe3e8";
    const glyph = earned ? GLYPHS[group.glyph] : GLYPHS.lock;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" role="img">
      <circle cx="12" cy="12" r="11.2" fill="${ring}"/>
      <circle cx="12" cy="12" r="9" fill="${fill}"/>
      <g transform="translate(3.6 3.6) scale(.7)">${glyph}</g>
    </svg>`;
  }

  // 도서관 레벨이 오를수록 층이 늘고, Lv4부터 깃발, Lv5는 왕관이 생긴다
  function buildingIcon(level = 1, size = 48) {
    level = Math.max(1, Math.min(5, level));
    const color = LEVEL_COLORS[level - 1];
    const floors = level;
    const width = 20 + level * 4;
    const x = (48 - width) / 2;
    const floorH = 6;
    const baseY = 44;
    const top = baseY - floors * floorH;
    let body = "";
    for (let i = 0; i < floors; i++) {
      const y = baseY - (i + 1) * floorH;
      body += `<rect x="${x}" y="${y}" width="${width}" height="${floorH}" fill="${color}" stroke="#fff" stroke-width=".8"/>`;
      const windows = Math.floor(width / 7);
      for (let w = 0; w < windows; w++) {
        const wx = x + 3 + w * ((width - 6) / windows) + ((width - 6) / windows - 3) / 2;
        body += `<rect x="${wx}" y="${y + 1.8}" width="3" height="2.6" rx=".5" fill="#fff" opacity=".85"/>`;
      }
    }
    const roof = `<path d="M${x - 3} ${top} L24 ${top - 9} L${x + width + 3} ${top}z" fill="${color}" stroke="#fff" stroke-width="1"/>`;
    const door = `<rect x="21.5" y="${baseY - 5}" width="5" height="5" rx="1" fill="#fff"/>`;
    const flag = level >= 4
      ? `<path d="M24 ${top - 9}v-8" stroke="#555" stroke-width="1"/><path d="M24 ${top - 17}l6 2-6 2z" fill="#f2683c"/>`
      : "";
    const crown = level === 5
      ? `<path d="M17 ${top - 20}l2.3 3 2.4-4 2.3 4 2.4-4 2.3 4 2.3-3-1 5h-12z" fill="#f5c518" stroke="#b8860b" stroke-width=".6"/>`
      : "";
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 48 48" role="img" aria-label="Lv${level}">
      <ellipse cx="24" cy="45" rx="${width / 2 + 4}" ry="2.2" fill="rgba(0,0,0,.18)"/>
      ${crown}${flag}${roof}${body}${door}
      <text x="24" y="${top - 1.5}" text-anchor="middle" font-size="5.5" font-weight="bold" fill="#fff">Lv${level}</text>
    </svg>`;
  }

  function svgDataUri(svg) {
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  // data-tier / data-badge / data-building 속성이 있는 요소에 아이콘을 채운다
  function hydrate(root = document) {
    root.querySelectorAll("[data-tier]").forEach((el) => {
      el.innerHTML = tierIcon(el.dataset.tier, Number(el.dataset.size) || 24);
    });
    root.querySelectorAll("[data-badge]").forEach((el) => {
      el.innerHTML = badgeIcon(el.dataset.badge, el.dataset.earned !== "false", Number(el.dataset.size) || 48);
    });
    root.querySelectorAll("[data-building]").forEach((el) => {
      el.innerHTML = buildingIcon(Number(el.dataset.building), Number(el.dataset.size) || 48);
    });
  }

  // ---------- 포인트 알림 ----------
  function toastHost() {
    let host = document.getElementById("game-toasts");
    if (!host) {
      host = document.createElement("div");
      host.id = "game-toasts";
      host.setAttribute("aria-live", "polite");
      document.body.appendChild(host);
    }
    return host;
  }

  function toast(text, kind = "points", delay = 0) {
    setTimeout(() => {
      const el = document.createElement("div");
      el.className = `game-toast ${kind}`;
      el.innerHTML = text;
      toastHost().appendChild(el);
      requestAnimationFrame(() => el.classList.add("show"));
      setTimeout(() => {
        el.classList.remove("show");
        setTimeout(() => el.remove(), 300);
      }, 3200);
    }, delay);
  }

  // ---------- 축하 팝업 (티어 상승·배지 획득) ----------
  const modalQueue = [];
  let modalOpen = false;

  function openNextModal() {
    if (modalOpen || modalQueue.length === 0) return;
    modalOpen = true;
    const { icon, title, desc } = modalQueue.shift();
    const overlay = document.createElement("div");
    overlay.className = "game-modal";
    overlay.innerHTML = `
      <div class="game-modal-card" role="dialog" aria-modal="true">
        <div class="game-confetti" aria-hidden="true">${"<i></i>".repeat(14)}</div>
        <div class="game-modal-icon">${icon}</div>
        <h3>${escapeHtml(title)}</h3>
        <p>${escapeHtml(desc)}</p>
        <button type="button">확인</button>
      </div>`;
    const close = () => {
      overlay.classList.remove("show");
      setTimeout(() => {
        overlay.remove();
        modalOpen = false;
        openNextModal();
      }, 200);
    };
    overlay.querySelector("button").addEventListener("click", close);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
    document.body.appendChild(overlay);
    requestAnimationFrame(() => overlay.classList.add("show"));
    overlay.querySelector("button").focus();
  }

  // 서버 응답(rewards, notices, new_badges, tier_up)을 화면에 보여준다
  function show(result) {
    if (!result) return;
    (result.rewards || []).forEach((r, i) => {
      toast(`<b>+${r.points}P</b> ${escapeHtml(r.label)}`, "points", i * 450);
    });
    const offset = (result.rewards || []).length * 450;
    (result.notices || []).forEach((n, i) => toast(escapeHtml(n), "notice", offset + i * 450));

    if (result.tier_up) {
      modalQueue.push({
        icon: tierIcon(result.tier_up.code, 96),
        title: `${result.tier_up.name} 달성!`,
        desc: `누적 ${result.total_points.toLocaleString()}P. ${result.tier_up.next ? `다음 티어 ${result.tier_up.next.name}까지 ${result.tier_up.to_next.toLocaleString()}P` : "최고 티어에 도달했어요."}`,
      });
    }
    (result.new_badges || []).forEach((b) => {
      modalQueue.push({ icon: badgeIcon(b.code, true, 96), title: `배지 획득: ${b.name}`, desc: b.desc });
    });
    setTimeout(openNextModal, offset + 300);
  }

  // 다음 페이지에서 보여주도록 보관 (보관할 수 없으면 바로 보여준다)
  function queue(result) {
    try {
      const pending = JSON.parse(sessionStorage.getItem("game_pending") || "[]");
      pending.push(result);
      sessionStorage.setItem("game_pending", JSON.stringify(pending));
    } catch (e) {
      show(result);
    }
  }

  function flush() {
    let pending = [];
    try {
      pending = JSON.parse(sessionStorage.getItem("game_pending") || "[]");
      sessionStorage.removeItem("game_pending");
    } catch (e) {
      return;
    }
    pending.forEach(show);
  }

  // ---------- 상단 내 정보 칩 ----------
  async function renderChip(el) {
    const userId = sessionStorage.getItem("user_id");
    if (!el || !/^\d+$/.test(userId || "")) return;
    try {
      const res = await fetch(`/api/me?user_id=${userId}`);
      if (!res.ok) return;
      const me = await res.json();
      el.innerHTML = `
        <span class="chip-tier">${tierIcon(me.tier.code, 22)}</span>
        <span class="chip-points">${me.total_points.toLocaleString()}P</span>
        <span class="chip-streak ${me.active_today ? "on" : ""}" title="연속 활동">
          <svg width="14" height="14" viewBox="0 0 24 24">${GLYPHS.flame.replace('fill="#fff"', 'fill="currentColor"')}</svg>${me.streak}
        </span>`;
      el.href = `/profile?user_id=${userId}`;
      el.hidden = false;
    } catch (e) {
      // 칩은 보조 정보라 실패해도 화면은 그대로 둔다
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    hydrate();
    flush();
  });

  return { tierIcon, badgeIcon, buildingIcon, svgDataUri, hydrate, show, queue, toast, renderChip, escapeHtml, TIERS };
})();
